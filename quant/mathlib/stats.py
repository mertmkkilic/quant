"""Temel istatistik: ortalama, standart sapma, ortalama mutlak hata, log getiri.

Lise karşılığı: merkezi eğilim ve yayılım ölçüleri, logaritma.
"""

from __future__ import annotations

import math
from collections.abc import Sequence


def mean(values: Sequence[float]) -> float:
    """Aritmetik ortalama: x̄ = (x1 + x2 + ... + xn) / n"""
    n = len(values)
    if n == 0:
        raise ValueError("Boş listenin ortalaması alınamaz.")
    total = 0.0
    for v in values:
        total += v
    return total / n


def std(values: Sequence[float]) -> float:
    """Örneklem standart sapması: s = √( Σ(xi − x̄)² / (n − 1) )

    Değerlerin ortalamadan ortalama ne kadar uzaklaştığını ölçer.
    """
    n = len(values)
    if n < 2:
        raise ValueError("Standart sapma için en az 2 değer gerekir.")
    m = mean(values)
    squared_sum = 0.0
    for v in values:
        squared_sum += (v - m) ** 2
    return math.sqrt(squared_sum / (n - 1))


def mean_absolute_error(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Ortalama mutlak hata: MAE = Σ|gerçek − tahmin| / n

    Model seçiminde kullanılır: hatası küçük olan model kazanır.
    """
    if len(actual) != len(predicted):
        raise ValueError("Gerçek ve tahmin listeleri aynı uzunlukta olmalı.")
    if len(actual) == 0:
        raise ValueError("Boş listeyle hata hesaplanamaz.")
    total = 0.0
    for a, p in zip(actual, predicted):
        total += abs(a - p)
    return total / len(actual)


def log_returns(prices: Sequence[float]) -> list[float]:
    """Günlük log getiri: r_t = ln(P_t / P_(t−1))

    Küçük değişimlerde yüzde değişime çok yakındır (%1 artış ≈ 0.00995).
    """
    if len(prices) < 2:
        raise ValueError("Getiri için en az 2 fiyat gerekir.")
    out: list[float] = []
    for i in range(1, len(prices)):
        if prices[i] <= 0 or prices[i - 1] <= 0:
            raise ValueError("Fiyatlar pozitif olmalı.")
        out.append(math.log(prices[i] / prices[i - 1]))
    return out
