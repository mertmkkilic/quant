"""Vadeli kontrat geçiş düzeltmesi testleri (sentetik veriyle)."""

import math

import numpy as np
import pandas as pd
import pytest

from quant.data.rolls import adjust, brent_roll_days, chain_levels, in_gold_roll_window, log_returns


def _pair(n=260, beta=0.95, seed=3, gaps=None, start="2026-01-02"):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start=start, periods=n)
    r_twin = rng.normal(0, 0.02, n)
    r_main = beta * r_twin + rng.normal(0, 0.004, n)
    for d, g in (gaps or {}).items():
        r_main[idx.get_loc(pd.Timestamp(d))] += g
    twin = pd.Series(80 * np.exp(np.cumsum(r_twin)), index=idx)
    main = pd.Series(85 * np.exp(np.cumsum(r_main)), index=idx)
    return main, twin, idx


def test_brent_roll_days_are_first_trading_day_of_month():
    idx = pd.bdate_range("2026-10-26", "2026-12-04")
    days = brent_roll_days(idx)
    assert [d.strftime("%Y-%m-%d") for d in days] == ["2026-11-02", "2026-12-01"]


def test_adjust_removes_hidden_gap_and_recovers_beta():
    main, twin, idx = _pair(gaps={"2026-11-02": math.log(0.965)})  # -%3.5 sahte geçiş sıçraması
    res = adjust(main, twin, "BZ=F")
    assert res.beta == pytest.approx(0.95, abs=0.03)
    row = res.rolls.set_index("date").loc[pd.Timestamp("2026-11-02")]
    assert row["gap_pct"] == pytest.approx(-3.5, abs=1.0)  # o günün kendi gürültüsü (σ≈%0.4) payı
    # düzeltilmiş getiri ikizden gelen tahmine eşit
    expected = res.beta * log_returns(twin).loc[pd.Timestamp("2026-11-02")]
    assert res.log_returns.loc[pd.Timestamp("2026-11-02")] == pytest.approx(expected)


def test_non_roll_days_are_untouched():
    main, twin, _ = _pair()
    res = adjust(main, twin, "BZ=F")
    raw = log_returns(main)
    rolls = set(res.rolls["date"])
    for d in raw.index:
        if d not in rolls:
            assert res.log_returns.loc[d] == pytest.approx(raw.loc[d])


def test_gold_has_no_twin_by_design():
    from quant.data.rolls import TWINS

    assert "GC=F" not in TWINS and TWINS["BZ=F"] == "CL=F"


def test_gold_roll_detected_only_inside_window():
    main, twin, _ = _pair(gaps={"2026-11-25": 0.03, "2026-06-10": 0.03})  # ikincisi pencere dışında
    res = adjust(main, twin, "GC=F")
    found = {d.strftime("%Y-%m-%d") for d in res.rolls["date"]}
    assert "2026-11-25" in found and "2026-06-10" not in found
    assert in_gold_roll_window(pd.Timestamp("2026-12-01")) and not in_gold_roll_window(pd.Timestamp("2026-12-15"))


def test_chain_levels_keeps_anchor_price_and_removes_jump():
    main, twin, idx = _pair(gaps={"2026-11-02": math.log(0.965)})
    res = adjust(main, twin, "BZ=F")
    anchor = pd.Timestamp("2026-10-30")
    level = chain_levels(main, res.log_returns, anchor)
    assert level.loc[anchor] == pytest.approx(main.loc[anchor])
    jump_raw = main.loc[pd.Timestamp("2026-11-02")] / main.loc[anchor] - 1
    jump_adj = level.loc[pd.Timestamp("2026-11-02")] / level.loc[anchor] - 1
    assert jump_raw < jump_adj  # sahte düşüş kalktı
    assert level.iloc[-1] / level.loc[anchor] != pytest.approx(main.iloc[-1] / main.loc[anchor])
