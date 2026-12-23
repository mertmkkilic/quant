"""Parmak izi ve navigasyon karnesi (geriye dönük deneme, doğrulanmış etiketlerle).

Önce replay.py ve navigate.py çalıştırılmış olmalı.

Kullanım:
    uv run python scripts/replay_scorecard.py --anchor 2026-08-31
Çıktılar: data/report_tables/tablo_parmakizi_navigasyon.csv ve ..._ozet.csv
"""

from __future__ import annotations

import argparse
import json
import sys

from quant.causal.scorecard import build_table, summarize
from quant.config import DATA_DIR, LABEL_DIR, REPLAY_DIR, TABLE_DIR


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    p = argparse.ArgumentParser(description="Parmak izi / navigasyon karnesi")
    p.add_argument("--anchor", required=True)
    a = p.parse_args()

    labels = _load(LABEL_DIR / f"replay_{a.anchor}.json")["labels"]
    roots = _load(LABEL_DIR / f"navigasyon_kokleri_{a.anchor}.json")["roots"]
    audits = _load(DATA_DIR / "events" / f"audit_replay_{a.anchor}.json")["audits"]
    episodes = _load(REPLAY_DIR / a.anchor / "episodes.json")["episodes"]
    navigation = _load(REPLAY_DIR / a.anchor / "navigation.json")
    # Hareketin yönü, Denetçi kaydındaki yüzdenin işaretinden okunur (ör. "BRENT -%10,94")
    directions = {x["episode_id"]: "aşağı" if " -%" in x["move"][:12] else "yukarı" for x in audits}

    table = build_table(labels, roots, audits, episodes, navigation, directions)
    summary = summarize(table)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(TABLE_DIR / "tablo_parmakizi_navigasyon.csv", index=False)
    summary.to_csv(TABLE_DIR / "tablo_parmakizi_navigasyon_ozet.csv", index=False, float_format="%.1f")
    print(table.drop(columns=["rota1_kok", "rota1_tetikleyici", "rota2_kok"]).to_string(index=False, na_rep=""))
    print("\n" + summary.round(1).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
