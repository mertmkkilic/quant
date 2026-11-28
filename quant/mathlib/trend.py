"""Trend modelleri: doğrusal ve üstel.

Lise karşılığı:
- Doğrusal trend  → doğru denklemi  y = m·x + n
- Üstel trend     → üstel fonksiyon P = A·e^(k·x); her iki tarafın
                    logaritması alınınca ln P = ln A + k·x, yani yine bir doğru.

"En uygun doğru" en küçük kareler yöntemiyle bulunur: noktaların doğruya
dikey uzaklıklarının karelerinin toplamını en küçük yapan m ve n seçilir.
Sonuç iki basit formüle iner:

    m = Σ(xi − x̄)(yi − ȳ) / Σ(xi − x̄)²
    n = ȳ − m·x̄
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from quant.mathlib.stats import mean


@dataclass(frozen=True)
class LinearFit:
    """y = slope·x + intercept"""

    slope: float  # m: x bir birim artınca y'nin değişimi (eğim)
    intercept: float  # n: x = 0 iken y

    def predict(self, x: float) -> float:
        return self.slope * x + self.intercept


@dataclass(frozen=True)
class ExponentialFit:
    """y = a·e^(k·x)"""

    a: float  # başlangıç seviyesi (x = 0 iken y)
    k: float  # sürekli büyüme oranı (günlük)

    def predict(self, x: float) -> float:
        return self.a * math.exp(self.k * x)

    @property
    def daily_growth_pct(self) -> float:
        """Günlük bileşik büyüme yüzdesi: (e^k − 1)·100"""
        return (math.exp(self.k) - 1.0) * 100.0


def damped_steps(phi: float, h: int) -> float:
    """Sönümlü trendde h gün sonunda toplam kaç "eğim adımı" ilerlenir.

    Birinci gün eğimin φ katı, ikinci gün φ² katı, ... h. gün φ^h katı kadar
    ilerlenir. Toplam bir geometrik dizi toplamıdır:

        φ + φ² + ... + φ^h = φ · (1 − φ^h) / (1 − φ)

    φ = 1 ise her gün tam eğim kadar ilerlenir (toplam = h).
    φ = 0 ise hiç ilerlenmez (toplam = 0).
    h sonsuza giderken toplam φ / (1 − φ) değerine yaklaşır: trend bir yerde durur.
    """
    if not 0 <= phi <= 1:
        raise ValueError("φ 0 ile 1 arasında olmalı.")
    if h < 0:
        raise ValueError("h negatif olamaz.")
    if phi == 1:
        return float(h)
    if phi == 0:
        return 0.0
    return phi * (1 - phi**h) / (1 - phi)


def fit_linear(xs: Sequence[float], ys: Sequence[float]) -> LinearFit:
    """En küçük kareler doğrusu."""
    if len(xs) != len(ys):
        raise ValueError("x ve y listeleri aynı uzunlukta olmalı.")
    if len(xs) < 2:
        raise ValueError("Doğru çizmek için en az 2 nokta gerekir.")
    x_bar = mean(xs)
    y_bar = mean(ys)
    numerator = 0.0
    denominator = 0.0
    for x, y in zip(xs, ys):
        numerator += (x - x_bar) * (y - y_bar)
        denominator += (x - x_bar) ** 2
    if denominator == 0:
        raise ValueError("Tüm x değerleri aynı; eğim tanımsız.")
    slope = numerator / denominator
    intercept = y_bar - slope * x_bar
    return LinearFit(slope=slope, intercept=intercept)


def fit_exponential(xs: Sequence[float], ys: Sequence[float]) -> ExponentialFit:
    """Üstel trend: ln(y) üzerine doğru çizip geri dönüştürür.

    ln y = ln a + k·x  →  doğrunun eğimi k, kesişimi ln a.
    """
    for y in ys:
        if y <= 0:
            raise ValueError("Üstel model için tüm y değerleri pozitif olmalı.")
    log_ys = [math.log(y) for y in ys]
    line = fit_linear(xs, log_ys)
    return ExponentialFit(a=math.exp(line.intercept), k=line.slope)
