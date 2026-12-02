"""Gazeteci'yi bir işlem günü için çalıştırır.

Kullanım:
    uv run python scripts/gazeteci.py                     # son tamamlanmış işlem günü
    uv run python scripts/gazeteci.py --date 2026-12-01
    uv run python scripts/gazeteci.py --date 2026-12-01 --dry-run   # API'yi çağırmadan istemi göster
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

import pandas as pd

from quant.agents import gazeteci as gz
from quant.agents.validate import validate_daily
from quant.config import INSTRUMENTS
from quant.data.prices import fetch_closes


def _archive() -> tuple[list[dict], list[dict], dict[str, str]]:
    stories, events = [], []
    sf = gz.EVENTS_DIR / "stories_2026.json"
    if sf.exists():
        data = json.loads(sf.read_text(encoding="utf-8"))
        for s in data.get("stories", []):
            stories.append({"story_id": s["story_id"], "title": s.get("title", "")})
            events += s.get("milestones", [])
    for f in sorted(gz.EVENTS_DIR.glob("events_*.json")) + sorted(gz.DAILY_DIR.glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        events += data.get("events", [])
        for s in data.get("new_stories", []):
            stories.append({"story_id": s["story_id"], "title": s.get("title", "")})
    events.sort(key=lambda e: e["date"])
    known = {e["event_id"]: e["date"] for e in events}
    return stories, events, known


def _moves(day: date) -> dict[str, float | None]:
    out = {}
    for code, inst in INSTRUMENTS.items():
        try:
            closes = fetch_closes(inst.ticker, period="1mo")
            pct = closes.pct_change() * 100
            ts = pd.Timestamp(day)
            out[code] = round(float(pct.loc[ts]), 2) if ts in pct.index else None
        except Exception:
            out[code] = None
    return out


def _last_trading_day() -> date:
    closes = fetch_closes(INSTRUMENTS["NAS100"].ticker, period="1mo")  # bitmemiş seans zaten atılır
    return closes.index[-1].date()


def main() -> int:
    p = argparse.ArgumentParser(description="Gazeteci ajanı")
    p.add_argument("--date", help="YYYY-MM-DD (varsayılan: son tamamlanmış işlem günü)")
    p.add_argument("--dry-run", action="store_true", help="API'yi çağırma, yalnızca istemi göster")
    p.add_argument("--force", action="store_true", help="o gün için dosya varsa yine de çalıştır")
    a = p.parse_args()

    day = date.fromisoformat(a.date) if a.date else _last_trading_day()
    out_file = gz.DAILY_DIR / f"{day.isoformat()}.json"
    if out_file.exists() and not a.force:
        print(f"{out_file.name} zaten var. Yeniden çalıştırmak için --force kullan.")
        return 0

    stories, events, known = _archive()
    moves = _moves(day)
    prompt = gz.build_user_prompt(day, moves, stories, events)
    if a.dry_run:
        print(prompt)
        return 0

    spent = gz.month_spend()
    if spent >= gz.MONTHLY_BUDGET_USD:
        print(f"Aylık bütçe doldu ({spent:.2f} / {gz.MONTHLY_BUDGET_USD:.2f} USD). Gazeteci çalıştırılmadı.")
        return 1

    import anthropic

    from quant.keys import get_secret

    client = anthropic.Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))
    print(f"\nGazeteci çalışıyor · {day.isoformat()} · hareketler: {moves}")
    print("(birkaç dakika sürebilir: arama yapıyor ve kaynakları açıp okuyor)\n")
    result = gz.run(client, day, moves, stories, events)
    gz.append_ledger(day, result)

    clean, issues = validate_daily(result.payload, day, known)
    clean.update({"agent": "Gazeteci", "model": gz.MODEL, "usage": result.usage, "cost_usd": result.cost_usd})
    gz.DAILY_DIR.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    conf = {}
    for e in clean["events"]:
        conf[e["confidence"]] = conf.get(e["confidence"], 0) + 1
    print(f"Olay: {len(clean['events'])} {conf} · olay→olay bağlantısı: {len(clean['event_links'])} · "
          f"iddia: {len(clean['causal_claims'])} · kod denetiminde düzeltilen/atılan: {len(issues)}")
    for e in clean["events"]:
        print(f"  [{e['confidence']:<6}] {e['date']} {e['title']}")
    for ln in clean["event_links"]:
        print(f"  ↳ {ln['from_event_id']} —{ln['relation']}→ {ln['to_event_id']}")
    if issues:
        print("Denetim notları:")
        for i in issues[:10]:
            print(f"  · {i}")
    u = result.usage
    print(f"\nMaliyet: ~{result.cost_usd:.2f} USD (arama {u.get('web_search_requests', 0)}, "
          f"sayfa {u.get('web_fetch_requests', 0)}, girdi {u.get('input_tokens', 0):,} / çıktı "
          f"{u.get('output_tokens', 0):,} token) · bu ay toplam ~{gz.month_spend():.2f} USD")
    print(f"Çıktı: data/events/daily/{out_file.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
