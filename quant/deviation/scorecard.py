"""Tahmin karnesi: dondurulmuş her tahminin bugünkü ara notu.

Model (v0, v1): son kapanış tahmin çizgisinin yüzde kaç uzağında, kümülatif z kaç, iç ve dış
bandın içinde mi? İnsan: hedefe giden yolun yüzde kaçı alındı, fiyat %90 aralığının içinde mi?

İnsan tahmini 31 Mart 2027 içindir, günlük bir yolu ve bandı yoktur; bu yüzden yol/z sütunları
boş kalır. Fiyatın bugün aralık dışında olması tahminin yanlış olduğu anlamına GELMEZ.
"""

from __future__ import annotations

import pandas as pd

from quant.config import INNER_BAND_SIGMA, OUTER_BAND_SIGMA
from quant.deviation.engine import track_human_record, track_model_record


def model_row(record: dict, actual: pd.Series) -> dict | None:
    """Model tahmininin son ortak işlem günündeki durumu (henüz yeni kapanış yoksa None)."""
    tracked = track_model_record(record, actual)
    if tracked.empty:
        return None
    last = tracked.iloc[-1]
    return {
        "enstruman": record["instrument"],
        "tahminci": record.get("model_version", "v0"),
        "baslangic_tarihi": record["forecast"]["anchor_date"],
        "baslangic_fiyati": record["forecast"]["anchor_price"],
        "son_kapanis_tarihi": f"{tracked.index[-1]:%Y-%m-%d}",
        "islem_gunu": int(last["step"]),
        "son_kapanis": last["actual"],
        "tahmin_yolu": last["forecast"],
        "sapma_yuzde": last["dev_pct"],
        "z_kumulatif": last["z_cum"],
        "ic_bantta": bool(abs(last["z_cum"]) < INNER_BAND_SIGMA),
        "dis_bantta": bool(abs(last["z_cum"]) < OUTER_BAND_SIGMA),
    }


def human_row(record: dict, actual: pd.Series, anchor_date: str, anchor_price: float) -> dict | None:
    """İnsan tahmininin durumu. İlerleme = (son − başlangıç) / (hedef − başlangıç) · 100"""
    tracked = track_human_record(record, actual, anchor_price)
    if tracked.empty:
        return None
    last, fc = tracked.iloc[-1], record["forecast"]
    return {
        "enstruman": record["instrument"],
        "tahminci": fc["author"],
        "baslangic_tarihi": anchor_date,
        "baslangic_fiyati": anchor_price,
        "son_kapanis_tarihi": f"{tracked.index[-1]:%Y-%m-%d}",
        "islem_gunu": len(actual.dropna()),
        "son_kapanis": last["actual"],
        "hedef": fc["target"],
        "aralik_alt": fc["lower"],
        "aralik_ust": fc["upper"],
        "hedefe_ilerleme_yuzde": last["progress_pct"],
        "aralikta": bool(last["in_range"]),
    }


COLUMNS = [
    "enstruman", "tahminci", "baslangic_tarihi", "baslangic_fiyati", "son_kapanis_tarihi", "islem_gunu",
    "son_kapanis", "tahmin_yolu", "sapma_yuzde", "z_kumulatif", "ic_bantta", "dis_bantta",
    "hedef", "aralik_alt", "aralik_ust", "hedefe_ilerleme_yuzde", "aralikta",
]


def build_scorecard(models: list[dict], humans: list[dict], actual_by_inst: dict[str, pd.Series]) -> pd.DataFrame:
    """Bütün tahminler tek tabloda; actual_by_inst başlangıç gününden SONRAKİ ham kapanışlardır."""
    rows, anchors = [], {}
    for rec in models:
        anchors[rec["instrument"]] = (rec["forecast"]["anchor_date"], rec["forecast"]["anchor_price"])
        rows.append(model_row(rec, actual_by_inst[rec["instrument"]]))
    for rec in humans:
        rows.append(human_row(rec, actual_by_inst[rec["instrument"]], *anchors[rec["instrument"]]))
    table = pd.DataFrame([r for r in rows if r], columns=COLUMNS)
    order = {code: i for i, code in enumerate(anchors)}
    return table.sort_values("enstruman", key=lambda s: s.map(order), kind="stable").reset_index(drop=True)
