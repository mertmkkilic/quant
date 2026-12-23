"""Sapma günlüğü: üç enstrümanın takibini birleştirir, epizodlara parmak izi ekler, dosyaya yazar.

Depolama git-dostu metin dosyalarıdır (CSV / JSON): GitHub'da satır satır okunabilir,
her değişiklik commit geçmişinde görünür. Epizodlar fiyat verisinden YENİDEN ÜRETİLİR;
insan ve yapay zeka notları ayrı dosyada (notes/) tutulur ki yeniden üretimde kaybolmasın.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from quant.deviation.engine import (
    Episode,
    cumulative_episodes,
    shock_episodes,
    shock_table,
    track_model_record,
)
from quant.fingerprint.rules import classify


def record_stem(record: dict) -> str:
    version = record.get("model_version", "v0")
    base = f"{record['instrument']}_{record['forecast']['anchor_date']}_{record['label']}"
    return base if version == "v0" else f"{base}_{version}"


def _fingerprint_for(episode: Episode, shocks_by_inst: dict[str, pd.DataFrame]) -> dict:
    date = pd.Timestamp(episode.peak_date)
    col = f"z_{episode.peak_window}" if episode.peak_window in ("1d", "5d") else "z_1d"
    z = {}
    for code, table in shocks_by_inst.items():
        z[code] = float(table.loc[date, col]) if date in table.index and pd.notna(table.loc[date, col]) else None
    return classify(z)


def build_journal(
    shock_records: dict[str, dict],
    model_records: list[dict],
    actual_by_inst: dict[str, pd.Series],
    shock_actual_by_inst: dict[str, pd.Series] | None = None,
) -> tuple[list[Episode], dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """
    shock_records: enstrüman → şok katmanında kullanılacak tahmin kaydı (genelde v1)
    model_records: kümülatif katmanda izlenecek tüm model kayıtları (v0, v1, ...)
    actual_by_inst: piyasada kote edilen fiyatlar (kümülatif katman: tahminler bu fiyat üzerinedir)
    shock_actual_by_inst: kontrat geçişlerinden arındırılmış fiyatlar (şok katmanı: geçiş günü
        sıçraması sahte şok üretmesin). Verilmezse actual_by_inst kullanılır.
    """
    shock_src = shock_actual_by_inst or actual_by_inst
    shocks = {code: shock_table(rec, shock_src[code]) for code, rec in shock_records.items()}
    tracked = {record_stem(r): track_model_record(r, actual_by_inst[r["instrument"]]) for r in model_records}

    episodes: list[Episode] = []
    for code, table in shocks.items():
        episodes += shock_episodes(code, table)
    for rec in model_records:
        stem = record_stem(rec)
        episodes += cumulative_episodes(rec["instrument"], stem, tracked[stem])

    for ep in episodes:
        ep.fingerprint = _fingerprint_for(ep, shocks)
    episodes.sort(key=lambda e: (e.start, e.instrument, e.layer))
    return episodes, shocks, tracked


def write_outputs(
    out_dir: Path,
    episodes: list[Episode],
    shocks: dict[str, pd.DataFrame],
    tracked: dict[str, pd.DataFrame],
) -> None:
    (out_dir / "tracking").mkdir(parents=True, exist_ok=True)
    for code, table in shocks.items():
        table.round(4).to_csv(out_dir / "tracking" / f"{code}_sok.csv", index_label="date", date_format="%Y-%m-%d")
    for stem, table in tracked.items():
        table.round(4).to_csv(out_dir / "tracking" / f"{stem}.csv", index_label="date", date_format="%Y-%m-%d")
    payload = {"episodes": [e.to_dict() for e in episodes]}
    (out_dir / "episodes.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
