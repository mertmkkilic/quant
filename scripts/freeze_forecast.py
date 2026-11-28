"""Üç enstrüman için model tahmini çizip dondurur.

Kullanım:
    uv run python scripts/freeze_forecast.py --label baslangic --end 2027-03-31 --version v1
"""

from __future__ import annotations

import argparse
import sys

from quant.config import INSTRUMENTS
from quant.data.prices import fetch_closes
from quant.forecast.build import build_forecast
from quant.forecast.build_v1 import build_forecast_v1
from quant.forecast.chart import plot_forecast
from quant.forecast.freeze import make_record, save_record


def _latest(series) -> float | None:
    s = series.dropna()
    return float(s.iloc[-1]) if len(s) else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Model tahmini dondur")
    parser.add_argument("--label", required=True, help="ör. baslangic, 2027Q1")
    parser.add_argument("--end", required=True, help="ufuk sonu, YYYY-MM-DD")
    parser.add_argument("--version", default="v1", choices=["v0", "v1"])
    parser.add_argument("--only", nargs="*", choices=list(INSTRUMENTS), help="yalnızca bu enstrümanlar")
    args = parser.parse_args()

    codes = args.only or list(INSTRUMENTS)
    print(f"\nModel {args.version} donduruluyor · etiket: {args.label} · ufuk: {args.end}\n")

    failures = 0
    for code in codes:
        inst = INSTRUMENTS[code]
        try:
            if args.version == "v0":
                closes = fetch_closes(inst.ticker, period="2y")
                forecast = build_forecast(closes, args.end)
            else:
                closes = fetch_closes(inst.ticker, period="2y")
                try:
                    vol_level = _latest(fetch_closes(inst.vol_ticker, period="1mo"))
                except Exception as exc:
                    print(f"  ! {inst.vol_ticker} alınamadı ({exc}); ağırlıklı σ kullanılacak.")
                    vol_level = None
                forecast = build_forecast_v1(closes, args.end, vol_level)
            record = make_record(inst, closes, forecast, args.label, args.version)
            json_path = save_record(record)
            plot_forecast(closes, record, json_path.with_suffix(".png"))
        except Exception as exc:  # bir enstrüman hata verirse diğerleri devam etsin
            failures += 1
            print(f"{inst.name}: HATA: {exc}\n")
            continue

        last = forecast.points[-1]
        print(f"{inst.name}  ({inst.ticker})")
        print(f"  Son kapanış ({forecast.anchor_date}): {forecast.anchor_price:,.2f}")
        if args.version == "v0":
            print(f"  Model: {forecast.model}")
            print(f"  {args.end} tahmini: {last.forecast:,.2f}   ±2σ: {last.lower:,.2f} – {last.upper:,.2f}\n")
            continue
        sc = forecast.sigma_candidates
        annual = lambda d: f"%{d * 252 ** 0.5 * 100:.1f}" if d else "—"  # noqa: E731
        print(f"  Model: {forecast.model}  φ={forecast.phi:.2f}")
        print(f"  Oynaklık (yıllık): piyasa beklentisi {annual(sc['implied'])} · "
              f"ağırlıklı {annual(sc['weighted'])} · geçmiş 1 yıl {annual(sc['realized'])}"
              f"  → kullanılan: {forecast.vol_source}")
        print(f"  {args.end} tahmini: {last.forecast:,.2f}")
        print(f"    ±1σ: {last.lower1:,.2f} – {last.upper1:,.2f}")
        print(f"    ±2σ: {last.lower:,.2f} – {last.upper:,.2f}\n")

    print("Dosyalar: data/forecasts/ (JSON + PNG)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
