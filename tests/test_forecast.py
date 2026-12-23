"""Tahmin üretimi ve dondurma testleri (sentetik veriyle, internetsiz)."""

import json
from datetime import date
import math

import numpy as np
import pandas as pd
import pytest

from quant.config import INSTRUMENTS
from quant.forecast.build import build_forecast, select_model
from quant.forecast.calendar import future_trading_days
from quant.forecast.freeze import make_record, save_record, verify_record


def _series(values, end="2026-11-27"):
    index = pd.bdate_range(end=end, periods=len(values))
    return pd.Series(values, index=index, dtype=float)


def test_trading_days_skip_holidays_and_weekends():
    days = future_trading_days(pd.Timestamp("2026-12-23"), pd.Timestamp("2027-01-05"))
    as_str = [d.strftime("%Y-%m-%d") for d in days]
    assert "2026-12-25" not in as_str  # Noel
    assert "2027-01-01" not in as_str  # Yılbaşı
    assert "2026-12-26" not in as_str  # cumartesi
    assert as_str[0] == "2026-12-24"


def test_model_selection_prefers_exponential_for_compounding_series():
    prices = [100 * math.exp(0.004 * i) for i in range(252)]
    best, errors = select_model(prices)
    assert best == "exponential"
    assert errors["exponential"] < errors["linear"]


def test_model_selection_prefers_linear_for_straight_series():
    prices = [100 + 0.5 * i for i in range(252)]
    best, _ = select_model(prices)
    assert best == "linear"


def test_forecast_starts_at_last_price_and_band_widens():
    rng = np.random.default_rng(7)
    values = 80 * np.cumprod(1 + rng.normal(0.0002, 0.015, 300))
    closes = _series(values)
    fc = build_forecast(closes, "2027-03-31")

    assert fc.anchor_price == pytest.approx(values[-1])
    assert fc.points[-1].date == "2027-03-31"
    widths = [p.upper / p.lower for p in fc.points]
    assert all(b > a for a, b in zip(widths, widths[1:]))
    for p in fc.points:
        assert p.lower < p.forecast < p.upper


def test_freeze_is_immutable_and_verifiable(tmp_path):
    values = [100 + 0.3 * i for i in range(260)]
    closes = _series(values)
    fc = build_forecast(closes, "2027-03-31")
    record = make_record(INSTRUMENTS["BRENT"], closes, fc, "test")
    path = save_record(record, tmp_path)

    assert verify_record(path)
    with pytest.raises(FileExistsError):
        save_record(record, tmp_path)

    tampered = json.loads(path.read_text())
    tampered["forecast"]["points"][0]["forecast"] += 1
    path.write_text(json.dumps(tampered))
    assert not verify_record(path)


def test_invalid_period_rejected_before_network():
    from quant.data.prices import fetch_closes

    with pytest.raises(ValueError):
        fetch_closes("BZ=F", period="3y")


class _FakeTicker:
    """Yahoo'yu taklit eder: yalnızca belirli istek türlerine ve belirli denemeden sonra veri döndürür."""

    calls: list = []
    answers_to: set = set()
    fail_first: int = 0

    def __init__(self, ticker):
        self.ticker = ticker

    def history(self, **kwargs):
        if "end" in kwargs:
            key = "chunk"
        else:
            key = kwargs.get("period") or "start"
        _FakeTicker.calls.append(key)
        if key not in _FakeTicker.answers_to or len(_FakeTicker.calls) <= _FakeTicker.fail_first:
            return pd.DataFrame()
        if key == "chunk":
            end = pd.Timestamp(kwargs["end"]) - pd.Timedelta(days=1)
            idx = pd.bdate_range(start=kwargs["start"], end=end, tz="America/New_York")
        else:
            idx = pd.bdate_range(end="2026-11-27", periods=500, tz="America/New_York")
        return pd.DataFrame({"Close": np.linspace(60, 95, len(idx))}, index=idx)


TODAY = date(2026, 11, 28)


@pytest.fixture
def fake_yahoo(monkeypatch):
    import sys
    import types

    _FakeTicker.calls = []
    _FakeTicker.answers_to = set()
    _FakeTicker.fail_first = 0
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=_FakeTicker))
    return _FakeTicker


@pytest.mark.parametrize(
    "answers, expected_calls",
    [
        ({"5y"}, ["5y"]),
        ({"start"}, ["5y", "start"]),
        ({"2y"}, ["5y", "start", "chunk", "2y"]),
    ],
)
def test_fetch_falls_back_when_yahoo_returns_empty(fake_yahoo, tmp_path, answers, expected_calls):
    from quant.data.prices import fetch_closes

    fake_yahoo.answers_to = answers
    closes = fetch_closes("BZ=F", period="5y", cache_dir=tmp_path, retry_waits=(), today=TODAY)
    assert fake_yahoo.calls == expected_calls
    assert len(closes) == 500 and closes.index.tz is None


def test_fetch_stitches_one_year_chunks_when_long_requests_fail(fake_yahoo, tmp_path):
    from quant.data.prices import fetch_closes

    fake_yahoo.answers_to = {"chunk"}
    closes = fetch_closes("BZ=F", period="2y", cache_dir=tmp_path, retry_waits=(), today=TODAY)
    assert fake_yahoo.calls == ["2y", "start", "chunk", "chunk", "chunk"]
    assert closes.index.is_unique and closes.index.is_monotonic_increasing
    assert closes.index[0] <= pd.Timestamp("2024-12-01") and closes.index[-1] >= pd.Timestamp("2026-11-27")


def test_fetch_retries_same_request_before_falling_back(fake_yahoo, tmp_path):
    from quant.data.prices import fetch_closes

    fake_yahoo.answers_to = {"2y"}
    fake_yahoo.fail_first = 2  # Yahoo ilk iki denemede boş döner
    fetch_closes("BZ=F", period="2y", cache_dir=tmp_path, retry_waits=(0, 0), today=TODAY)
    assert fake_yahoo.calls == ["2y", "2y", "2y"]


def test_fetch_uses_cache_when_yahoo_is_down(fake_yahoo, tmp_path):
    from quant.data.prices import fetch_closes

    fake_yahoo.answers_to = {"2y"}
    first = fetch_closes("BZ=F", period="2y", cache_dir=tmp_path, retry_waits=(), today=TODAY)
    assert (tmp_path / "BZ_F.csv").exists()

    fake_yahoo.answers_to = set()  # Yahoo tamamen çöktü
    second = fetch_closes("BZ=F", period="2y", cache_dir=tmp_path, retry_waits=(), today=TODAY)
    assert second.iloc[-1] == pytest.approx(first.iloc[-1])
    assert second.index[-1] == first.index[-1]


def test_short_fallback_is_completed_from_cache(fake_yahoo, tmp_path):
    from quant.data.prices import fetch_closes

    old = pd.Series(50.0, index=pd.bdate_range("2022-01-03", "2025-06-30"))
    old.rename("close").to_frame().to_csv(tmp_path / "BZ_F.csv", index_label="date")
    fake_yahoo.answers_to = {"2y"}
    closes = fetch_closes("BZ=F", period="5y", cache_dir=tmp_path, retry_waits=(), today=TODAY)
    assert closes.index[0] == pd.Timestamp("2022-01-03") and closes.index[-1] == pd.Timestamp("2026-11-27")
    fake_yahoo.calls = []
    offline = fetch_closes("BZ=F", period="5y", cache_dir=tmp_path, today=TODAY, offline=True)
    assert fake_yahoo.calls == [] and len(offline) == len(closes)


def test_fetch_raises_when_everything_empty_and_no_cache(fake_yahoo, tmp_path):
    from quant.data.prices import fetch_closes

    with pytest.raises(RuntimeError, match="Denenenler"):
        fetch_closes("BZ=F", period="5y", cache_dir=tmp_path, retry_waits=(), today=TODAY)
    assert fake_yahoo.calls == ["5y", "start", "chunk", "2y", "1y"]


@pytest.mark.parametrize(
    "now_utc, keeps_last",
    [
        ("2026-12-02T19:30:00+00:00", False),  # New York 14:30, seans açık → bugünkü satır canlı fiyat
        ("2026-12-02T22:30:00+00:00", True),  # New York 17:30, seans bitti
        ("2026-12-03T03:00:00+00:00", True),  # ertesi gün Türkiye sabahı
    ],
)
def test_unfinished_session_is_dropped(now_utc, keeps_last):
    from datetime import datetime

    from quant.data.prices import drop_unfinished_session

    closes = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2026-11-30", "2026-12-01", "2026-12-02"]))
    out = drop_unfinished_session(closes, datetime.fromisoformat(now_utc))
    assert (out.index[-1] == pd.Timestamp("2026-12-02")) is keeps_last
