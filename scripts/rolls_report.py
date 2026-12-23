"""Vadeli kontrat geçiş raporu: hangi günlerde ne kadar sahte sıçrama vardı?

Kullanım:
    uv run python scripts/rolls_report.py
"""

from __future__ import annotations

import sys

import pandas as pd

from quant.config import DATA_DIR
from quant.data.adjusted import fetch_adjusted


def main() -> int:
    out_dir = DATA_DIR / "rolls"
    out_dir.mkdir(parents=True, exist_ok=True)
    for ticker, name in (("BZ=F", "Brent"), ("GC=F", "Altın")):
        raw, adj, res = fetch_adjusted(ticker, period="2y")
        if res is None:
            print(f"{name}: düzeltme yapılamadı")
            continue
        res.rolls.to_csv(out_dir / f"{ticker.replace('=', '_')}_rolls.csv", index=False, float_format="%.3f")
        big = res.rolls[res.rolls["gap_pct"].abs() >= 0.5]
        print(f"\n{name} ({ticker}) · ikiz {res.twin} · β = {res.beta:.3f} · geçiş günü: {len(res.rolls)} · "
              f"|sıçrama| ≥ %0.5 olan: {len(big)}")
        print(f"{'Tarih':<12}{'Ham':>9}{'İkizden':>10}{'Sıçrama':>10}")
        for _, r in res.rolls.tail(14).iterrows():
            print(f"{r['date']:%Y-%m-%d}  {r['raw_pct']:+7.2f}%  {r['proxy_pct']:+7.2f}%  {r['gap_pct']:+7.2f}%")
        total = (raw.iloc[-1] / raw.iloc[0] - 1) * 100
        total_adj = (adj.iloc[-1] / adj.iloc[0] - 1) * 100
        print(f"2 yıllık toplam değişim · ham %{total:+.1f} · düzeltilmiş %{total_adj:+.1f}")
    print(f"\nÇıktı: data/rolls/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
