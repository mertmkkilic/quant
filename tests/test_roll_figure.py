"""Kontrat geçişi şekli testleri."""

import importlib.util

import pandas as pd

from quant.config import ROOT_DIR

spec = importlib.util.spec_from_file_location("roll_figure", ROOT_DIR / "scripts/roll_figure.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_rows_in_window_and_figure_written(tmp_path):
    rolls = pd.DataFrame({"date": pd.to_datetime(["2026-10-01", "2026-11-02", "2026-12-01"]),
                          "raw_pct": [1.0, -10.9, -0.9], "proxy_pct": [1.0, -6.6, 4.3], "gap_pct": [0.0, -4.7, -5.0]})
    rows = mod.roll_rows(rolls)
    assert [mod._day(d) for d in rows["tarih"]] == ["2 Kas", "1 Ara"]
    assert mod._pct(-4.677) == "−%4.68" and mod._pct(4.3) == "+%4.30"
    idx = pd.bdate_range(mod.START, mod.END)
    s = pd.Series(100.0, index=idx)
    mod.draw(s, s * 1.01, rows, tmp_path / "x.png")
    assert (tmp_path / "x.png").stat().st_size > 5000
