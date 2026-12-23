"""Gazeteci arşivlerinden ve sapma epizodlarından nedensellik grafı kurar."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from quant.causal.graph import (
    TIER_CONFIDENCE,
    CausalGraph,
    Edge,
    Node,
    combine_sources,
    proximity_confidence,
)
from quant.config import INSTRUMENTS

EVENT_CONFIDENCE = {"high": 0.90, "medium": 0.70, "low": 0.40}
STORY_HINT_CONFIDENCE = 0.60  # olayın hikâyeye ait olduğu yalnızca ipucuysa
SAME_DAY_MARKET_FACTOR = 0.90  # kaynak, olay günü bu enstrümanın hareket ettiğini yazmışsa
MIN_EDGE_CONFIDENCE = 0.001  # sayısal alt sınır (modelleme penceresi değil)


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _tiers(sources: list[dict]) -> list[int]:
    return [int(s.get("tier", 3)) for s in sources if s.get("url")]


_NO_MOVE = re.compile(r"\b(yok|ilgisiz|bildirilmedi|aktarılmadı|belirtilmedi)$", re.IGNORECASE)


def _reports_move(text: str | None) -> bool:
    """Metin gerçekten bir hareket mi anlatıyor? "İlgisiz.", "Haberde yok", "Etki bildirilmedi (…)" hareket DEĞİLDİR.

    Yalnızca ilk cümlecik okunur ve rakam içermiyorsa bakılır: "+%3,33; neden belirtilmedi" bir hareket bildirir.
    """
    if not text or not text.strip():
        return False
    first = re.split(r"[;.(]", text.strip().replace("İ", "i"), maxsplit=1)[0].strip()
    return bool(re.search(r"\d", first)) or not _NO_MOVE.search(first)


def _event_node(ev: dict) -> Node:
    return Node(ev["event_id"], "olay", ev["date"], ev.get("title", ev["event_id"]),
                {"category": ev.get("category"), "summary": ev.get("summary"),
                 "sources": ev.get("sources", []), "moves": ev.get("market_moves_reported", {}),
                 "confidence": ev.get("confidence", "low")})


def _move_title(ep: dict) -> str:
    name = INSTRUMENTS[ep["instrument"]].name
    move = ep.get("peak_move_pct", ep.get("move_pct", 0.0))
    return f"{name} {move:+.1f}% ({ep['peak_date']})"


def _claim_node(g: CausalGraph, recap_id: str, claim: dict, i: int) -> str:
    """Piyasa özeti olayına bağlı iddiayı, iddianın kendisini anlatan ayrı bir neden düğümüne çevirir.

    "Nasdaq çöktü" düğümü neden olamaz; ama kaynağın o özette yazdığı neden
    ("borçlu AI şirketlerinin kâr endişesi") olabilir.
    """
    recap = g.nodes[recap_id]
    node_id = f"{recap_id}::iddia{i}"
    text = claim["cause"].strip()
    title = text if len(text) <= 90 else text[:87].rstrip() + "…"
    tier = int(claim.get("tier", 3))
    g.add_node(Node(node_id, "olay", recap.date, title,
                    {"category": "iddia", "summary": text, "confidence": "high" if tier <= 2 else "low",
                     "sources": [{"url": claim.get("source_url"), "publisher": claim.get("publisher"), "tier": tier}],
                     "moves": {}}))
    for e in list(g._incoming.get(recap_id, [])):
        if g.nodes[e.source].kind == "hikâye":
            g.add_edge(Edge(e.source, node_id, e.confidence, "hikâye"))
    return node_id


def build_graph(stories_file: Path | None, events_files: list[Path], episodes: list[dict]) -> CausalGraph:
    g = CausalGraph()
    claims: list[dict] = []
    links: list[dict] = []

    # 1) Hikâyeler ve kilometre taşları
    if stories_file and stories_file.exists():
        data = json.loads(stories_file.read_text(encoding="utf-8"))
        for st in data.get("stories", []):
            milestones = st.get("milestones", [])
            start = st.get("start_date") or min((m["date"] for m in milestones), default=None)
            if not start:
                continue
            g.add_node(Node(st["story_id"], "hikâye", start, st.get("title", st["story_id"]),
                            {"root_cause": st.get("root_cause"), "channels": st.get("transmission_channels", [])}))
            for m in milestones:
                if m["event_id"] not in g.nodes:
                    g.add_node(_event_node(m))
                if m["date"] >= start:
                    g.add_edge(Edge(st["story_id"], m["event_id"], EVENT_CONFIDENCE.get(m.get("confidence"), 0.4), "hikâye"))
            claims += st.get("causal_claims", [])

    # 2) Günlük olaylar
    for f in events_files:
        if not f.exists():
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        for st in data.get("new_stories", []):  # Gazeteci'nin günlük dosyasında açılan yeni hikâyeler
            if st.get("story_id") and st.get("start_date") and st["story_id"] not in g.nodes:
                g.add_node(Node(st["story_id"], "hikâye", st["start_date"], st.get("title", st["story_id"]),
                                {"root_cause": st.get("root_cause")}))
        for ev in data.get("events", []):
            if ev["event_id"] not in g.nodes:
                g.add_node(_event_node(ev))
            hint = ev.get("story_id") or ev.get("story_hint")
            if hint and hint.startswith("NEW:"):
                hint = "STORY-" + hint[4:]
            if hint in g.nodes and g.nodes[hint].date <= ev["date"]:
                g.add_edge(Edge(hint, ev["event_id"], STORY_HINT_CONFIDENCE, "hikâye"))
        claims += data.get("causal_claims", [])
        links += data.get("event_links", [])

    # 2b) Olay → olay bağlantıları: çok halkalı kanallar (savaş → petrol → enflasyon → Fed → altın)
    for ln in links:
        a, b = ln.get("from_event_id"), ln.get("to_event_id")
        if a in g.nodes and b in g.nodes and g.nodes[a].date <= g.nodes[b].date:
            conf = TIER_CONFIDENCE.get(int(ln.get("tier", 3)), 0.3)
            g.add_edge(Edge(a, b, conf, "kaynak",
                            [{"url": ln.get("source_url"), "relation": ln.get("relation"), "why": ln.get("explanation")}]))

    # 3) Fiyat hareketleri (şok epizodları)
    moves = [ep for ep in episodes if ep["layer"] == "şok"]
    for ep in moves:
        g.add_node(Node(ep["episode_id"], "hareket", ep["peak_date"], _move_title(ep),
                        {"z": ep["peak_z"], "instrument": ep["instrument"], "start": ep["start"], "end": ep["end"]}))

    # 4) Kaynakların açıkça yazdığı neden → sonuç bağlantıları
    for i, c in enumerate(claims):
        cause = c.get("cause_event_id")
        if not cause or cause not in g.nodes:
            continue
        conf = TIER_CONFIDENCE.get(int(c.get("tier", 3)), 0.3)
        evidence = [{"url": c.get("source_url"), "publisher": c.get("publisher"), "claim": c.get("effect")}]
        if g.nodes[cause].meta.get("category") == "piyasa" and c.get("cause"):
            cause = _claim_node(g, cause, c, i)
        effect_date = c.get("effect_date") or g.nodes[cause].date
        for ep in moves:
            if ep["instrument"] == c.get("effect_instrument") and ep["start"] <= effect_date <= ep["end"]:
                if g.nodes[cause].date <= ep["peak_date"]:
                    g.add_edge(Edge(cause, ep["episode_id"], conf, "kaynak", evidence))

    # 5) Piyasa kanıtı ve zaman yakınlığı: olay → hareket
    #    "piyasa" kategorisindeki olaylar piyasa özetleridir ("Nasdaq düştü"); hareketin kendisini
    #    anlatırlar, nedenini değil. Kendi kendini açıklamasın diye buradan bağlanmazlar;
    #    yalnızca kaynakların açıkça yazdığı neden → sonuç iddialarıyla (adım 4) bağlanabilirler.
    for ep in moves:
        code = ep["instrument"]
        for node in list(g.nodes.values()):
            if node.kind != "olay" or node.date > ep["peak_date"] or node.meta.get("category") == "piyasa":
                continue
            gap = _days(node.date, ep["peak_date"])
            reported = (node.meta.get("moves") or {}).get(code)
            if not _reports_move(reported):
                continue
            if ep["start"] <= node.date <= ep["end"]:
                conf = combine_sources(_tiers(node.meta.get("sources", []))) * SAME_DAY_MARKET_FACTOR
                conf = min(conf, EVENT_CONFIDENCE.get(node.meta.get("confidence"), 0.4))
                g.add_edge(Edge(node.node_id, ep["episode_id"], max(conf, 0.05), "piyasa",
                                [{"reported_move": reported}]))
            else:
                conf = proximity_confidence(gap)
                if conf >= MIN_EDGE_CONFIDENCE:
                    g.add_edge(Edge(node.node_id, ep["episode_id"], conf, "zaman"))
    return g
