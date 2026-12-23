"""Kayan korelasyon ve kriz tablosu testleri (sentetik veriyle)."""

import numpy as np
import pandas as pd
import pytest

from quant.backtest.correlation import crisis_table, rolling_correlation


def _returns():
    rng = np.random.default_rng(4)
    idx = pd.bdate_range("2020-01-02", "2026-12-21")
    x = rng.normal(size=len(idx))
    df = pd.DataFrame({"BRENT": x, "NAS100": rng.normal(size=len(idx)), "XAUUSD": rng.normal(size=len(idx))}, index=idx)
    covid = (idx >= "2020-02-20") & (idx <= "2020-06-30")
    df.loc[covid, "NAS100"] = x[covid] + 0.3 * df.loc[covid, "NAS100"]  # yalnızca COVID'de birlikte hareket
    return df


def test_rolling_matches_pandas_and_does_not_see_future():
    df = _returns()
    ours = rolling_correlation(df, "BRENT", "NAS100")
    expected = df["BRENT"].rolling(60).corr(df["NAS100"]).dropna()
    assert ours.index.equals(expected.index)
    assert ours.to_numpy() == pytest.approx(expected.to_numpy())
    assert rolling_correlation(df.iloc[:100], "BRENT", "NAS100").iloc[-1] == pytest.approx(ours.iloc[40])


def test_crisis_table_flags_only_the_planted_change():
    t = crisis_table(_returns()).set_index(["cift", "donem"])
    assert t.loc[("BRENT-NAS100", "COVID çöküşü"), "belirgin"]
    assert t.loc[("BRENT-NAS100", "COVID çöküşü"), "korelasyon"] > 0.9
    assert abs(t.loc[("BRENT-NAS100", "Kriz dışı"), "korelasyon"]) < 0.1
    assert not t.loc[("BRENT-XAUUSD", "COVID çöküşü"), "belirgin"]
