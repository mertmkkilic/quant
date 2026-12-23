"""Kalibrasyon duyarlılığı: bant çarpanı k'yı seçmenin dört yolu, aynı yürüyen testte.

Bant yarı genişliği k · σ_beklenen · √h ile orantılıdır. Her çeyrekte k YALNIZCA önceki çeyreklerden bulunur:

    ham       : k = 1 (piyasa beklentisi olduğu gibi)
    ortanca   : k = ortanca(σ_gerçek / σ_beklenen)            (şu anki yöntem)
    yari_yol  : k = (1 + ortanca) / 2                         (ham ile ortancanın ortası)
    kirpilmis : k = max(ortanca, k95)                         (ortanca, ama k95'in altına inemez)

k95: geçmiş çeyreklerde ±2σ bandının günlerin %95'ini içermesi için gereken en küçük k.
    |z| < 2k  ⇔  k > |z| / 2   olduğundan   k95 = (geçmiş günlerin |z| değerlerinin 95. yüzdeliği) / 2

Yöntemler aynı veride karşılaştırıldığı için "en iyisini" buradan seçmek aşırı uyum riski taşır;
bu modül yalnızca ölçer, seçmez.
"""

from __future__ import annotations

import math

import pandas as pd

from quant.backtest.walkforward import MIN_K_HISTORY, QuarterResult, inside_share
from quant.mathlib.stats import mean, median, percentile

METHODS = ("ham", "ortanca", "yari_yol", "kirpilmis")
TARGET_1S, TARGET_2S = 68.3, 95.4  # normal dağılımda ±1σ ve ±2σ içindeki pay (%)
CLIP_COVERAGE = 95.0


def k_candidates(ratios: list[float], past_z: list[float]) -> dict[str, float]:
    """Geçmişten dört yöntemin k değeri. ratios: σ_gerçek/σ_beklenen, past_z: geçmiş günlerin z skorları."""
    m = median(ratios)
    k95 = percentile([abs(z) for z in past_z], CLIP_COVERAGE) / 2
    return {"ham": 1.0, "ortanca": m, "yari_yol": (1 + m) / 2, "kirpilmis": max(m, k95)}


def compare_methods(results: list[QuarterResult]) -> pd.DataFrame:
    """Çeyrek × yöntem başına bir satır; yalnızca en az 4 önceki çeyreği olan çeyrekler (hepsi aynı örneklem)."""
    rows = []
    for code in dict.fromkeys(r.instrument for r in results):
        ratios: list[float] = []
        past_z: list[float] = []
        for r in (r for r in results if r.instrument == code):
            if len(ratios) >= MIN_K_HISTORY:
                log_width = math.log(1 + r.width_1s_pct / 100)  # = 2·σ·√h
                for method, k in k_candidates(ratios, past_z).items():
                    rows.append({
                        "enstruman": code, "yontem": method, "baslangic": r.anchor, "k": k,
                        "kapsama_1s": inside_share(r.z_days, 1.0, k) * 100,
                        "kapsama_2s": inside_share(r.z_days, 2.0, k) * 100,
                        "genislik_1s": (math.exp(k * log_width) - 1) * 100,
                    })
            # Bu çeyrek yalnızca SONRAKİ çeyreklerin k'sına girer (walkforward.py ile aynı koşul)
            if r.sigma_implied is not None and r.sigma_realized == r.sigma_realized:
                ratios.append(r.sigma_realized / r.sigma_used)
                past_z += r.z_days
    return pd.DataFrame(rows)


def sensitivity_table(quarterly: pd.DataFrame) -> pd.DataFrame:
    """Enstrüman × yöntem özeti ve üç enstrümanın ortalaması."""
    out = []
    groups = [(c, g) for c, g in quarterly.groupby("enstruman", sort=False)] + [("ORTALAMA", quarterly)]
    for code, g in groups:
        for method in METHODS:
            m = g[g["yontem"] == method]
            ks = m["k"].tolist()
            c1, c2 = mean(m["kapsama_1s"].tolist()), mean(m["kapsama_2s"].tolist())
            out.append({
                "enstruman": code, "yontem": method, "ceyrek": len(m),
                "k_ortalama": mean(ks), "k_en_kucuk": min(ks), "k_en_buyuk": max(ks),
                "kapsama_1s": c1, "hedefe_fark_1s": c1 - TARGET_1S,
                "kapsama_2s": c2, "hedefe_fark_2s": c2 - TARGET_2S,
                "genislik_1s_yuzde": mean(m["genislik_1s"].tolist()),
            })
    return pd.DataFrame(out)
