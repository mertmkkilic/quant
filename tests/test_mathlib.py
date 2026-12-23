"""Elle yazılmış matematiğin numpy/scipy ile karşılaştırmalı doğrulaması."""

import math

import numpy as np
import pytest
from scipy import stats as sps

from quant.mathlib.stats import log_returns, mean, mean_absolute_error, median, std
from quant.mathlib.trend import fit_exponential, fit_linear

RNG = np.random.default_rng(42)


def test_mean_matches_numpy():
    values = RNG.normal(100, 15, 500).tolist()
    assert mean(values) == pytest.approx(np.mean(values), rel=1e-12)


def test_std_matches_numpy_sample():
    values = RNG.normal(0, 2.5, 500).tolist()
    assert std(values) == pytest.approx(np.std(values, ddof=1), rel=1e-12)


def test_mae_simple_case():
    assert mean_absolute_error([1, 2, 3], [2, 2, 5]) == pytest.approx(1.0)


def test_log_returns_matches_numpy():
    prices = (100 * np.cumprod(1 + RNG.normal(0, 0.01, 300))).tolist()
    expected = np.diff(np.log(prices))
    assert log_returns(prices) == pytest.approx(expected.tolist(), rel=1e-12)


def test_linear_fit_matches_scipy():
    xs = np.arange(252, dtype=float)
    ys = 3.2 * xs + 70 + RNG.normal(0, 5, 252)
    ours = fit_linear(xs.tolist(), ys.tolist())
    ref = sps.linregress(xs, ys)
    assert ours.slope == pytest.approx(ref.slope, rel=1e-10)
    assert ours.intercept == pytest.approx(ref.intercept, rel=1e-10)


def test_linear_fit_exact_line():
    line = fit_linear([0, 1, 2, 3], [5, 7, 9, 11])
    assert line.slope == pytest.approx(2.0)
    assert line.intercept == pytest.approx(5.0)
    assert line.predict(10) == pytest.approx(25.0)


def test_exponential_fit_recovers_growth():
    xs = list(range(252))
    ys = [2000 * math.exp(0.0004 * x) for x in xs]
    fit = fit_exponential(xs, ys)
    assert fit.a == pytest.approx(2000, rel=1e-9)
    assert fit.k == pytest.approx(0.0004, rel=1e-9)


def test_exponential_rejects_non_positive():
    with pytest.raises(ValueError):
        fit_exponential([0, 1, 2], [1.0, 0.0, 2.0])


def test_percentile_matches_numpy():
    from quant.mathlib.stats import percentile

    values = list(np.random.default_rng(5).normal(size=37))
    for p in (0, 12.5, 50, 95, 100):
        assert percentile(values, p) == pytest.approx(np.percentile(values, p))
    with pytest.raises(ValueError):
        percentile([], 50)


def test_median_matches_numpy_and_resists_outlier():
    values = RNG.normal(1.0, 0.2, 31).tolist()
    assert median(values) == pytest.approx(np.median(values))
    assert median([0.6, 0.9, 1.0, 3.0]) == pytest.approx(0.95)  # tek aşırı değer ortancayı bozmaz


def test_pearson_matches_numpy_and_limits():
    from quant.mathlib.stats import pearson

    rng = np.random.default_rng(9)
    x = rng.normal(size=60)
    y = 0.4 * x + rng.normal(size=60)
    assert pearson(list(x), list(y)) == pytest.approx(np.corrcoef(x, y)[0, 1])
    assert pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1)
    assert pearson([1, 2, 3], [6, 4, 2]) == pytest.approx(-1)
    with pytest.raises(ValueError):
        pearson([1, 1, 1], [1, 2, 3])
