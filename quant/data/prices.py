"""Fiyat verisi: Yahoo Finance'ten günlük kapanışlar.

Yahoo bazı sembollerde (ör. Brent, BZ=F) aralıklı olarak boş cevap döndürür:
aynı istek bir dakika önce çalışıp bir dakika sonra boş gelebilir. Bu yüzden:
1. Her istek kısa beklemelerle birkaç kez tekrarlanır.
2. Boş gelirse başlangıç tarihli ve daha kısa dönemli istekler denenir.
3. Başarılı her çekim yerel önbelleğe (data/cache/) yazılır. Yahoo tamamen
   cevapsız kalırsa son başarılı veri önbellekten okunur ve bu açıkça yazılır.
"""

from __future__ import annotations

import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from quant.config import CACHE_DIR

# Yahoo Finance'in kabul ettiği dönem değerleri.
VALID_PERIODS = ("1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max")
_PERIOD_DAYS = {"1mo": 31, "3mo": 92, "6mo": 183, "1y": 366, "2y": 731, "5y": 1827, "10y": 3653}
_FALLBACK_PERIODS = ("2y", "1y")
RETRY_WAITS = (2.0, 5.0)  # aynı isteği tekrar denemeden önce beklenecek saniyeler


def _attempts(period: str, today: date) -> list[dict]:
    """Sırayla denenecek istekler."""
    tries: list[dict] = [{"period": period}]
    if period in _PERIOD_DAYS:
        tries.append({"start": (today - timedelta(days=_PERIOD_DAYS[period])).isoformat()})
    for fallback in _FALLBACK_PERIODS:
        if fallback != period and _PERIOD_DAYS.get(fallback, 0) < _PERIOD_DAYS.get(period, 10**6):
            tries.append({"period": fallback})
    return tries


def _cache_path(ticker: str, cache_dir: Path) -> Path:
    safe = ticker.replace("^", "IDX_").replace("=", "_").replace("/", "_")
    return cache_dir / f"{safe}.csv"


def _clean(history: pd.DataFrame, ticker: str) -> pd.Series:
    closes = history["Close"].dropna()
    index = pd.DatetimeIndex(closes.index)
    if index.tz is not None:
        index = index.tz_localize(None)
    closes.index = index.normalize()
    closes = closes[~closes.index.duplicated(keep="last")].sort_index()
    closes.name = ticker
    return closes.astype(float)


def _write_cache(closes: pd.Series, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    old = _read_cache(path)
    if old is not None:  # eski ve yeni veriyi birleştir, yeni olan kazanır
        closes = pd.concat([old[~old.index.isin(closes.index)], closes]).sort_index()
    closes.rename("close").to_frame().to_csv(path, index_label="date")


def _read_cache(path: Path) -> pd.Series | None:
    if not path.exists():
        return None
    frame = pd.read_csv(path, parse_dates=["date"], index_col="date")
    return frame["close"].astype(float) if not frame.empty else None


def fetch_closes(
    ticker: str,
    period: str = "2y",
    cache_dir: Path = CACHE_DIR,
    retry_waits: tuple[float, ...] = RETRY_WAITS,
) -> pd.Series:
    """Bir sembolün günlük kapanış fiyatlarını döndürür.

    Dönen seri: index = işlem günü (saat dilimi olmadan), değer = kapanış fiyatı.
    """
    if period not in VALID_PERIODS:
        raise ValueError(f"Geçersiz dönem: {period}. Geçerli değerler: {', '.join(VALID_PERIODS)}")
    import yfinance as yf  # yalnızca veri çekerken gerekir

    cache_file = _cache_path(ticker, cache_dir)
    tried: list[str] = []
    for request in _attempts(period, date.today()):
        label = ", ".join(f"{k}={v}" for k, v in request.items())
        for wait in (0.0, *retry_waits):
            if wait:
                time.sleep(wait)
            tried.append(label)
            history = yf.Ticker(ticker).history(interval="1d", auto_adjust=False, **request)
            if history is not None and not history.empty:
                if len(tried) > 1:
                    print(f"  ({ticker}: {len(tried)}. denemede '{label}' ile alındı)")
                closes = _clean(history, ticker)
                _write_cache(closes, cache_file)
                return closes

    cached = _read_cache(cache_file)
    if cached is not None:
        horizon = pd.Timestamp(date.today() - timedelta(days=_PERIOD_DAYS.get(period, 731)))
        cached = cached[cached.index >= horizon].rename(ticker)
        print(f"  ! {ticker}: Yahoo cevap vermedi; önbellekteki veri kullanılıyor "
              f"(son kapanış {cached.index[-1]:%Y-%m-%d}).")
        return cached
    raise RuntimeError(f"{ticker} için veri gelmedi ve önbellek boş. Denenenler: {' | '.join(tried)}")
