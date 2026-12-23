"""Canlı / geriye dönük şok karşılaştırma tablosu testi."""

import importlib.util

import pandas as pd
import pytest

from quant.config import ROOT_DIR

spec = importlib.util.spec_from_file_location("shock_compare", ROOT_DIR / "scripts/shock_compare.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _frame(days, z):
    return pd.DataFrame({"ret_1d_pct": 1.0, "z_1d": z, "z_5d": float("nan"), "shock": z >= 2.5}, index=days)


def test_only_common_days_and_sides_not_swapped():
    t = mod.merge_shocks(_frame(["b", "c"], 1.5), _frame(["a", "b", "c"], 3.0), 0.02, 0.01)
    assert list(t.index) == ["b", "c"]
    assert t["z1_canli"].iloc[0] == 1.5 and t["z1_replay"].iloc[0] == 3.0
    assert t["sigma_canli_yuzde"].iloc[0] == pytest.approx(2.0)
    assert not t["sok_canli"].any() and t["sok_replay"].all()
