"""Model v1, sönümlü trend, ağırlıklı σ ve insan tahmini testleri (internetsiz)."""

import math

import numpy as np
import pandas as pd
import pytest

from quant.config import INSTRUMENTS
from quant.forecast.build_v1 import build_forecast_v1, daily_sigma_from_index, project, select_model_v1
from quant.forecast.freeze import make_human_record, save_record, verify_record
from quant.mathlib.stats import weighted_std
from quant.mathlib.trend import damped_steps


def _series(values, end="2026-11-27"):
    return pd.Series(values, index=pd.bdate_range(end=end, periods=len(values)), dtype=float)


@pytest.mark.parametrize("phi", [0.5, 0.9, 0.95, 0.98])
@pytest.mark.parametrize("h", [1, 5, 63])
def test_damped_steps_equals_explicit_sum(phi, h):
    assert damped_steps(phi, h) == pytest.approx(sum(phi**i for i in range(1, h + 1)), rel=1e-12)


def test_damped_steps_edges_and_limit():
    assert damped_steps(1.0, 40) == 40
    assert damped_steps(0.0, 40) == 0
    assert damped_steps(0.95, 10_000) == pytest.approx(0.95 / 0.05)


def test_weighted_std_matches_explicit_recursion():
    r = np.random.default_rng(3).normal(0, 0.01, 300)
    var = np.var(r[:20], ddof=1)
    for x in r[20:]:
        var = 0.94 * var + 0.06 * x * x
    assert weighted_std(r.tolist(), 0.94) == pytest.approx(math.sqrt(var), rel=1e-12)


def test_weighted_std_reacts_to_recent_calm():
    rng = np.random.default_rng(5)
    returns = np.concatenate([rng.normal(0, 0.04, 200), rng.normal(0, 0.008, 60)]).tolist()
    assert weighted_std(returns) < np.std(returns, ddof=1) / 2


def test_implied_index_to_daily_sigma():
    assert daily_sigma_from_index(25.2) == pytest.approx(0.252 / math.sqrt(252))


def test_flat_candidate_wins_on_random_walk_without_drift():
    rng = np.random.default_rng(11)
    prices = (100 * np.exp(np.cumsum(rng.normal(0, 0.01, 420)))).tolist()
    kind, phi, scores = select_model_v1(prices)
    assert "flat" in scores and len(scores) == 9
    assert scores[("flat" if kind == "flat" else f"{kind}@{phi:.2f}")] == min(scores.values())


def test_trend_candidate_wins_on_steady_growth():
    prices = [100 * math.exp(0.002 * i) for i in range(420)]
    kind, phi, _ = select_model_v1(prices)
    assert kind != "flat" and phi == 1.0


def test_v1_bands_nested_and_use_implied_when_given():
    rng = np.random.default_rng(9)
    closes = _series(80 * np.exp(np.cumsum(rng.normal(0.0003, 0.02, 420))))
    fc = build_forecast_v1(closes, "2027-03-31", implied_vol_level=40.0)
    assert fc.vol_source == "implied"
    assert fc.sigma_daily == pytest.approx(0.40 / math.sqrt(252))
    for p in fc.points:
        assert p.lower < p.lower1 < p.forecast < p.upper1 < p.upper

    fallback = build_forecast_v1(closes, "2027-03-31", implied_vol_level=None)
    assert fallback.vol_source == "weighted"


def test_project_linear_and_exponential():
    assert project("linear", 2.0, 1.0, 100, 10) == pytest.approx(120)
    assert project("exponential", 0.01, 1.0, 100, 10) == pytest.approx(100 * math.exp(0.1))
    assert project("linear", 2.0, 0.0, 100, 10) == pytest.approx(100)


def test_human_record_roundtrip(tmp_path):
    rec = make_human_record(INSTRUMENTS["XAUUSD"], "Mert", 4000, 3900, 4150, "2027-03-31", "test", "t")
    path = save_record(rec, tmp_path)
    assert verify_record(path)
    with pytest.raises(ValueError):
        make_human_record(INSTRUMENTS["XAUUSD"], "Mert", 3800, 3900, 4150, "2027-03-31", "", "t")
