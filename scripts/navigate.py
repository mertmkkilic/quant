"""Nedensellik navigasyonu: her şok için kök neden → kanal → tetikleyici yollarını bulur.

Kullanım:
    uv run python scripts/navigate.py --episodes data/replay/2026-08-31/episodes.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from quant.causal.build import build_graph
from quant.config import DATA_DIR

EVENTS_DIR = DATA_DIR / "events"


def main() -> int:
    p = argparse.ArgumentParser(description="Nedensellik navigasyonu")
    p.add_argument("--episodes", required=True)
    p.add_argument("--k", type=int, default=3, help="her hareket için gösterilecek yol sayısı")
    a = p.parse_args()

    episodes = json.loads(Path(a.episodes).read_text(encoding="utf-8"))["episodes"]
    graph = build_graph(EVENTS_DIR / "stories_2026.json", sorted(EVENTS_DIR.glob("events_*.json")) + sorted((EVENTS_DIR / "daily").glob("*.json")), episodes)
    kinds = {}
    for n in graph.nodes.values():
        kinds[n.kind] = kinds.get(n.kind, 0) + 1
    print(f"\nGraf: {kinds} · {len(graph.edges)} bağlantı\n")

    results = []
    for ep in [e for e in episodes if e["layer"] == "şok"]:
        res = graph.explain(ep["episode_id"], z=ep["peak_z"], k=a.k)
        results.append(res)
        print(f"■ {graph.nodes[ep['episode_id']].title}  (z {ep['peak_z']:+.1f}) → {res['verdict']}")
        for i, r in enumerate(res["routes"], start=1):
            chain = " → ".join(r["channel"]) if r["channel"] else "—"
            print(f"   {i}. güven {r['confidence']:.2f}")
            print(f"      kök neden : {r['root_cause']}")
            print(f"      kanal     : {chain}")
            print(f"      tetikleyici: {r['trigger']} ({r['trigger_date']}, {r['lead_days']} gün önce)")
        print()

    out = Path(a.episodes).with_name("navigation.json")
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Çıktı: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
