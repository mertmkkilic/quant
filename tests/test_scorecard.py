"""Tahmin karnesi testleri (sentetik veriyle)."""

import math

import numpy as np
import pandas as pd
import pytest

from quant.config import INSTRUMENTS
from quant.deviation.scorecard import COLUMNS, build_scorecard
from quant.forecast.build import build_forecast
from quant.forecast.build_v1 import build_forecast_v1
from quant.forecast.chart import plot_comparison
from quant.forecast.freeze import make_record


@pytest.fixture
def world():
    rng = np.random.default_rng(3)
    train = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 420))), index=pd.bdate_range(end="2026-11-27", periods=420))
    inst = INSTRUMENTS["NAS100"]
    v0 = make_record(inst, train, build_forecast(train, "2027-03-31"), "test", "v0")
    v1 = make_record(inst, train, build_forecast_v1(train, "2027-03-31", 20.0), "test", "v1")
    p0 = float(train.iloc[-1])
    human = {"instrument": "NAS100", "created_at_utc": "2026-11-28T10:00:00Z",
             "forecast": {"author": "Mert", "target": p0 * 1.2, "lower": p0 * 1.1, "upper": p0 * 1.3,
                          "confidence": 0.9, "horizon_end": "2027-03-31"}}
    return train, v0, v1, human, p0


def _actual_at_z(v1, z, n=10):
    fc = v1["forecast"]
    pts = fc["points"][:n]
    return pd.Series([p["forecast"] * math.exp(z * fc["sigma_daily"] * math.sqrt(p["step"])) for p in pts],
                     index=pd.to_datetime([p["date"] for p in pts]))


@pytest.mark.parametrize("z,inner,outer", [(0.0, True, True), (1.5, False, True), (-2.5, False, False)])
def test_model_row_reports_z_and_bands(world, z, inner, outer):
    _, v0, v1, human, _ = world
    t = build_scorecard([v0, v1], [human], {"NAS100": _actual_at_z(v1, z)})
    row = t[t["tahminci"] == "v1"].iloc[0]
    assert row["z_kumulatif"] == pytest.approx(z, abs=1e-9)
    assert (row["ic_bantta"], row["dis_bantta"]) == (inner, outer)
    assert row["islem_gunu"] == 10
    assert row["sapma_yuzde"] == pytest.approx((row["son_kapanis"] / row["tahmin_yolu"] - 1) * 100)


def test_human_row_progress_and_range(world):
    _, v0, v1, human, p0 = world
    days = pd.bdate_range("2026-11-30", periods=3)
    half = build_scorecard([v0, v1], [human], {"NAS100": pd.Series([p0, p0, p0 * 1.1 - 1e-6], index=days)})
    row = half[half["tahminci"] == "Mert"].iloc[0]
    assert row["hedefe_ilerleme_yuzde"] == pytest.approx(50, abs=1e-3)
    assert not row["aralikta"]
    assert pd.isna(row["z_kumulatif"])  # insan tahmininin günlük yolu yok
    full = build_scorecard([v0, v1], [human], {"NAS100": pd.Series([p0 * 1.2], index=days[:1])})
    assert full.iloc[-1]["aralikta"] and full.iloc[-1]["hedefe_ilerleme_yuzde"] == pytest.approx(100)
    assert list(half.columns) == COLUMNS and len(half) == 3


def test_no_new_close_gives_empty_table(world):
    _, v0, v1, human, _ = world
    empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    assert build_scorecard([v0, v1], [human], {"NAS100": empty}).empty


def test_live_chart_is_written(world, tmp_path):
    train, v0, v1, human, _ = world
    closes = pd.concat([train, _actual_at_z(v1, 0.5)])
    out = plot_comparison(closes, "Nasdaq-100", "puan", v0, v1, human, tmp_path / "x.png", live=True, dpi=60)
    assert out.stat().st_size > 5000
