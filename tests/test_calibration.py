"""Kalibrasyon duyarlılığı testleri (sentetik veriyle)."""

import numpy as np
import pandas as pd
import pytest

from quant.backtest.calibration import METHODS, compare_methods, k_candidates, sensitivity_table
from quant.backtest.walkforward import inside_share, run_instrument


@pytest.fixture(scope="module")
def results():
    rng = np.random.default_rng(8)
    idx = pd.bdate_range(end="2026-12-22", periods=2200)
    closes = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx)))), index=idx)
    return run_instrument("NAS100", closes, pd.Series(24.0, index=idx), first_year=2020)


def test_k_formulas():
    k = k_candidates([0.5, 0.6, 0.7, 3.0], list(np.linspace(-4, 4, 401)))
    assert k["ham"] == 1 and k["ortanca"] == pytest.approx(0.65) and k["yari_yol"] == pytest.approx(0.825)
    assert k["kirpilmis"] == pytest.approx(np.percentile(np.abs(np.linspace(-4, 4, 401)), 95) / 2)
    assert k_candidates([0.9] * 4, [0.1] * 50)["kirpilmis"] == pytest.approx(0.9)  # alt sınır ortancadan küçükse etkisiz


def test_k95_gives_95_percent_coverage_on_its_own_history():
    z = list(np.random.default_rng(2).normal(0, 1.4, 1000))
    k95 = np.percentile(np.abs(z), 95) / 2
    assert inside_share(z, 2.0, k95) == pytest.approx(0.95, abs=0.002)


def test_raw_and_median_rows_reproduce_walkforward(results):
    q = compare_methods(results)
    cal = [r for r in results if r.k_used is not None]
    med, raw = q[q["yontem"] == "ortanca"], q[q["yontem"] == "ham"]
    assert med["k"].tolist() == pytest.approx([r.k_used for r in cal])
    assert med["kapsama_1s"].tolist() == pytest.approx([r.inside_1s_cal * 100 for r in cal])
    assert med["genislik_1s"].tolist() == pytest.approx([r.width_1s_cal_pct for r in cal])
    assert raw["kapsama_2s"].tolist() == pytest.approx([r.inside_2s * 100 for r in cal])


def test_k_uses_only_the_past(results):
    base = compare_methods(results)
    cut = compare_methods(results[:12])
    merged = cut.merge(base, on=["yontem", "baslangic"], suffixes=("_kisa", "_tam"))
    assert len(merged) == len(cut)
    assert merged["k_kisa"].tolist() == pytest.approx(merged["k_tam"].tolist())  # gelecek eklenince k değişmez


def test_table_shape_and_order_of_widths(results):
    t = sensitivity_table(compare_methods(results))
    assert len(t) == 2 * len(METHODS)
    w = t[t["enstruman"] == "NAS100"].set_index("yontem")["genislik_1s_yuzde"]
    assert w["ortanca"] < w["yari_yol"] < w["ham"] and w["kirpilmis"] >= w["ortanca"]
