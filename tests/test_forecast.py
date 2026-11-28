"""Tahmin üretimi ve dondurma testleri (sentetik veriyle, internetsiz)."""

import json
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
