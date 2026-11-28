"""Tahmin üretimi: model seçimi, ileri projeksiyon ve genişleyen bant.

Yöntem (lise matematiğiyle):
1. Son 252 işlem gününün (yaklaşık 1 yıl) kapanışları alınır.
2. İki aday model var: doğrusal (y = m·x + n) ve üstel (y = a·e^(k·x)).
3. Model seçimi: verinin ilk 189 günüyle iki model de kurulur, son 63 günü
   "tahmin etmeleri" istenir. Ortalama mutlak hatası küçük olan kazanır.
4. Kazanan model 252 günün tamamıyla yeniden kurulur.
5. Projeksiyon bugünkü fiyattan başlar ve modelin eğimiyle ilerler:
       doğrusal: P(h) = P_bugün + m·h
       üstel:    P(h) = P_bugün · e^(k·h)
   (h = bugünden sonraki kaçıncı işlem günü)
6. Bant: günlük log getirilerin standart sapması σ ile
       alt = P(h) · e^(−2σ√h),  üst = P(h) · e^(+2σ√h)
   Belirsizlik zamanla büyüdüğü için bant √h ile genişleyen bir koni çizer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from quant.config import BAND_SIGMA, TRAIN_DAYS, VALIDATION_DAYS
from quant.forecast.calendar import future_trading_days
from quant.mathlib.stats import log_returns, mean_absolute_error, std
from quant.mathlib.trend import ExponentialFit, LinearFit, fit_exponential, fit_linear


@dataclass(frozen=True)
class ForecastPoint:
    date: str  # YYYY-MM-DD
    step: int  # h: bugünden sonraki kaçıncı işlem günü
    forecast: float
    lower: float
    upper: float


@dataclass
class Forecast:
    model: str  # "linear" | "exponential"
    params: dict[str, float]
    anchor_date: str  # son kapanışın tarihi
    anchor_price: float  # son kapanış
    sigma_daily: float  # günlük log getiri standart sapması
    train_start: str
    train_end: str
    validation_mae: dict[str, float]  # her adayın sınav hatası
    points: list[ForecastPoint] = field(default_factory=list)


def _project(model: LinearFit | ExponentialFit, anchor_price: float, step: int) -> float:
    """Bugünkü fiyattan başlayıp modelin eğimiyle `step` gün ilerle."""
    if isinstance(model, LinearFit):
        return anchor_price + model.slope * step
    return anchor_price * math.exp(model.k * step)


def _fit(kind: str, xs: list[float], ys: list[float]) -> LinearFit | ExponentialFit:
    return fit_linear(xs, ys) if kind == "linear" else fit_exponential(xs, ys)


def select_model(prices: list[float], validation_days: int = VALIDATION_DAYS) -> tuple[str, dict[str, float]]:
    """İlk kısımla kur, son `validation_days` günü tahmin ettir, hatası küçük olanı seç."""
    if len(prices) <= validation_days + 2:
        raise ValueError("Model seçimi için yeterli veri yok.")
    train = prices[:-validation_days]
    test = prices[-validation_days:]
    xs = [float(i) for i in range(len(train))]
    anchor = train[-1]

    errors: dict[str, float] = {}
    for kind in ("linear", "exponential"):
        model = _fit(kind, xs, train)
        predicted = [_project(model, anchor, h) for h in range(1, validation_days + 1)]
        errors[kind] = mean_absolute_error(test, predicted)

    best = min(errors, key=errors.get)
    return best, errors


def build_forecast(closes: pd.Series, horizon_end: str | pd.Timestamp) -> Forecast:
    """Kapanış serisinden dondurulmaya hazır bir tahmin üretir."""
    window = closes.dropna().iloc[-TRAIN_DAYS:]
    if len(window) < TRAIN_DAYS:
        raise ValueError(f"En az {TRAIN_DAYS} günlük veri gerekir, {len(window)} gün var.")

    prices = [float(p) for p in window.values]
    kind, errors = select_model(prices)

    xs = [float(i) for i in range(len(prices))]
    model = _fit(kind, xs, prices)
    sigma = std(log_returns(prices))

    anchor_date = window.index[-1]
    anchor_price = prices[-1]

    if isinstance(model, LinearFit):
        params = {"slope": model.slope, "intercept": model.intercept}
    else:
        params = {"a": model.a, "k": model.k, "daily_growth_pct": model.daily_growth_pct}

    result = Forecast(
        model=kind,
        params=params,
        anchor_date=anchor_date.strftime("%Y-%m-%d"),
        anchor_price=anchor_price,
        sigma_daily=sigma,
        train_start=window.index[0].strftime("%Y-%m-%d"),
        train_end=anchor_date.strftime("%Y-%m-%d"),
        validation_mae=errors,
    )

    for step, day in enumerate(future_trading_days(anchor_date, pd.Timestamp(horizon_end)), start=1):
        center = _project(model, anchor_price, step)
        spread = math.exp(BAND_SIGMA * sigma * math.sqrt(step))
        result.points.append(
            ForecastPoint(
                date=day.strftime("%Y-%m-%d"),
                step=step,
                forecast=center,
                lower=center / spread,
                upper=center * spread,
            )
        )
    if not result.points:
        raise ValueError("Ufuk tarihi son kapanıştan sonra olmalı.")
    return result
