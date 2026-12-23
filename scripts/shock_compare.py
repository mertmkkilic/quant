"""Canlı takip ile geriye dönük denemenin şok ölçümlerini aynı günlerde yan yana koyar.

Yeni ölçüm yapmaz; track.py ve replay.py'nin yazdığı dosyaları okur.

Kullanım:
    uv run python scripts/shock_compare.py --instrument NAS100
Çıktı: data/report_tables/tablo_sok_canli_replay.csv
"""

from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

from quant.config import FORECAST_DIR, JOURNAL_DIR, REPLAY_DIR, TABLE_DIR


def merge_shocks(live: pd.DataFrame, replay: pd.DataFrame, sigma_live: float, sigma_replay: float) -> pd.DataFrame:
    """Ortak günler. z5_canli ilk 4 gün boştur: 5 günlük getiri için çapadan sonra 5 işlem günü gerekir."""
    m = live.add_suffix("_canli").join(replay.add_suffix("_replay"), how="inner")
    return pd.DataFrame({
        "getiri_yuzde": m["ret_1d_pct_canli"],
        "sigma_canli_yuzde": sigma_live * 100, "sigma_replay_yuzde": sigma_replay * 100,
        "z1_canli": m["z_1d_canli"], "z1_replay": m["z_1d_replay"],
        "z5_canli": m["z_5d_canli"], "z5_replay": m["z_5d_replay"],
        "sok_canli": m["shock_canli"], "sok_replay": m["shock_replay"],
    }).rename_axis("tarih")


def main() -> int:
    p = argparse.ArgumentParser(description="Canlı / geriye dönük şok karşılaştırması")
    p.add_argument("--instrument", default="NAS100")
    p.add_argument("--label", default="baslangic")
    p.add_argument("--anchor", default="2026-08-31")
    a = p.parse_args()

    def shocks(folder):
        return pd.read_csv(folder / "tracking" / f"{a.instrument}_sok.csv", index_col="date")

    def sigma(folder, pattern):
        path = sorted(folder.glob(pattern))[-1]
        return json.loads(path.read_text(encoding="utf-8"))["forecast"]["sigma_daily"]

    t = merge_shocks(shocks(JOURNAL_DIR / a.label), shocks(REPLAY_DIR / a.anchor),
                     sigma(FORECAST_DIR, f"{a.instrument}_*_{a.label}_v1.json"),
                     sigma(REPLAY_DIR / a.anchor, f"{a.instrument}_*_v1.json"))
    t.to_csv(TABLE_DIR / "tablo_sok_canli_replay.csv", float_format="%.3f")
    print(t.round(2).to_string(na_rep="-"))
    print(f"\nŞok günü: canlı {int(t['sok_canli'].sum())}, geriye dönük {int(t['sok_replay'].sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
