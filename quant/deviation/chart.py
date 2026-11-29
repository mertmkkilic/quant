"""Sapma grafiği: tahmin ve gerçek, kümülatif z, günlük şok z (üç panel)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from quant.config import SHOCK_Z
from quant.deviation.engine import Episode
from quant.forecast.chart import BAND_INNER, BAND_OUTER, BURGUNDY, GRID, INK, MUTED, NAVY

GREEN = "#2F5D50"
SHADE = "#EFE3E5"


def _clean(ax) -> None:
    ax.grid(True, color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8.5)


def plot_deviation(
    name: str,
    unit: str,
    history: pd.Series,
    record: dict,
    tracked: pd.DataFrame,
    shocks: pd.DataFrame,
    episodes: list[Episode],
    path: Path,
) -> Path:
    fc = record["forecast"]
    pts = pd.DataFrame(fc["points"])
    pts["date"] = pd.to_datetime(pts["date"])
    anchor = pd.Timestamp(fc["anchor_date"])
    xs = [anchor, *pts["date"]]
    p0 = fc["anchor_price"]

    fig, (ax1, ax2, ax3) = plt.subplots(
        3, 1, figsize=(11, 8.6), dpi=150, sharex=True, gridspec_kw={"height_ratios": [2.4, 1.1, 1.1]}
    )
    shock_eps = [e for e in episodes if e.layer == "şok"]
    for ax in (ax1, ax2, ax3):
        for e in shock_eps:
            ax.axvspan(pd.Timestamp(e.start) - pd.Timedelta(hours=14), pd.Timestamp(e.end) + pd.Timedelta(hours=14),
                       color=SHADE, linewidth=0, zorder=0)

    # 1) Tahmin ve gerçek
    ax1.fill_between(xs, [p0, *pts["lower"]], [p0, *pts["upper"]], color=BAND_OUTER, linewidth=0, label="±2σ bant")
    if "lower1" in pts:
        ax1.fill_between(xs, [p0, *pts["lower1"]], [p0, *pts["upper1"]], color=BAND_INNER, linewidth=0,
                         alpha=0.8, label="±1σ bant")
    ax1.plot(xs, [p0, *pts["forecast"]], color=NAVY, linewidth=1.6, label="Tahmin (donduruldu)")
    hist = history[(history.index >= anchor - pd.Timedelta(days=120)) & (history.index <= tracked.index.max())]
    ax1.plot(hist.index, hist.values, color=INK, linewidth=1.2, label="Gerçekleşen")
    ax1.axvline(anchor, color=MUTED, linewidth=0.8, linestyle="--")
    ax1.set_ylabel(unit, color=MUTED, fontsize=9)
    ax1.set_title(f"{name} · sapma analizi · tahmin {fc['anchor_date']} kapanışından",
                  loc="left", fontsize=12, color=INK, fontweight="bold")
    _clean(ax1)

    # 2) Kümülatif z
    ax2.axhspan(-1, 1, color=BAND_INNER, alpha=0.35, linewidth=0)
    ax2.axhspan(-2, 2, color=BAND_OUTER, alpha=0.5, linewidth=0)
    ax2.plot(tracked.index, tracked["z_cum"], color=NAVY, linewidth=1.5)
    for y in (-2, 2):
        ax2.axhline(y, color=BURGUNDY, linewidth=0.8, linestyle="--")
    ax2.set_ylabel("Kümülatif z", color=MUTED, fontsize=9)
    _clean(ax2)

    # 3) Günlük şok z
    colors = [BURGUNDY if abs(z) >= SHOCK_Z else (GREEN if z > 0 else MUTED) for z in shocks["z_1d"].fillna(0)]
    ax3.bar(shocks.index, shocks["z_1d"], color=colors, width=0.8)
    for y in (-SHOCK_Z, SHOCK_Z):
        ax3.axhline(y, color=BURGUNDY, linewidth=0.8, linestyle="--")
    ax3.axhline(0, color=MUTED, linewidth=0.6)
    ax3.set_ylabel("Günlük şok z", color=MUTED, fontsize=9)
    _clean(ax3)
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))

    fig.tight_layout()
    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.005), ncol=4, frameon=False, fontsize=8.5)
    fig.text(0.5, -0.06, f"Gölgeli alanlar: şok epizodları · Kümülatif panelde kesikli çizgiler ±2σ, "
             f"şok panelinde ±{SHOCK_Z}σ eşik", fontsize=8, color=MUTED, ha="center")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path
