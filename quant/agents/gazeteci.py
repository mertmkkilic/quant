"""Gazeteci ajanı: bir işlem gününün piyasa olaylarını güvenilir kaynaklardan toplar.

Akış:
    1. Kod, o günün fiyat hareketlerini ve mevcut arşivi (hikâyeler, son olaylar) hazırlar.
    2. Claude, web araması ve sayfa okuma araçlarıyla haberleri tarar, JSON üretir.
    3. Kod (validate.py) çıktıyı denetler: tarih, kaynak, güven seviyesi, bağlantılar.
    4. Sonuç data/events/daily/<tarih>.json dosyasına, maliyet data/events/costs.csv dosyasına yazılır.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from quant.config import DATA_DIR

EVENTS_DIR = DATA_DIR / "events"
DAILY_DIR = EVENTS_DIR / "daily"
COST_LEDGER = EVENTS_DIR / "costs.csv"

MODEL = "claude-sonnet-5-5"
PRICE_PER_MTOK = {"input": 2.00, "output": 10.00}  # USD, model sayfasından (2 Aralık 2026)
PRICE_PER_SEARCH = 0.01  # USD, 1.000 aramada 10 dolar
MAX_SEARCHES = 15
MAX_FETCHES = 10
MAX_CONTINUATIONS = 6
MONTHLY_BUDGET_USD = 15.0  # bu ay harcanan bunu aştıysa ajan çalışmaz

TOOLS = [
    {"type": "web_search_20260318", "name": "web_search", "max_uses": MAX_SEARCHES},
    {"type": "web_fetch_20250910", "name": "web_fetch", "max_uses": MAX_FETCHES},
]

SYSTEM_PROMPT = """You are "Gazeteci", the news agent of Quant, a high-school research project in Turkey that \
explains price deviations in Brent crude (BZ=F), Nasdaq-100 (^NDX) and gold in USD/oz (GC=F).

Your job for ONE trading day: find what happened that moved (or could move) these three markets, from reliable \
sources, and record dated events, source-stated cause→effect links, and links between events (event→event chains \
such as "war → oil spike → inflation fears → hawkish Fed → gold down").

Rules:
- Use web_search and web_fetch. Open (fetch) the pages you rely on. Never cite a page you did not open or whose \
search snippet does not support the claim. Never fill gaps from memory: your training data may end before this date.
- Check the YEAR of every source. Many years have near-identical headlines.
- Source tiers: 1 = official/primary (federalreserve.gov, bls.gov, bea.gov, treasury.gov, eia.gov, iea.org, \
opec.org, sec.gov, company investor relations, government sites); 2 = Reuters, AP, Bloomberg, FT, WSJ, CNBC, \
Anadolu Agency, BBC (also their stories republished elsewhere); 3 = everything else.
- Copyright: paraphrase in your own words. At most one quote under 15 words per source.
- Distinguish a TRIGGER (what happened that day) from a MARKET RECAP ("Nasdaq fell 3%"). Recaps get category \
"piyasa"; the cause they report must be its own event or a causal claim.
- Prefer linking to EXISTING event ids and story ids listed in the input. Create a new story only if needed.
- Write all descriptive text in Turkish. Keep publishers and URLs as they are.

Return ONLY one JSON object in a ```json fenced block, with this schema:
{
  "date": "YYYY-MM-DD",
  "events": [{"event_id": "EVT-YYYYMMDD-short-slug", "date": "YYYY-MM-DD", "time_et": "HH:MM or null",
              "title": "...", "summary": "2-3 cümle", "planned": true, "category":
              "jeopolitik|merkez_bankasi|makro_veri|bilanco|siyaset|emtia_arz|sirket|piyasa",
              "story_id": "existing STORY-... or NEW:slug or null",
              "consensus_vs_actual": "for data releases, else null",
              "market_moves_reported": {"BRENT": "...", "NAS100": "...", "XAUUSD": "..."},
              "sources": [{"url": "...", "publisher": "...", "tier": 2, "published": "YYYY-MM-DD"}]}],
  "event_links": [{"from_event_id": "...", "to_event_id": "...",
                   "relation": "neden_oldu|hizlandirdi|beklentisini_olusturdu|tersine_cevirdi|zayiflatti",
                   "explanation": "...", "source_url": "...", "publisher": "...", "tier": 2, "published": "YYYY-MM-DD"}],
  "causal_claims": [{"cause_event_id": "...", "cause": "...", "effect": "...",
                     "effect_instrument": "BRENT|NAS100|XAUUSD|other", "effect_date": "YYYY-MM-DD",
                     "source_url": "...", "publisher": "...", "tier": 2, "claim_date": "YYYY-MM-DD"}],
  "new_stories": [{"story_id": "STORY-...", "title": "...", "root_cause": "...", "start_date": "YYYY-MM-DD"}],
  "unexplained": [{"instrument": "...", "note": "aranan ama bulunamayan"}]
}"""


@dataclass
class RunResult:
    payload: dict
    usage: dict
    cost_usd: float
    raw_text: str


def month_spend(ledger: Path = COST_LEDGER, today: date | None = None) -> float:
    today = today or date.today()
    if not ledger.exists():
        return 0.0
    total = 0.0
    with ledger.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["run_at_utc"][:7] == today.strftime("%Y-%m"):
                total += float(row["cost_usd"])
    return total


def estimate_cost(usage: dict) -> float:
    tokens_in = usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
    tokens_cached = usage.get("cache_read_input_tokens", 0)
    cost = tokens_in / 1e6 * PRICE_PER_MTOK["input"]
    cost += tokens_cached / 1e6 * PRICE_PER_MTOK["input"] * 0.05
    cost += usage.get("output_tokens", 0) / 1e6 * PRICE_PER_MTOK["output"]
    cost += usage.get("web_search_requests", 0) * PRICE_PER_SEARCH
    return round(cost, 4)


def build_user_prompt(day: date, moves: dict[str, float | None], stories: list[dict], recent_events: list[dict]) -> str:
    move_lines = "\n".join(
        f"- {code}: {'veri yok' if v is None else f'{v:+.2f}%'} (daily close-to-close)" for code, v in moves.items()
    )
    story_lines = "\n".join(f"- {s['story_id']}: {s['title']}" for s in stories) or "- (none)"
    event_lines = "\n".join(f"- {e['event_id']} ({e['date']}): {e['title']}" for e in recent_events[-40:]) or "- (none)"
    return f"""Trading day to cover: {day.isoformat()} (US session). Today is {date.today().isoformat()}.

Our daily closing moves for that day:
{move_lines}

Existing stories (reuse these ids):
{story_lines}

Recent existing events (you may link to these ids):
{event_lines}

Cover: scheduled macro releases and central-bank events of that day, the main drivers of each instrument's move, \
company news that moved the Nasdaq-100, and anything geopolitical or supply-related for oil and gold. If an \
instrument barely moved, say so briefly and do not over-search. Stay within your search budget."""


def _usage_dict(u) -> dict:
    server = getattr(u, "server_tool_use", None)
    return {
        "input_tokens": getattr(u, "input_tokens", 0) or 0,
        "output_tokens": getattr(u, "output_tokens", 0) or 0,
        "cache_creation_input_tokens": getattr(u, "cache_creation_input_tokens", 0) or 0,
        "cache_read_input_tokens": getattr(u, "cache_read_input_tokens", 0) or 0,
        "web_search_requests": getattr(server, "web_search_requests", 0) or 0 if server else 0,
        "web_fetch_requests": getattr(server, "web_fetch_requests", 0) or 0 if server else 0,
    }


def extract_json(text: str) -> dict:
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    candidate = blocks[-1] if blocks else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(candidate)


def run(client, day: date, moves: dict, stories: list[dict], recent_events: list[dict]) -> RunResult:
    """Claude API'yi çağırır; uzun aramalarda gelen 'pause_turn' durumunu devam ettirir."""
    messages = [{"role": "user", "content": build_user_prompt(day, moves, stories, recent_events)}]
    totals: dict[str, int] = {}
    response = None
    for _ in range(MAX_CONTINUATIONS + 1):
        response = client.messages.create(
            model=MODEL, max_tokens=16000, system=SYSTEM_PROMPT, messages=messages, tools=TOOLS
        )
        for k, v in _usage_dict(response.usage).items():
            totals[k] = totals.get(k, 0) + v
        if response.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": response.content})
    text = "".join(getattr(b, "text", "") for b in response.content if getattr(b, "type", "") == "text")
    return RunResult(payload=extract_json(text), usage=totals, cost_usd=estimate_cost(totals), raw_text=text)


def append_ledger(day: date, result: RunResult, ledger: Path = COST_LEDGER) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    new = not ledger.exists()
    with ledger.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_at_utc", "day", "agent", "model", "input_tokens", "output_tokens",
                        "web_search_requests", "web_fetch_requests", "cost_usd"])
        u = result.usage
        w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), day.isoformat(), "Gazeteci", MODEL,
                    u.get("input_tokens", 0), u.get("output_tokens", 0), u.get("web_search_requests", 0),
                    u.get("web_fetch_requests", 0), f"{result.cost_usd:.4f}"])
