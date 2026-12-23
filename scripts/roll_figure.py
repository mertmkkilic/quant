"""Kontrat geçişi örneği: Brent ham ve düzeltilmiş seri, 20 Ekim – 10 Aralık 2026.

Kullanım:
    uv run python scripts/roll_figure.py [--onbellek]
Çıktılar: data/report_figures/sekil_kontrat_gecisi.png, data/report_tables/tablo_kontrat_gecisi.csv
"""

from __future__ import annotations

import argparse
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

from quant.config import FIGURE_DIR, INSTRUMENTS, TABLE_DIR
from quant.data.adjusted import fetch_adjusted
from quant.forecast.chart import AYLAR, BURGUNDY, GRID, INK, MUTED, NAVY, REPORT_DPI, SLATE

START, END = pd.Timestamp("2026-10-20"), pd.Timestamp("2026-12-10")


def roll_rows(rolls: pd.DataFrame, start: pd.Timestamp = START, end: pd.Timestamp = END) -> pd.DataFrame:
    """Penceredeki geçiş günleri: ham değişim, ikizden (WTI) tahmin edilen değişim, sahte sıçrama (%)."""
    r = rolls[(rolls["date"] >= start) & (rolls["date"] <= end)]
    return r.rename(columns={"date": "tarih", "raw_pct": "ham_yuzde", "proxy_pct": "ikizden_yuzde",
                             "gap_pct": "sicrama_yuzde"}).reset_index(drop=True)


def _day(d: pd.Timestamp) -> str:
    return f"{d.day} {AYLAR[d.month - 1]}"


def _pct(v: float) -> str:
    return f"{'+' if v >= 0 else '−'}%{abs(v):.2f}"


def draw(raw: pd.Series, adj: pd.Series, rows: pd.DataFrame, path) -> None:
    fig, (ax, tab) = plt.subplots(2, 1, figsize=(11, 6.4), dpi=REPORT_DPI, gridspec_kw={"height_ratios": [4, 1]})
    ax.plot(adj.index, adj.values, color=NAVY, linewidth=2, label="Düzeltilmiş (geçiş günleri WTI'dan)")
    ax.plot(raw.index, raw.values, color=SLATE, linewidth=1.6, linestyle="--", label="Ham (piyasada kote edilen)")
    for _, r in rows.iterrows():
        ax.axvline(r["tarih"], color=BURGUNDY, linewidth=1, linestyle=":")
        ax.annotate(f"{_day(r['tarih'])}: kontrat geçişi", (r["tarih"], 1), xycoords=("data", "axes fraction"),
                    xytext=(5, -12), textcoords="offset points", fontsize=9, color=BURGUNDY)
    ax.set_title("Brent: vadeli kontrat geçişi sahte fiyat sıçraması üretir", loc="left", fontsize=12, color=INK,
                 fontweight="bold")
    ax.set_ylabel(f"USD/varil ({_day(raw.index[0])} fiyatına eşitlenmiş)", color=MUTED, fontsize=9)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: _day(matplotlib.dates.num2date(x))))
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.tick_params(colors=MUTED, labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    tab.axis("off")
    cells = [[_day(r["tarih"]), _pct(r["ham_yuzde"]), _pct(r["ikizden_yuzde"]), _pct(r["sicrama_yuzde"])]
             for _, r in rows.iterrows()]
    t = tab.table(cellText=cells, colLabels=["Geçiş günü", "Ham değişim", "İkizden (WTI) tahmin", "Sahte sıçrama"],
                  loc="center", cellLoc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(9.5)
    t.scale(1, 1.5)
    for (i, _), c in t.get_celld().items():
        c.set_edgecolor(GRID)
        c.get_text().set_color(INK)
        if i == 0:
            c.get_text().set_fontweight("bold")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    p = argparse.ArgumentParser(description="Kontrat geçişi örnek şekli")
    p.add_argument("--onbellek", action="store_true", help="Yahoo'ya sormadan yerel önbelleği kullan")
    offline = p.parse_args().onbellek
    raw, adj, res = fetch_adjusted(INSTRUMENTS["BRENT"].ticker, period="2y", anchor=START, offline=offline)
    if res is None:
        print("İkiz seri (WTI) yok; şekil üretilemedi.")
        return 1
    rows = roll_rows(res.rolls)
    rows.to_csv(TABLE_DIR / "tablo_kontrat_gecisi.csv", index=False, float_format="%.3f", date_format="%Y-%m-%d")
    draw(raw.loc[START:END], adj.loc[START:END], rows, FIGURE_DIR / "sekil_kontrat_gecisi.png")
    print(rows.to_string(index=False, float_format="%.2f"))
    print(f"{END:%Y-%m-%d}: ham {raw.loc[:END].iloc[-1]:.2f}, düzeltilmiş {adj.loc[:END].iloc[-1]:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
