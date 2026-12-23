"""Vadeli kontrat geçiş (roll) düzeltmesi: "ikiz enstrüman" yöntemi.

SORUN
    BZ=F (Brent) ve GC=F (altın) sürekli vadeli serilerdir. Yakın kontratın vadesi dolunca seri
    bir sonraki kontrata geçer. İki kontrat farklı fiyattan işlem gördüğü için o gün seride
    piyasada hiç yaşanmamış bir "sıçrama" oluşur. Savaş dönemi gibi yakın vadenin çok pahalı
    olduğu zamanlarda bu sıçrama %3'ü geçebilir: gerçek bir hareketi gizleyebilir ya da sahte
    bir şok üretebilir.

ÇÖZÜM (lise matematiğiyle)
    Her enstrümana, aynı gün kontrat değiştirmeyen bir "ikiz" seçilir:
        Brent (BZ=F) → WTI petrol (CL=F): Brent ayın başında, WTI ayın 20'si civarında geçiş yapar.
        Altın (GC=F) → altın fonu (GLD): fonun vadesi yoktur, hiç geçiş yapmaz.
    1. Geçiş olmayan günlerde, ana enstrümanın getirisi ile ikizinin getirisi arasındaki
       en uygun doğru bulunur:  r_ana ≈ β · r_ikiz   (en küçük kareler, doğru denklemi)
    2. Geçiş günlerinde ham getiri atılır, yerine ikizden tahmin konur:  r_düzeltilmiş = β · r_ikiz
    3. Aradaki fark (ham − tahmin) geçiş sıçramasıdır ve kayda geçer.
    4. Fiyat seviyesi, düzeltilmiş getiriler zincirlenerek yeniden kurulur:
           P(t) = P(çapa) · e^( r(çapa+1) + ... + r(t) )

GEÇİŞ GÜNLERİ
    Brent: ICE kuralına göre bir kontratın vadesi teslim ayından iki ay önceki ayın son iş
    gününde dolar; bu yüzden BZ=F her ayın İLK işlem gününde yeni kontrata geçer.
    Altın: takvim düzensizdir; ikizle arasındaki farkın olağandışı büyüdüğü günler aranır
    (ortanca mutlak sapmanın 4 katı) ve yalnızca bilinen geçiş pencerelerinde kabul edilir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd

from quant.mathlib.trend import fit_linear

# Altın (GC=F) bilinçli olarak listede yok: GC=F uzlaşma fiyatı New York saatiyle 13:30'da, GLD fonu ise
# 16:00'da kapanır. Bu 2,5 saatlik fark oynak günlerde ±%1-2'lik sahte "fark" üretir ve gerçek geçiş
# sıçramasından (altında tipik olarak yalnızca %0,3-0,6) büyüktür. Geçmiş veride yöntem altında yanlış
# alarm verdi (ör. 27 Ocak 2026), bu yüzden altın için düzeltme yapılmaz; küçük geçiş etkisi raporda
# sınırlılık olarak belirtilir.
TWINS = {"BZ=F": "CL=F"}
RESIDUAL_Z = 4.0
MIN_GAP = 0.0025  # %0.25'ten küçük farklar geçiş sayılmaz
GOLD_ROLL_MONTHS = {1, 3, 5, 7, 9, 11}  # Şubat/Nisan/... kontratlarına geçiş bir önceki ayın sonunda olur


@dataclass
class RollAdjustment:
    ticker: str
    twin: str
    beta: float
    log_returns: pd.Series  # düzeltilmiş günlük log getiriler
    rolls: pd.DataFrame  # date, raw_pct, proxy_pct, gap_pct


def log_returns(closes: pd.Series) -> pd.Series:
    return (closes / closes.shift(1)).apply(lambda v: math.log(v) if pd.notna(v) and v > 0 else float("nan")).iloc[1:]


def brent_roll_days(index: pd.DatetimeIndex) -> list[pd.Timestamp]:
    """Her ayın ilk işlem günü (serinin ilk günü hariç)."""
    days = []
    for prev, cur in zip(index[:-1], index[1:]):
        if (cur.year, cur.month) != (prev.year, prev.month):
            days.append(cur)
    return days


def _mad_sigma(values: pd.Series) -> float:
    """Ortanca mutlak sapma × 1.4826: aykırı değerlerden etkilenmeyen standart sapma tahmini."""
    med = values.median()
    return float((values - med).abs().median() * 1.4826)


def in_gold_roll_window(day: pd.Timestamp) -> bool:
    return (day.month in GOLD_ROLL_MONTHS and day.day >= 20) or ((day.month - 1) in GOLD_ROLL_MONTHS and day.day <= 3)


def residual_roll_days(r_main: pd.Series, r_twin: pd.Series, beta: float, window=in_gold_roll_window) -> list[pd.Timestamp]:
    resid = r_main - beta * r_twin
    sigma = _mad_sigma(resid.dropna())
    flagged = resid[(resid.abs() > RESIDUAL_Z * sigma) & (resid.abs() > MIN_GAP)]
    return [d for d in flagged.index if window(d)]


def _beta(r_main: pd.Series, r_twin: pd.Series, exclude: list[pd.Timestamp]) -> float:
    ok = r_main.index.difference(pd.DatetimeIndex(exclude))
    xs = [float(v) for v in r_twin.loc[ok]]
    ys = [float(v) for v in r_main.loc[ok]]
    return fit_linear(xs, ys).slope


def adjust(main: pd.Series, twin: pd.Series, ticker: str) -> RollAdjustment:
    """Ana serinin geçiş günlerini ikizden tahmin edilen getiriyle değiştirir."""
    common = main.index.intersection(twin.index)
    r_main = log_returns(main.loc[common])
    r_twin = log_returns(twin.loc[common])
    keep = r_main.dropna().index.intersection(r_twin.dropna().index)
    r_main, r_twin = r_main.loc[keep], r_twin.loc[keep]

    if ticker == "BZ=F":
        rolls = [d for d in brent_roll_days(main.index) if d in keep]
        beta = _beta(r_main, r_twin, rolls)
    else:
        beta0 = _beta(r_main, r_twin, [])
        rolls = residual_roll_days(r_main, r_twin, beta0)
        beta = _beta(r_main, r_twin, rolls)

    adjusted = log_returns(main).copy()
    rows = []
    for d in rolls:
        proxy = beta * float(r_twin.loc[d])
        raw = float(adjusted.loc[d])
        adjusted.loc[d] = proxy
        rows.append({"date": d, "raw_pct": (math.exp(raw) - 1) * 100, "proxy_pct": (math.exp(proxy) - 1) * 100,
                     "gap_pct": (math.exp(raw - proxy) - 1) * 100})
    return RollAdjustment(ticker, TWINS.get(ticker, ""), beta, adjusted,
                          pd.DataFrame(rows, columns=["date", "raw_pct", "proxy_pct", "gap_pct"]))


def chain_levels(raw: pd.Series, adj_returns: pd.Series, anchor: pd.Timestamp | None = None) -> pd.Series:
    """Düzeltilmiş getirileri zincirleyip fiyat serisi kurar.

    Çapa günündeki fiyat ham fiyata eşit tutulur (varsayılan: son gün). Çapadan önceki günler
    geriye, sonraki günler ileriye doğru zincirlenir.
    """
    anchor = anchor if anchor is not None else raw.index[-1]
    anchor = raw.index[raw.index <= anchor][-1]
    r = adj_returns.reindex(raw.index).fillna(0.0)
    cum = r.cumsum()
    level = raw.loc[anchor] * (cum - cum.loc[anchor]).apply(math.exp)
    return level.rename(raw.name)
