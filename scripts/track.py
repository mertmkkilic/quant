"""Canlı takip: dondurulmuş tahminleri bugüne kadarki gerçek fiyatlarla karşılaştırır.

Kullanım:
    uv run python scripts/track.py --label baslangic
Çıktılar: data/journal/<etiket>/ (episodes.json, tracking/*.csv, *_sapma.png, insan_takip.csv)
"""

from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

from quant.config import FORECAST_DIR, HUMAN_DIR, INSTRUMENTS, JOURNAL_DIR
from quant.data.adjusted import fetch_adjusted
from quant.deviation.chart import plot_deviation
from quant.deviation.engine import track_human_record
from quant.deviation.journal import build_journal, record_stem, write_outputs
from quant.deviation.report import print_episodes


def _load(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    p = argparse.ArgumentParser(description="Canlı sapma takibi")
    p.add_argument("--label", required=True)
    a = p.parse_args()

    out_dir = JOURNAL_DIR / a.label
    out_dir.mkdir(parents=True, exist_ok=True)

    shock_records, model_records, actual_by_inst, history_by_inst = {}, [], {}, {}
    shock_actual_by_inst = {}
    human_rows = []
    for code, inst in INSTRUMENTS.items():
        records = [_load(f) for f in sorted(FORECAST_DIR.glob(f"{code}_*_{a.label}*.json"))]
        if not records:
            continue
        anchor = pd.Timestamp(records[0]["forecast"]["anchor_date"])
        closes, adjusted, res = fetch_adjusted(inst.ticker, period="1y", anchor=anchor)
        shock_actual_by_inst[code] = adjusted[adjusted.index > anchor]
        if res is not None:
            after = res.rolls[res.rolls["date"] > anchor]
            for _, r in after.iterrows():
                print(f"  {inst.name}: {r['date']:%Y-%m-%d} kontrat geçişi düzeltildi "
                      f"(ham %{r['raw_pct']:+.2f} → ikizden %{r['proxy_pct']:+.2f})")
        actual = closes[closes.index > anchor]
        actual_by_inst[code], history_by_inst[code] = actual, closes
        model_records += records
        v1 = [r for r in records if r.get("model_version") == "v1"]
        shock_records[code] = v1[0] if v1 else records[0]

        for hf in sorted(HUMAN_DIR.glob(f"{code}_*_{a.label}.json")):
            human = _load(hf)
            ht = track_human_record(human, actual, records[0]["forecast"]["anchor_price"])
            if len(ht):
                last = ht.iloc[-1]
                human_rows.append({
                    "instrument": code, "date": f"{ht.index[-1]:%Y-%m-%d}", "actual": round(last["actual"], 2),
                    "target": human["forecast"]["target"], "progress_pct": round(last["progress_pct"], 1),
                    "in_range": bool(last["in_range"]),
                })

    days = {c: len(v) for c, v in actual_by_inst.items()}
    print(f"\nCanlı takip · etiket {a.label} · tahminden sonraki işlem günü: {days}")
    if not any(days.values()):
        print("Tahmin gününden bu yana yeni kapanış yok. İlk işlem gününden sonra tekrar çalıştır.")
        return 0

    episodes, shocks, tracked = build_journal(shock_records, model_records, actual_by_inst, shock_actual_by_inst)
    write_outputs(out_dir, episodes, shocks, tracked)
    print_episodes(episodes)

    if human_rows:
        pd.DataFrame(human_rows).to_csv(out_dir / "insan_takip.csv", index=False)
        print("İNSAN TAHMİNLERİ")
        for r in human_rows:
            name = INSTRUMENTS[r["instrument"]].name
            print(f"  {name:<14} {r['actual']:>10,.2f} · hedefe yol: %{r['progress_pct']:>6.1f} · "
                  f"aralıkta: {'evet' if r['in_range'] else 'hayır'}")
        print()

    for code, rec in shock_records.items():
        if days.get(code):
            inst = INSTRUMENTS[code]
            stem = record_stem(rec)
            plot_deviation(inst.name, inst.unit, history_by_inst[code], rec, tracked[stem], shocks[code],
                           [e for e in episodes if e.instrument == code], out_dir / f"{code}_sapma.png")
    print(f"Çıktılar: data/journal/{a.label}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
