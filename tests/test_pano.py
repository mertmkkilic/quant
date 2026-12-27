"""Vitrin testleri: sayı yazımı ve README ile data/ uyumu."""

import importlib.util

import pytest

from quant.config import ROOT_DIR
from quant.pano import data


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT_DIR / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("value, digits, sign, expected", [
    (28003.51, 2, False, "28.003,51"), (-0.876, 2, True, "−0,88"), (0.51, 2, True, "+0,51"), (-0.001, 2, True, "0,00"),
])
def test_tr_number(value, digits, sign, expected):
    assert data.tr_number(value, digits, sign) == expected


def test_tr_pct_puts_sign_before_percent():
    assert data.tr_pct(-30.537, sign=True) == "−%30,5"
    assert data.tr_pct(39.013, sign=True) == "+%39,0"
    assert data.tr_pct(68.3) == "%68,3"


def test_audited_cases_are_a_subset_of_labelled_cases():
    s = data.cause_scores()
    assert s["top2_audited"][1] < s["top2"][1]
    assert s["route1"][0] <= s["top2"][0]


def test_frozen_forecasts_verify_and_cover_three_forecasters():
    frozen = data.frozen_forecasts()
    assert len(frozen) == 9
    assert {f["who"] for f in frozen} == {"v0", "v1", "Mert"}


def test_readme_tables_match_data():
    text = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    assert _script("build_readme").render(text) == text, "README eski: scripts/build_readme.py çalıştır."
