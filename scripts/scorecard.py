"""Tahmin karnesi: v0, v1 ve insan tahminlerinin bugünkü durumu.

Kullanım:
    uv run python scripts/scorecard.py --label baslangic
Çıktılar: data/report_tables/tablo_karne_canli.csv, data/report_figures/sekil_canli_<ENST>.png
"""

from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

from quant.config import FIGURE_DIR, FORECAST_DIR, HUMAN_DIR, INSTRUMENTS, TABLE_DIR
from quant.data.prices import fetch_closes
from quant.deviation.scorecard import build_scorecard
from quant.forecast.chart import REPORT_DPI, plot_comparison


def _load_all(directory, pattern: str) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(directory.glob(pattern))]


def main() -> int:
    p = argparse.ArgumentParser(description="Canlı tahmin karnesi")
    p.add_argument("--label", required=True)
    a = p.parse_args()
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    models, humans, actual = [], [], {}
    for code, inst in INSTRUMENTS.items():
        recs = _load_all(FORECAST_DIR, f"{code}_*_{a.label}.json") + _load_all(FORECAST_DIR, f"{code}_*_{a.label}_v1.json")
        if not recs:
            continue
        human = _load_all(HUMAN_DIR, f"{code}_*_{a.label}.json")
        closes = fetch_closes(inst.ticker, period="2y")
        actual[code] = closes[closes.index > pd.Timestamp(recs[0]["forecast"]["anchor_date"])]
        models += recs
        humans += human
        by_version = {r.get("model_version", "v0"): r for r in recs}
        plot_comparison(closes, inst.name, inst.unit, by_version.get("v0"), by_version.get("v1"),
                        human[-1] if human else None, FIGURE_DIR / f"sekil_canli_{code}.png",
                        live=True, dpi=REPORT_DPI)

    table = build_scorecard(models, humans, actual)
    if table.empty:
        print("Tahmin gününden bu yana yeni kapanış yok.")
        return 1
    out = TABLE_DIR / "tablo_karne_canli.csv"
    table.to_csv(out, index=False, float_format="%.3f")
    print(table.drop(columns=["baslangic_tarihi", "aralik_alt", "aralik_ust"]).round(2).to_string(index=False, na_rep=""))
    print(f"\nÇıktılar: {out} ve {FIGURE_DIR}/sekil_canli_*.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
