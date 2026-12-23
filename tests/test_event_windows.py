"""Olay penceresi testleri (sentetik veriyle)."""

import math

import pandas as pd
import pytest

from quant.causal.event_windows import daily_z, event_day, ordinary_abs_z, summarize, window_table
from quant.forecast.build_v1 import daily_sigma_from_index

IDX = pd.bdate_range("2026-01-05", periods=40)


def _ev(day, cat="bilanco", conf="high", eid="E1", time=None):
    return {"event_id": eid, "date": f"{day:%Y-%m-%d}", "category": cat, "confidence": conf, "time_et": time}


def test_daily_z_uses_previous_days_volatility():
    r = pd.Series(0.01, index=IDX[1:4])
    vol = pd.Series([20.0, 20.0, 80.0, 80.0], index=IDX[:4])
    z = daily_z(r, vol)
    assert z.iloc[1] == pytest.approx(0.01 / daily_sigma_from_index(20.0))  # o gün 80'e sıçrayan endeks kullanılmaz
    assert z.iloc[2] == pytest.approx(0.01 / daily_sigma_from_index(80.0))


def test_event_day_moves_to_next_session_after_close_or_weekend():
    assert event_day(_ev(IDX[3]), IDX) == 3
    assert event_day(_ev(IDX[3], time="16:05"), IDX) == 4
    assert event_day(_ev(IDX[3], time="08:30"), IDX) == 3
    assert event_day(_ev(pd.Timestamp("2026-01-10")), IDX) == 5  # cumartesi → pazartesi
    assert event_day(_ev(pd.Timestamp("2027-01-10")), IDX) is None


def test_windows_direction_duplicates_and_confidence_filter():
    s = pd.Series(0.0, index=IDX)
    s.iloc[10:20] = -0.2  # olaydan önce aşağı sürüklenme
    s.iloc[20] = -3.0
    s.iloc[21:26] = 0.1  # sonra kısmi geri alma
    z = {"NAS100": s, "BRENT": s, "XAUUSD": s}
    evs = [_ev(IDX[20]), _ev(IDX[20], eid="E2"), _ev(IDX[20], conf="low", eid="E3"), _ev(IDX[20], cat="piyasa", eid="E4")]
    t = window_table(evs, z)
    assert len(t) == 1 and t["olaylar"].iloc[0] == "E1; E2"
    assert t["z_oncesi"].iloc[0] == pytest.approx(-2.0) and t["yonlu_oncesi"].iloc[0] == pytest.approx(2.0)
    assert t["yonlu_sonrasi"].iloc[0] == pytest.approx(-0.5)


def test_incomplete_after_window_is_missing_not_partial_and_chance_range():
    s = pd.Series(0.5, index=IDX)
    z = {"NAS100": s, "BRENT": s, "XAUUSD": s}
    t = window_table([_ev(IDX[20]), _ev(IDX[37], eid="E2")], z)
    assert math.isnan(t["z_sonrasi"].iloc[1])
    row = summarize(t, ordinary_abs_z(z, "2026-01-01")).set_index("kategori").loc["bilanco"]
    assert row["siradan_gun_mutlak_z"] == pytest.approx(0.5)
    assert row["farkli_gun"] == 2 and row["sans_araligi_oncesi"] == pytest.approx(2 * math.sqrt(10 / 2))
    assert row["yonlu_sonrasi"] == pytest.approx(2.5)  # yalnızca tam penceresi olan olay
