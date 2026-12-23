"""Enstrümanlar arası kayan korelasyon ve kriz dönemi karşılaştırması.

Günlük (kontrat geçişinden arındırılmış) log getiriler kullanılır. Kriz dönemleri korelasyona
bakılarak değil, bilinen olay tarihleriyle seçildi; yoksa "farklı görünen dönemi kriz ilan etmiş" oluruz.

Belirsizlik: n günlük bir örneklemde, gerçek korelasyon 0 civarındaysa r'nin standart hatası yaklaşık 1/√n'dir.
İki dönemin farkı için √(1/n1 + 1/n2) kullanılır; |fark| bunun 2 katını aşarsa "belirgin" denir.
"""

from __future__ import annotations

import math

import pandas as pd

from quant.mathlib.stats import pearson

WINDOW = 60
PAIRS = (("BRENT", "NAS100"), ("BRENT", "XAUUSD"), ("NAS100", "XAUUSD"))
CRISES = (
    ("COVID çöküşü", "2020-02-20", "2020-06-30"),
    ("Rusya–Ukrayna savaşı", "2022-02-24", "2022-06-30"),
    ("İran savaşı", "2026-02-28", "2026-06-30"),
)


def rolling_correlation(returns: pd.DataFrame, a: str, b: str, window: int = WINDOW) -> pd.Series:
    """Her gün için son `window` ortak işlem gününün korelasyonu (o gün dahil, geleceğe bakmaz)."""
    xs, ys = returns[a].tolist(), returns[b].tolist()
    values = [pearson(xs[i - window:i], ys[i - window:i]) for i in range(window, len(xs) + 1)]
    return pd.Series(values, index=returns.index[window - 1:])


def crisis_table(returns: pd.DataFrame) -> pd.DataFrame:
    """Her çift için: her krizin kendi günlerindeki korelasyon ile kriz dışı günlerin korelasyonu."""
    calm_mask = pd.Series(True, index=returns.index)
    for _, start, end in CRISES:
        calm_mask.loc[start:end] = False
    calm = returns[calm_mask]
    rows = []
    for a, b in PAIRS:
        r0 = pearson(calm[a].tolist(), calm[b].tolist())
        rows.append({"cift": f"{a}-{b}", "donem": "Kriz dışı", "gun": len(calm), "korelasyon": r0})
        for name, start, end in CRISES:
            g = returns.loc[start:end]
            r = pearson(g[a].tolist(), g[b].tolist())
            se = math.sqrt(1 / len(g) + 1 / len(calm))
            rows.append({"cift": f"{a}-{b}", "donem": name, "baslangic": start, "bitis": end, "gun": len(g),
                         "korelasyon": r, "fark": r - r0, "standart_hata": se, "belirgin": abs(r - r0) > 2 * se})
    return pd.DataFrame(rows, columns=["cift", "donem", "baslangic", "bitis", "gun", "korelasyon", "fark",
                                       "standart_hata", "belirgin"])
