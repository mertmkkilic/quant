"""Kontrat geçişlerinden arındırılmış fiyat serisi."""

from __future__ import annotations

import pandas as pd

from quant.data.prices import fetch_closes
from quant.data.rolls import TWINS, RollAdjustment, adjust, chain_levels


def fetch_adjusted(
    ticker: str, period: str = "2y", anchor: pd.Timestamp | None = None, offline: bool = False
) -> tuple[pd.Series, pd.Series, RollAdjustment | None]:
    """(ham seri, düzeltilmiş seri, düzeltme kaydı) döndürür.

    Düzeltilmiş seride çapa günündeki fiyat ham fiyata eşittir; böylece o gün dondurulmuş
    bir tahminle doğrudan karşılaştırılabilir. Vadeli olmayan enstrümanlarda (Nasdaq-100)
    iki seri aynıdır.
    """
    raw = fetch_closes(ticker, period=period, offline=offline)
    twin_ticker = TWINS.get(ticker)
    if not twin_ticker:
        return raw, raw, None
    try:
        twin = fetch_closes(twin_ticker, period=period, offline=offline)
    except Exception as exc:  # ikiz alınamazsa ham seriyle devam et, ama bunu açıkça söyle
        print(f"  ! {ticker}: ikiz {twin_ticker} alınamadı ({exc}); kontrat geçişi düzeltilemedi.")
        return raw, raw, None
    res = adjust(raw, twin, ticker)
    return raw, chain_levels(raw, res.log_returns, anchor), res
