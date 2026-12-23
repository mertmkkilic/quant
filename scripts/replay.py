"""Geriye dönük deneme: geçmiş bir tarihte tahmin kurulmuş gibi yap, sonrasını sapma motoruyla incele.

Bu komut DONDURULMUŞ tahminlere dokunmaz; çıktılar data/replay/<tarih>/ altına yazılır.
Model yalnızca o tarihe kadarki veriyi görür (geleceği bilmez).

Kullanım:
    uv run python scripts/replay.py --anchor 2026-08-31
"""

from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

from quant.config import INSTRUMENTS, REPLAY_DIR
from quant.data.adjusted import fetch_adjusted
from quant.data.prices import fetch_closes
from quant.deviation.chart import plot_deviation
from quant.deviation.journal import build_journal, record_stem, write_outputs
from quant.deviation.report import print_episodes
from quant.forecast.build import build_forecast
from quant.forecast.build_v1 import build_forecast_v1
from quant.forecast.freeze import make_record


def main() -> int:
    p = argparse.ArgumentParser(description="Geriye dönük sapma denemesi")
    p.add_argument("--anchor", required=True, help="tahminin kurulduğu varsayılan gün, YYYY-MM-DD")
    p.add_argument("--horizon", help="tahmin ufku (varsayılan: başlangıçtan 4 ay sonra)")
    a = p.parse_args()

    anchor = pd.Timestamp(a.anchor)
    horizon = pd.Timestamp(a.horizon) if a.horizon else anchor + pd.DateOffset(months=4)
    out_dir = REPLAY_DIR / f"{anchor:%Y-%m-%d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"\nGeriye dönük deneme · tahmin günü {anchor:%Y-%m-%d} · ufuk {horizon:%Y-%m-%d}\n")

    shock_records, model_records, actual_by_inst, history_by_inst = {}, [], {}, {}
    shock_actual_by_inst = {}
    for code, inst in INSTRUMENTS.items():
        try:
            closes, adjusted, _ = fetch_adjusted(inst.ticker, period="2y", anchor=anchor)
            train = closes[closes.index <= anchor]
            try:
                vol = fetch_closes(inst.vol_ticker, period="1y")
                vol = vol[vol.index <= anchor]
                vol_level = float(vol.iloc[-1]) if len(vol) else None
            except Exception:
                vol_level = None
            v1 = make_record(inst, train, build_forecast_v1(train, horizon, vol_level), "replay", "v1")
            v0 = make_record(inst, train, build_forecast(train, horizon), "replay", "v0")
        except Exception as exc:
            print(f"{inst.name}: atlandı ({exc})")
            continue

        for rec in (v0, v1):
            (out_dir / f"{record_stem(rec)}.json").write_text(
                json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        actual_by_inst[code] = closes[closes.index > train.index[-1]]
        shock_actual_by_inst[code] = adjusted[adjusted.index > train.index[-1]]
        history_by_inst[code] = closes
        shock_records[code] = v1
        model_records += [v0, v1]

        f1 = v1["forecast"]
        src = "piyasa beklentisi" if f1["vol_source"] == "implied" else "ağırlıklı σ"
        print(f"{inst.name:<14} başlangıç {f1['anchor_price']:>10,.2f} · v1 {f1['model']} φ={f1['phi']:.2f} · "
              f"yıllık σ %{f1['sigma_daily'] * 252 ** 0.5 * 100:.1f} ({src}) · "
              f"{len(actual_by_inst[code])} gün gerçek veri")

    if not shock_records:
        print("Hiçbir enstrüman için veri alınamadı.")
        return 1

    episodes, shocks, tracked = build_journal(shock_records, model_records, actual_by_inst, shock_actual_by_inst)
    write_outputs(out_dir, episodes, shocks, tracked)
    print_episodes(episodes)

    for code, rec in shock_records.items():
        inst = INSTRUMENTS[code]
        stem = record_stem(rec)
        plot_deviation(inst.name, inst.unit, history_by_inst[code], rec, tracked[stem], shocks[code],
                       [e for e in episodes if e.instrument == code], out_dir / f"{code}_sapma.png")

    print(f"Çıktılar: data/replay/{anchor:%Y-%m-%d}/ (episodes.json, tracking/*.csv, *_sapma.png)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
