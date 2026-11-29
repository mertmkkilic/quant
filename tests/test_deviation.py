"""Sapma motoru ve parmak izi testleri (sentetik veriyle, internetsiz)."""

import math

import numpy as np
import pandas as pd
import pytest

from quant.config import INSTRUMENTS
from quant.deviation.engine import (
    cumulative_episodes,
    shock_episodes,
    shock_table,
    track_human_record,
    track_model_record,
    zone_of,
)
from quant.deviation.journal import build_journal, record_stem
from quant.fingerprint.rules import classify, sign_of
from quant.forecast.build_v1 import build_forecast_v1
from quant.forecast.freeze import make_human_record, make_record

SIGMA_INDEX = 20.0  # yıllık %20 → günlük ≈ %1.26


def _closes(seed=1, n=420, drift=0.0, vol=0.01, end="2026-08-31", start_price=100.0):
    rng = np.random.default_rng(seed)
    values = start_price * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    return pd.Series(values, index=pd.bdate_range(end=end, periods=n), dtype=float)


def _record(code="NAS100", seed=1):
    train = _closes(seed)
    fc = build_forecast_v1(train, "2026-12-31", SIGMA_INDEX)
    return make_record(INSTRUMENTS[code], train, fc, "test", "v1"), train


def _actual_following(record, daily_moves):
    """Tahmin çizgisini izleyen, belirli günlerde belirli % sıçrama yapan gerçek fiyat."""
    pts = pd.DataFrame(record["forecast"]["points"])
    dates = pd.to_datetime(pts["date"])[: len(daily_moves)]
    price = record["forecast"]["anchor_price"]
    prev_fc = price
    values = []
    for fc_val, move in zip(pts["forecast"], daily_moves):
        price = price * (fc_val / prev_fc) * (1 + move)
        prev_fc = fc_val
        values.append(price)
    return pd.Series(values, index=dates.values)


def test_zone_thresholds():
    assert zone_of(0.5) == "normal" and zone_of(-1.5) == "dikkat" and zone_of(2.0) == "anlamlı"


def test_on_path_prices_give_zero_deviation():
    rec, _ = _record()
    actual = _actual_following(rec, [0.0] * 30)
    tracked = track_model_record(rec, actual)
    shocks = shock_table(rec, actual)
    assert tracked["z_cum"].abs().max() < 1e-9
    assert shocks[["z_1d", "z_5d"]].abs().max().max() < 1e-9
    assert not shocks["shock"].any()


def test_single_day_crash_is_a_shock_and_matches_formula():
    rec, _ = _record()
    moves = [0.0] * 30
    moves[10] = -0.05  # 11. gün %5 düşüş
    actual = _actual_following(rec, moves)
    shocks = shock_table(rec, actual)
    sigma = rec["forecast"]["sigma_daily"]
    day = shocks.index[10]
    assert shocks.loc[day, "z_1d"] == pytest.approx(math.log(0.95) / sigma, rel=1e-9)
    assert shocks.loc[day, "shock"]
    episodes = shock_episodes("NAS100", shocks)
    assert len(episodes) == 1
    ep = episodes[0]
    assert ep.direction == "aşağı" and ep.start == f"{day:%Y-%m-%d}"
    expected_move = (actual.iloc[10] / actual.iloc[9] - 1) * 100  # %5 düşüş + modelin 1 günlük eğimi
    assert ep.move_pct == pytest.approx(expected_move, abs=0.01)
    assert ep.peak_window == "1d" and ep.peak_move_pct == pytest.approx(expected_move, abs=0.01)
    assert ep.status == "kapandı"


def test_nearby_shock_days_merge_into_one_episode():
    rec, _ = _record()
    moves = [0.0] * 40
    moves[10] = -0.05
    moves[12] = -0.05  # arada 1 sakin gün → aynı epizod
    moves[30] = 0.05  # çok sonra → ayrı epizod
    episodes = shock_episodes("NAS100", shock_table(rec, _actual_following(rec, moves)))
    assert len(episodes) == 2
    assert episodes[0].direction == "aşağı" and episodes[1].direction == "yukarı"


def test_cumulative_breach_persistence_and_return():
    rec, _ = _record()
    moves = [0.0] * 40
    moves[5] = 0.12  # büyük sıçrama → dış bandın dışına
    moves[15] = 1 / 1.12 - 1  # geri dönüş
    tracked = track_model_record(rec, _actual_following(rec, moves))
    eps = cumulative_episodes("NAS100", "rec", tracked)
    assert len(eps) == 1
    ep = eps[0]
    assert ep.direction == "yukarı" and ep.persistent and ep.status == "banda döndü"


def test_human_progress_and_range():
    rec = make_human_record(INSTRUMENTS["XAUUSD"], "Mert", 4000, 3900, 4150, "2027-03-31", "", "t")
    rec["created_at_utc"] = "2026-11-28T20:00:00Z"
    actual = pd.Series([3640.0, 3820.0, 3950.0], index=pd.to_datetime(["2026-11-30", "2026-12-01", "2026-12-02"]))
    df = track_human_record(rec, actual, anchor_price=3640.0)
    assert df["progress_pct"].tolist() == pytest.approx([0.0, 50.0, 86.11], abs=0.01)
    assert df["in_range"].tolist() == [False, False, True]


@pytest.mark.parametrize(
    "z, expected",
    [
        ({"BRENT": 2.5, "NAS100": -1.8, "XAUUSD": 1.6}, "Jeopolitik risk"),
        ({"BRENT": -2.4, "NAS100": -1.5, "XAUUSD": 1.2}, "Resesyon / büyüme korkusu"),
        ({"BRENT": 0.3, "NAS100": -2.6, "XAUUSD": -1.4}, "Fed şahin / faiz yükselişi"),
        ({"BRENT": 0.2, "NAS100": 2.1, "XAUUSD": 1.3}, "Fed güvercin / faiz indirimi"),
        ({"BRENT": 3.1, "NAS100": 0.4, "XAUUSD": -0.2}, "Petrole özel (OPEC+, stok, arz)"),
        ({"BRENT": 0.1, "NAS100": -3.0, "XAUUSD": 0.5}, "Teknolojiye özel (bilanço, yapay zeka, regülasyon)"),
        ({"BRENT": 0.1, "NAS100": 0.2, "XAUUSD": -2.8}, "Altına özel (merkez bankası alımı, fiziki talep)"),
        ({"BRENT": 0.1, "NAS100": 1.5, "XAUUSD": -2.8}, "Sınıflandırılamadı"),
    ],
)
def test_fingerprint_rules(z, expected):
    assert classify(z)["verdict"] == expected


def test_fingerprint_ambiguous_when_everything_falls():
    result = classify({"BRENT": -2.0, "NAS100": -2.0, "XAUUSD": -2.0})
    names = {m["key"] for m in result["matches"]}
    assert names == {"fed_sahin", "risk_kacisi"}
    assert result["verdict"].startswith("Belirsiz")


def test_sign_handles_missing():
    assert sign_of(None) == "?" and sign_of(float("nan")) == "?"


def test_build_journal_attaches_fingerprint_to_shock():
    recs, actual = {}, {}
    moves = {code: [0.0] * 25 for code in ("BRENT", "NAS100", "XAUUSD")}
    moves["BRENT"][8] = 0.06
    moves["XAUUSD"][8] = 0.03
    moves["NAS100"][8] = -0.03
    for seed, code in enumerate(("BRENT", "NAS100", "XAUUSD"), start=1):
        rec, _ = _record(code, seed)
        recs[code] = rec
        actual[code] = _actual_following(rec, moves[code])
    episodes, shocks, tracked = build_journal(recs, list(recs.values()), actual)
    brent = [e for e in episodes if e.instrument == "BRENT" and e.layer == "şok"]
    assert brent and brent[0].fingerprint["verdict"] == "Jeopolitik risk"
    assert set(tracked) == {record_stem(r) for r in recs.values()}


def test_peak_move_reports_the_window_that_triggered():
    rec, _ = _record()
    moves = [0.0] * 30
    for i in range(10, 15):
        moves[i] = -0.018  # 5 gün üst üste %1.8 düşüş: tek tek şok değil, 5 günlük toplamda şok
    actual = _actual_following(rec, moves)
    ep = shock_episodes("NAS100", shock_table(rec, actual))[0]
    assert ep.peak_window == "5d"
    peak = pd.Timestamp(ep.peak_date)
    i = actual.index.get_loc(peak)
    assert ep.peak_move_pct == pytest.approx((actual.iloc[i] / actual.iloc[i - 5] - 1) * 100, abs=0.01)


def test_crash_followed_by_rebound_are_separate_episodes():
    rec, _ = _record()
    moves = [0.0] * 30
    moves[10] = -0.06  # cuma çöküş
    moves[11] = 0.07  # pazartesi toparlanma
    episodes = shock_episodes("NAS100", shock_table(rec, _actual_following(rec, moves)))
    assert [e.direction for e in episodes] == ["aşağı", "yukarı"]
    assert episodes[0].end < episodes[1].start
