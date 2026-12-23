"""Geçmiş testi motoru testleri (sentetik veriyle)."""

import math

import numpy as np
import pandas as pd
import pytest

from quant.backtest.walkforward import quarter_anchors, run_instrument, summarize


def _world(sigma_true=0.010, implied_annual=24.0, n=2200, seed=8):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(end="2026-12-22", periods=n)
    closes = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, sigma_true, n))), index=idx)
    vol = pd.Series(implied_annual, index=idx)
    return closes, vol


def test_quarter_anchors_use_last_trading_day_before_quarter():
    idx = pd.bdate_range("2019-12-02", "2020-07-15")
    anchors = quarter_anchors(idx, 2020, idx[-1])
    assert [a.strftime("%Y-%m-%d") for a, _ in anchors] == ["2019-12-31", "2020-03-31", "2020-06-30"]
    assert anchors[-1][1] == idx[-1]  # son çeyrek bugüne kadar kesilir


def test_overstated_implied_vol_gives_too_wide_bands_and_calibration_fixes_it():
    # Gerçek oynaklık yıllık ~%15.9; piyasa %24 bekliyor → k ≈ 0.66, bantlar fazla geniş
    closes, vol = _world()
    results = run_instrument("NAS100", closes, vol, first_year=2020)
    assert len(results) >= 25
    s = summarize(results).iloc[0]
    assert s["k_mean"] == pytest.approx(0.66, abs=0.08)
    assert s["coverage_1s"] > 80  # %68 olması gerekirken fazla
    assert abs(s["coverage_1s_cal"] - 68.3) < abs(s["coverage_1s"] - 68.3)  # kalibrasyon hedefe yaklaştırır
    assert s["width_1s_cal_pct"] < s["width_1s_pct"]  # ve bandı daraltır


def test_calibration_never_uses_future_quarters():
    closes, vol = _world()
    results = run_instrument("NAS100", closes, vol, first_year=2020)
    from quant.mathlib.stats import median

    assert all(r.k_used is None for r in results[:4])  # en az 4 önceki çeyrek yoksa kalibrasyon yok
    ks = [r.sigma_realized / r.sigma_used for r in results]
    assert results[4].k_used == pytest.approx(median(ks[:4]))
    assert results[10].k_used == pytest.approx(median(ks[:10]))


def test_one_extreme_quarter_does_not_explode_calibration():
    # 2020 başına COVID benzeri bir çeyrek göm: oynaklık 4 katına çıksın
    rng = np.random.default_rng(21)
    idx = pd.bdate_range(end="2026-12-22", periods=2200)
    sig = np.full(len(idx), 0.010)
    covid = (idx >= "2020-02-20") & (idx <= "2020-04-30")
    sig[covid] = 0.045
    closes = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, sig))), index=idx)
    vol = pd.Series(24.0, index=idx)
    s = summarize(run_instrument("NAS100", closes, vol, first_year=2020)).iloc[0]
    assert s["width_1s_cal_pct"] < s["width_1s_pct"] * 1.2  # eskiden ortalama yüzünden patlıyordu


def test_report_table_averages_and_same_sample():
    import importlib.util

    from quant.backtest.walkforward import quarters_frame
    from quant.config import ROOT_DIR

    spec = importlib.util.spec_from_file_location("backtest_script", ROOT_DIR / "scripts/backtest.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    closes, vol = _world()
    results = run_instrument("NAS100", closes, vol, first_year=2020)
    q, s = quarters_frame(results), summarize(results).iloc[0]
    assert "z_days" not in q
    t = mod.report_table(q)
    assert len(t) == len(q) + 2
    assert t["ham_1s"].iloc[-2] == pytest.approx(s["coverage_1s"])
    assert t["ham_1s"].iloc[-1] == pytest.approx(s["coverage_1s_same"])
    assert t["kalibre_2s"].iloc[-1] == pytest.approx(s["coverage_2s_cal"])
    assert s["quarters_cal"] == len(q) - 4
