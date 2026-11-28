"""Dondurulan tahminin grafiği (PNG). Kurumsal, sade renkler."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # ekran açmadan dosyaya çiz
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

NAVY = "#1F3A5F"
INK = "#2B2B2B"
GRID = "#E3E6EA"
BAND = "#C9D3E0"
MUTED = "#6B7280"


def plot_forecast(closes: pd.Series, record: dict, path: Path) -> Path:
    fc = record["forecast"]
    points = pd.DataFrame(fc["points"])
    points["date"] = pd.to_datetime(points["date"])
    history = closes.dropna().iloc[-252:]

    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    ax.plot(history.index, history.values, color=INK, linewidth=1.3, label="Gerçekleşen kapanış")

    anchor = pd.Timestamp(fc["anchor_date"])
    line_x = [anchor, *points["date"]]
    line_y = [fc["anchor_price"], *points["forecast"]]
    ax.plot(line_x, line_y, color=NAVY, linewidth=1.8, label="Tahmin (donduruldu)")
    ax.fill_between(
        [anchor, *points["date"]],
        [fc["anchor_price"], *points["lower"]],
        [fc["anchor_price"], *points["upper"]],
        color=BAND,
        alpha=0.6,
        linewidth=0,
        label="±2σ bant",
    )
    ax.axvline(anchor, color=MUTED, linewidth=0.8, linestyle="--")

    model_tr = "Doğrusal" if fc["model"] == "linear" else "Üstel"
    ax.set_title(
        f"{record['name']} · {model_tr} model · donduruldu {record['created_at_utc'][:10]}",
        loc="left",
        fontsize=12,
        color=INK,
        fontweight="bold",
    )
    ax.set_ylabel(record["unit"], color=MUTED)
    ax.grid(True, color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.text(
        0.99,
        0.01,
        f"forecast_hash {record['forecast_hash'][:16]}…",
        ha="right",
        fontsize=7,
        color=MUTED,
    )
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path
