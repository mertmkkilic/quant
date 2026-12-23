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


def median(values: Sequence[float]) -> float:
    """Ortanca: sıralanmış değerlerin ortasındaki değer (çift sayıda değer varsa ortadaki ikisinin ortalaması).

    Ortalamadan farkı: tek bir aşırı değer (ör. COVID çeyreği) ortancayı neredeyse hiç etkilemez.
    """
    n = len(values)
    if n == 0:
        raise ValueError("Boş listenin ortancası alınamaz.")
    ordered = sorted(values)
    mid = n // 2
    return ordered[mid] if n % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def percentile(values: Sequence[float], p: float) -> float:
    """Yüzdelik: sıralanmış değerlerin yüzde p'sinin altında kaldığı nokta (p = 50 ortancadır).

    Sıra numarası  s = (n − 1) · p / 100.  s tam sayı değilse iki komşu değer arasında doğrusal geçilir:
        değer = x_alt + (s − alt) · (x_üst − x_alt)
    Lise karşılığı: sıralı veri, ortanca ve çeyreklikler.
    """
    if len(values) == 0:
        raise ValueError("Boş listenin yüzdeliği alınamaz.")
    if not 0 <= p <= 100:
        raise ValueError("p 0 ile 100 arasında olmalı.")
    ordered = sorted(values)
    position = (len(ordered) - 1) * p / 100
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (position - low) * (ordered[high] - ordered[low])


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


def weighted_std(returns: Sequence[float], lam: float = 0.94) -> float:
    """Yakın günlere daha çok ağırlık veren standart sapma (EWMA).

    Her gün varyans tahmini güncellenir:
        σ²_bugün = λ · σ²_dün + (1 − λ) · r²_dün
    Yani yeni tahmin, eski tahminle dünkü getirinin karesinin ağırlıklı
    ortalamasıdır. λ = 0.94 ile dünkü getiri %6, geçmişin tamamı %94 ağırlık alır;
    eski günlerin etkisi her gün 0.94 ile çarpılarak geometrik olarak söner.
    """
    if not 0 < lam < 1:
        raise ValueError("λ 0 ile 1 arasında olmalı.")
    if len(returns) < 20:
        raise ValueError("Ağırlıklı standart sapma için en az 20 getiri gerekir.")
    # Başlangıç: ilk 20 günün sıradan varyansı
    variance = std(returns[:20]) ** 2
    for r in returns[20:]:
        variance = lam * variance + (1 - lam) * r * r
    return math.sqrt(variance)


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


def pearson(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Pearson korelasyon katsayısı: iki değişken birlikte mi hareket ediyor?

        r = Σ(xi − x̄)(yi − ȳ) / √( Σ(xi − x̄)² · Σ(yi − ȳ)² )

    r = +1: tam aynı yönde, r = −1: tam ters yönde, r = 0: doğrusal ilişki yok.
    Lise karşılığı: iki değişkenli veri, saçılım grafiği ve doğrusal ilişkinin gücü.
    """
    if len(xs) != len(ys):
        raise ValueError("İki liste aynı uzunlukta olmalı.")
    if len(xs) < 2:
        raise ValueError("Korelasyon için en az 2 çift gerekir.")
    mx, my = mean(xs), mean(ys)
    sxy = sxx = syy = 0.0
    for x, y in zip(xs, ys):
        sxy += (x - mx) * (y - my)
        sxx += (x - mx) ** 2
        syy += (y - my) ** 2
    if sxx == 0 or syy == 0:
        raise ValueError("Hiç değişmeyen bir değişkenle korelasyon tanımsızdır.")
    return sxy / math.sqrt(sxx * syy)
