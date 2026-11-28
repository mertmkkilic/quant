"""Model v1: sönümlü trend + ileriye dönük oynaklık + çift bant.

v0'dan farkları:
1. Trend sonsuza kadar uzatılmaz. Eğim her gün φ ile çarpılarak azalır
   (sönümlü trend). Toplam ilerleme bir geometrik dizi toplamıdır.
   φ = 0 adayı "trend yok, fiyat yerinde sayar" anlamına gelir; finansta
   yenmesi en zor rakip budur ve model onu da sınava sokar.
2. Model seçimi tek bir sınava değil, geçmişteki 4 farklı başlangıç noktasından
   yapılan 4 sınavın ortalama yüzde hatasına dayanır.
3. Bant genişliği, mümkünse piyasanın kendi beklediği oynaklıktan
   (opsiyon fiyatlarından türetilen CBOE endeksleri) gelir. Endeks yoksa
   yakın günlere ağırlık veren standart sapma kullanılır.
4. İki bant çizilir: iç bant ±1σ (yaklaşık %68), dış bant ±2σ (yaklaşık %95).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from quant.config import (
    DAMPING_GRID,
    EWMA_LAMBDA,
    INNER_BAND_SIGMA,
    OUTER_BAND_SIGMA,
    TRADING_DAYS_PER_YEAR,
    TRAIN_DAYS,
    VALIDATION_DAYS,
    VALIDATION_ORIGINS,
    VALIDATION_SPACING,
)
from quant.forecast.calendar import future_trading_days
from quant.mathlib.stats import log_returns, mean, std, weighted_std
from quant.mathlib.trend import damped_steps, fit_exponential, fit_linear


@dataclass(frozen=True)
class BandPoint:
    date: str
    step: int
    forecast: float
    lower1: float  # iç bant alt (±1σ)
    upper1: float  # iç bant üst
    lower: float  # dış bant alt (±2σ)
    upper: float  # dış bant üst


@dataclass
class ForecastV1:
    model: str  # "linear" | "exponential" | "flat"
    phi: float  # sönümleme katsayısı
    params: dict[str, float]
    anchor_date: str
    anchor_price: float
    sigma_daily: float  # bantta kullanılan günlük σ
    vol_source: str  # "implied" | "weighted"
    sigma_candidates: dict[str, float | None]  # implied / weighted / realized (günlük)
    train_start: str
    train_end: str
    validation: dict[str, float]  # aday → ortalama yüzde hata
    points: list[BandPoint] = field(default_factory=list)


def _trend_rate(kind: str, prices: list[float]) -> float:
    """Doğrusal için günlük eğim m (fiyat/gün), üstel için günlük oran k."""
    xs = [float(i) for i in range(len(prices))]
    if kind == "linear":
        return fit_linear(xs, prices).slope
    return fit_exponential(xs, prices).k


def project(kind: str, rate: float, phi: float, anchor: float, h: int) -> float:
    """Bugünkü fiyattan başlayıp sönümlü trendle h gün ilerle."""
    s = damped_steps(phi, h)
    if kind == "linear":
        return anchor + rate * s
    return anchor * math.exp(rate * s)


def _candidates() -> list[tuple[str, float]]:
    out: list[tuple[str, float]] = [("flat", 0.0)]
    for kind in ("linear", "exponential"):
        for phi in DAMPING_GRID:
            if phi > 0:
                out.append((kind, phi))
    return out


def _label(kind: str, phi: float) -> str:
    return "flat" if kind == "flat" else f"{kind}@{phi:.2f}"


def select_model_v1(prices: list[float]) -> tuple[str, float, dict[str, float]]:
    """Geçmişteki birkaç başlangıç noktasından sınav yap, ortalama yüzde hatası en küçük adayı seç."""
    needed = TRAIN_DAYS + VALIDATION_DAYS + VALIDATION_SPACING * (VALIDATION_ORIGINS - 1)
    if len(prices) < needed:
        raise ValueError(f"v1 model seçimi için en az {needed} gün veri gerekir, {len(prices)} var.")

    n = len(prices)
    origins = [n - VALIDATION_DAYS - VALIDATION_SPACING * j for j in range(VALIDATION_ORIGINS)]

    scores: dict[str, float] = {}
    best: tuple[str, float] | None = None
    for kind, phi in _candidates():
        errors: list[float] = []
        for o in origins:
            train = prices[o - TRAIN_DAYS : o]
            test = prices[o : o + VALIDATION_DAYS]
            rate = 0.0 if kind == "flat" else _trend_rate(kind, train)
            for h, actual in enumerate(test, start=1):
                predicted = project("linear" if kind == "flat" else kind, rate, phi, train[-1], h)
                errors.append(abs(actual - predicted) / actual * 100)
        score = mean(errors)
        scores[_label(kind, phi)] = score
        if best is None or score < scores[_label(*best)]:
            best = (kind, phi)

    assert best is not None
    return best[0], best[1], scores


def daily_sigma_from_index(index_level: float) -> float:
    """CBOE oynaklık endeksi yıllık yüzde cinsindendir. Günlüğe çevir: (endeks/100) / √252"""
    return index_level / 100 / math.sqrt(TRADING_DAYS_PER_YEAR)


def build_forecast_v1(
    closes: pd.Series,
    horizon_end: str | pd.Timestamp,
    implied_vol_level: float | None = None,
) -> ForecastV1:
    series = closes.dropna()
    prices_all = [float(p) for p in series.values]
    kind, phi, scores = select_model_v1(prices_all)

    window = series.iloc[-TRAIN_DAYS:]
    prices = [float(p) for p in window.values]
    rate = 0.0 if kind == "flat" else _trend_rate(kind, prices)
    proj_kind = "linear" if kind == "flat" else kind

    returns = log_returns(prices)
    realized = std(returns)
    weighted = weighted_std(returns, EWMA_LAMBDA)
    implied = daily_sigma_from_index(implied_vol_level) if implied_vol_level else None
    sigma, source = (implied, "implied") if implied else (weighted, "weighted")

    anchor_date = window.index[-1]
    anchor_price = prices[-1]
    params = {"rate": rate}
    if kind == "linear":
        params["unit"] = "fiyat/gün"
    elif kind == "exponential":
        params["daily_growth_pct"] = (math.exp(rate) - 1) * 100
    if 0 < phi < 1:
        params["max_total_steps"] = phi / (1 - phi)

    result = ForecastV1(
        model=kind,
        phi=phi,
        params=params,
        anchor_date=anchor_date.strftime("%Y-%m-%d"),
        anchor_price=anchor_price,
        sigma_daily=sigma,
        vol_source=source,
        sigma_candidates={
            "implied": implied,
            "implied_index_level": implied_vol_level,
            "weighted": weighted,
            "realized": realized,
        },
        train_start=window.index[0].strftime("%Y-%m-%d"),
        train_end=anchor_date.strftime("%Y-%m-%d"),
        validation=scores,
    )

    for step, day in enumerate(future_trading_days(anchor_date, pd.Timestamp(horizon_end)), start=1):
        center = project(proj_kind, rate, phi, anchor_price, step)
        root = math.sqrt(step)
        in_spread = math.exp(INNER_BAND_SIGMA * sigma * root)
        out_spread = math.exp(OUTER_BAND_SIGMA * sigma * root)
        result.points.append(
            BandPoint(
                date=day.strftime("%Y-%m-%d"),
                step=step,
                forecast=center,
                lower1=center / in_spread,
                upper1=center * in_spread,
                lower=center / out_spread,
                upper=center * out_spread,
            )
        )
    if not result.points:
        raise ValueError("Ufuk tarihi son kapanıştan sonra olmalı.")
    return result
