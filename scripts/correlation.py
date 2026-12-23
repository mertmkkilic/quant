"""60 günlük kayan korelasyon: Brent, Nasdaq-100 ve altın (2020–2026).

Kullanım:
    uv run python scripts/correlation.py [--onbellek]
Çıktılar: data/report_figures/sekil_korelasyon.png, data/report_tables/tablo_korelasyon.csv (dönem karşılaştırması)
          ve tablo_korelasyon_gunluk.csv (şekildeki çizgiler)
"""

from __future__ import annotations

import argparse
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from quant.backtest.correlation import CRISES, PAIRS, WINDOW, crisis_table, rolling_correlation
from quant.config import FIGURE_DIR, INSTRUMENTS, TABLE_DIR
from quant.data.adjusted import fetch_adjusted
from quant.data.rolls import log_returns
from quant.forecast.chart import BAND_OUTER, BURGUNDY, GRID, INK, MUTED, NAVY, REPORT_DPI


def load_returns(offline: bool) -> pd.DataFrame:
    """Üç enstrümanın da işlem gördüğü günlerin düzeltilmiş log getirileri."""
    cols = {}
    for code, inst in INSTRUMENTS.items():
        raw, _, res = fetch_adjusted(inst.ticker, period="10y", offline=offline)
        cols[code] = res.log_returns if res is not None else log_returns(raw)
    return pd.DataFrame(cols).dropna()


def draw(rolling: dict, table: pd.DataFrame, path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(11, 8.4), dpi=REPORT_DPI, sharex=True, sharey=True)
    for ax, (a, b) in zip(axes, PAIRS):
        s = rolling[(a, b)]
        for _, start, end in CRISES:
            ax.axvspan(pd.Timestamp(start), pd.Timestamp(end), color=BAND_OUTER, linewidth=0)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        calm = table[(table["cift"] == f"{a}-{b}") & (table["donem"] == "Kriz dışı")]["korelasyon"].iloc[0]
        ax.axhline(calm, color=BURGUNDY, linestyle="--", linewidth=1.2, label="Kriz dışı günlerin korelasyonu")
        ax.plot(s.index, s.values, color=NAVY, linewidth=1.5, label=f"{WINDOW} günlük korelasyon")
        ax.set_title(f"{INSTRUMENTS[a].name} – {INSTRUMENTS[b].name}", loc="left", fontsize=11, color=INK, fontweight="bold")
        ax.set_ylim(-0.85, 0.85)
        ax.set_ylabel("Korelasyon (r)", color=MUTED, fontsize=9)
        ax.grid(True, axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, labelsize=9)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
    for name, start, end in CRISES:
        mid = pd.Timestamp(start) + (pd.Timestamp(end) - pd.Timestamp(start)) / 2
        axes[0].text(mid, 0.83, name, ha="center", va="top", fontsize=8, color=INK)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    p = argparse.ArgumentParser(description="Kayan korelasyon")
    p.add_argument("--onbellek", action="store_true", help="Yahoo'ya sormadan yerel önbelleği kullan")
    returns = load_returns(p.parse_args().onbellek)
    rolling = {pair: rolling_correlation(returns, *pair).loc["2020-01-01":] for pair in PAIRS}
    table = crisis_table(returns.loc["2020-01-01":])
    table.to_csv(TABLE_DIR / "tablo_korelasyon.csv", index=False, float_format="%.3f")
    pd.DataFrame({f"{a}-{b}": s for (a, b), s in rolling.items()}).to_csv(
        TABLE_DIR / "tablo_korelasyon_gunluk.csv", index_label="tarih", float_format="%.3f", date_format="%Y-%m-%d")
    draw(rolling, table, FIGURE_DIR / "sekil_korelasyon.png")
    print(f"Ortak gün: {len(returns.loc['2020-01-01':])} · son gün {returns.index[-1]:%Y-%m-%d}")
    print(table.drop(columns=["baslangic", "bitis"]).round(2).to_string(index=False, na_rep="-"))
    for (a, b), s in rolling.items():
        print(f"{a}-{b}: en düşük {s.min():+.2f} ({s.idxmin():%Y-%m-%d}), en yüksek {s.max():+.2f} ({s.idxmax():%Y-%m-%d}), son {s.iloc[-1]:+.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
