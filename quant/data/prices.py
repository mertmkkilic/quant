"""Fiyat verisi: Yahoo Finance'ten günlük kapanışlar.

Yahoo bazı sembollerde (ör. Brent, BZ=F) uzun dönem isteklerine aralıklı olarak
boş cevap döndürür; aynı anda 1 yıllık istek çalışabilir. Bu yüzden veri sırayla
şu yollarla denenir, her istek kısa beklemelerle birkaç kez tekrarlanır:

1. İstenen dönem (ör. period=2y)
2. Aynı aralık başlangıç tarihiyle (start=...)
3. Aynı aralık 1 yıllık parçalar halinde (start/end) ve uç uca eklenerek
4. Daha kısa dönemler (2y, 1y); eksik kalan eski günler yerel önbellekten tamamlanır
5. Yerel önbellek (data/cache/): son başarılı veri, açıkça belirtilerek
"""

from __future__ import annotations

import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

import pandas as pd

from quant.config import CACHE_DIR

# Yahoo Finance'in kabul ettiği dönem değerleri.
VALID_PERIODS = ("1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max")
_PERIOD_DAYS = {"1mo": 31, "3mo": 92, "6mo": 183, "1y": 366, "2y": 731, "5y": 1827, "10y": 3653}
_FALLBACK_PERIODS = ("2y", "1y")
CHUNK_DAYS = 365
RETRY_WAITS = (2.0, 5.0)  # aynı isteği tekrar denemeden önce beklenecek saniyeler


def _cache_path(ticker: str, cache_dir: Path) -> Path:
    safe = ticker.replace("^", "IDX_").replace("=", "_").replace("/", "_")
    return cache_dir / f"{safe}.csv"


NEW_YORK = ZoneInfo("America/New_York")
SESSION_FINAL_HOUR_ET = 17  # 17:00 New York: hisse kapanışı (16:00) ve vadeli uzlaşma fiyatları kesinleşmiş olur


def drop_unfinished_session(closes: pd.Series, now: datetime | None = None) -> pd.Series:
    """Seansı henüz bitmemiş günün satırını atar.

    Yahoo, açık seans sırasında o günün CANLI fiyatını son satır olarak verir.
    Bu bir kapanış değildir; tahminle karşılaştırılırsa sahte sapma üretir.
    """
    if closes.empty:
        return closes
    now_et = (now or datetime.now(NEW_YORK)).astimezone(NEW_YORK)
    last = closes.index[-1]
    if last.date() >= now_et.date() and now_et.hour < SESSION_FINAL_HOUR_ET:
        return closes.iloc[:-1]
    return closes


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
        old = old[old.index <= closes.index[-1]]  # yeni verinin sonrasındaki eski satırlar bitmemiş seans kalıntısıdır
        closes = pd.concat([old[~old.index.isin(closes.index)], closes]).sort_index()
    closes.rename("close").to_frame().to_csv(path, index_label="date")


def _read_cache(path: Path) -> pd.Series | None:
    if not path.exists():
        return None
    frame = pd.read_csv(path, parse_dates=["date"], index_col="date")
    return frame["close"].astype(float) if not frame.empty else None


def _request(yf, ticker: str, request: dict, retry_waits: tuple[float, ...], tried: list[str]):
    """Bir isteği birkaç kez dener; veri gelirse DataFrame, gelmezse None döndürür."""
    label = ", ".join(f"{k}={v}" for k, v in request.items())
    for wait in (0.0, *retry_waits):
        if wait:
            time.sleep(wait)
        tried.append(label)
        history = yf.Ticker(ticker).history(interval="1d", auto_adjust=False, **request)
        if history is not None and not history.empty:
            return history
    return None


def fetch_closes(
    ticker: str,
    period: str = "2y",
    cache_dir: Path = CACHE_DIR,
    retry_waits: tuple[float, ...] = RETRY_WAITS,
    today: date | None = None,
    now: datetime | None = None,
    offline: bool = False,
) -> pd.Series:
    """Bir sembolün günlük kapanış fiyatlarını döndürür. offline=True: Yahoo'ya hiç sorma, önbelleği oku.

    Dönen seri: index = işlem günü (saat dilimi olmadan), değer = kapanış fiyatı.
    """
    if period not in VALID_PERIODS:
        raise ValueError(f"Geçersiz dönem: {period}. Geçerli değerler: {', '.join(VALID_PERIODS)}")
    today = today or date.today()
    cache_file = _cache_path(ticker, cache_dir)
    tried: list[str] = []
    span = _PERIOD_DAYS.get(period)
    horizon = pd.Timestamp(today - timedelta(days=span or 731))
    if offline:
        cached = _read_cache(cache_file)
        if cached is None:
            raise RuntimeError(f"{ticker}: önbellek boş, önce internetle çalıştır.")
        return cached[cached.index >= horizon].rename(ticker)

    import yfinance as yf  # yalnızca veri çekerken gerekir

    def done(history: pd.DataFrame, how: str) -> pd.Series:
        if len(tried) > 1:
            print(f"  ({ticker}: {len(tried)}. denemede {how} ile alındı)")
        closes = drop_unfinished_session(_clean(history, ticker), now)
        _write_cache(closes, cache_file)
        return closes

    # 1–2) Tam aralık: önce dönemle, sonra başlangıç tarihiyle
    full_requests = [{"period": period}]
    if span:
        full_requests.append({"start": (today - timedelta(days=span)).isoformat()})
    for request in full_requests:
        history = _request(yf, ticker, request, retry_waits, tried)
        if history is not None:
            return done(history, f"'{tried[-1]}'")

    # 3) Tam aralık, 1 yıllık parçalar halinde (en yeniden geriye)
    if span and span > CHUNK_DAYS + 1:
        pieces = []
        end = today + timedelta(days=1)
        covered = 0
        while covered < span:
            start = end - timedelta(days=CHUNK_DAYS)
            piece = _request(yf, ticker, {"start": start.isoformat(), "end": end.isoformat()}, retry_waits, tried)
            if piece is None:
                break
            pieces.append(piece)
            covered += CHUNK_DAYS
            end = start
        if pieces and covered > CHUNK_DAYS:
            return done(pd.concat(pieces[::-1]), f"{len(pieces)} parça")

    # 4) Daha kısa dönemler
    for fallback in _FALLBACK_PERIODS:
        if fallback != period and _PERIOD_DAYS[fallback] < (span or 10**6):
            history = _request(yf, ticker, {"period": fallback}, retry_waits, tried)
            if history is not None:
                recent = done(history, f"'period={fallback}' (istenenden kısa)")
                # Sessizce kısa veri döndürme: done() önbellekle birleştirdi, eski günleri oradan al
                merged = _read_cache(cache_file)
                merged = merged[merged.index >= horizon].rename(ticker)
                if len(merged) > len(recent):
                    print(f"  ({ticker}: {len(merged) - len(recent)} eski gün önbellekten tamamlandı)")
                    return merged
                print(f"  ! {ticker}: yalnızca {recent.index[0]:%Y-%m-%d} sonrası var, istenen {period} değil.")
                return recent

    # 5) Önbellek
    cached = _read_cache(cache_file)
    if cached is not None:
        cached = cached[cached.index >= horizon].rename(ticker)
        print(f"  ! {ticker}: Yahoo cevap vermedi; önbellekteki veri kullanılıyor "
              f"(son kapanış {cached.index[-1]:%Y-%m-%d}).")
        return cached
    raise RuntimeError(f"{ticker} için veri gelmedi ve önbellek boş. Denenenler: {' | '.join(tried)}")
