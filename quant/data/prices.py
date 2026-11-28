"""Fiyat verisi: Yahoo Finance'ten günlük kapanışlar."""

from __future__ import annotations

import pandas as pd


def fetch_closes(ticker: str, period: str = "2y") -> pd.Series:
    """Bir sembolün günlük kapanış fiyatlarını döndürür.

    Dönen seri: index = işlem günü (saat dilimi olmadan), değer = kapanış fiyatı.
    """
    import yfinance as yf  # yalnızca veri çekerken gerekir

    history = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=False)
    if history.empty:
        raise RuntimeError(f"{ticker} için veri gelmedi. İnternet bağlantısını kontrol et.")

    closes = history["Close"].dropna()
    index = pd.DatetimeIndex(closes.index)
    if index.tz is not None:
        index = index.tz_localize(None)
    closes.index = index.normalize()
    closes = closes[~closes.index.duplicated(keep="last")].sort_index()
    closes.name = ticker
    return closes.astype(float)
