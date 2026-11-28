"""Üç enstrüman için tahmin çizip dondurur.

Kullanım:
    uv run python scripts/freeze_forecast.py --label baslangic --end 2027-03-31
"""

from __future__ import annotations

import argparse
import sys

from quant.config import INSTRUMENTS
from quant.data.prices import fetch_closes
from quant.forecast.build import build_forecast
from quant.forecast.chart import plot_forecast
from quant.forecast.freeze import make_record, save_record


def main() -> int:
    parser = argparse.ArgumentParser(description="Tahmin dondur")
    parser.add_argument("--label", required=True, help="ör. baslangic, 2027Q1")
    parser.add_argument("--end", required=True, help="ufuk sonu, YYYY-MM-DD")
    parser.add_argument("--only", nargs="*", choices=list(INSTRUMENTS), help="yalnızca bu enstrümanlar")
    args = parser.parse_args()

    codes = args.only or list(INSTRUMENTS)
    print(f"\nTahmin donduruluyor · etiket: {args.label} · ufuk: {args.end}\n")
    header = f"{'Enstrüman':<14}{'Son kapanış':>14}{'Model':>12}{'Ufuk tahmini':>15}{'Bant (alt–üst)':>26}"
    print(header)
    print("-" * len(header))

    failures = 0
    for code in codes:
        inst = INSTRUMENTS[code]
        try:
            closes = fetch_closes(inst.ticker)
            forecast = build_forecast(closes, args.end)
            record = make_record(inst, closes, forecast, args.label)
            json_path = save_record(record)
            plot_forecast(closes, record, json_path.with_suffix(".png"))
        except Exception as exc:  # bir enstrüman hata verirse diğerleri devam etsin
            failures += 1
            print(f"{inst.name:<14} HATA: {exc}")
            continue

        last = forecast.points[-1]
        model_tr = "doğrusal" if forecast.model == "linear" else "üstel"
        band = f"{last.lower:,.2f} – {last.upper:,.2f}"
        print(
            f"{inst.name:<14}{forecast.anchor_price:>14,.2f}{model_tr:>12}"
            f"{last.forecast:>15,.2f}{band:>26}"
        )

    print("\nDosyalar: data/forecasts/ (JSON + PNG)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
