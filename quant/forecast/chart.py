"""Tahmin grafikleri (PNG). Kurumsal, sade renkler."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # ekran açmadan dosyaya çiz
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

NAVY = "#1F3A5F"
INK = "#2B2B2B"
GRID = "#E3E6EA"
BAND_OUTER = "#DDE3EB"
BAND_INNER = "#B7C4D6"
MUTED = "#6B7280"
SLATE = "#8A94A3"
BURGUNDY = "#7A2E3A"

AYLAR = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")
REPORT_DPI = 300  # rapora girecek şekiller

MODEL_TR = {"linear": "Doğrusal", "exponential": "Üstel", "flat": "Yatay (trend yok)"}


def tr_month(x: float, _pos=None) -> str:
    """Tarih ekseni etiketi, Türkçe ay adıyla (ör. "Ara 2026")."""
    d = mdates.num2date(x)
    return f"{AYLAR[d.month - 1]} {d.year}"


def _style(ax, unit: str) -> None:
    ax.set_ylabel(unit, color=MUTED)
    ax.grid(True, color=GRID, linewidth=0.8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.xaxis.set_major_formatter(FuncFormatter(tr_month))


def _legend_below(ax) -> None:
    """Açıklama kutusunu grafiğin altına koy: fiyat çizgisinin üstüne binmesin."""
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.09),
              ncol=3, fontsize=8.5, labelcolor=INK)


def _model_title(fc: dict) -> str:
    title = MODEL_TR.get(fc["model"], fc["model"])
    phi = fc.get("phi")
    if phi is not None and 0 < phi < 1 and fc["model"] != "flat":
        title += f", sönümlü φ={phi:.2f}"
    return title


def _draw_bands(ax, fc: dict, points: pd.DataFrame) -> None:
    anchor = pd.Timestamp(fc["anchor_date"])
    xs = [anchor, *points["date"]]
    p0 = fc["anchor_price"]
    ax.fill_between(xs, [p0, *points["lower"]], [p0, *points["upper"]],
                    color=BAND_OUTER, linewidth=0, label="±2σ bant")
    if "lower1" in points:
        ax.fill_between(xs, [p0, *points["lower1"]], [p0, *points["upper1"]],
                        color=BAND_INNER, linewidth=0, alpha=0.8, label="±1σ bant")


def plot_forecast(closes: pd.Series, record: dict, path: Path) -> Path:
    fc = record["forecast"]
    points = pd.DataFrame(fc["points"])
    points["date"] = pd.to_datetime(points["date"])
    history = closes.dropna().iloc[-252:]

    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=150)
    _draw_bands(ax, fc, points)
    ax.plot(history.index, history.values, color=INK, linewidth=1.3, label="Gerçekleşen kapanış")
    anchor = pd.Timestamp(fc["anchor_date"])
    ax.plot([anchor, *points["date"]], [fc["anchor_price"], *points["forecast"]],
            color=NAVY, linewidth=1.8, label="Tahmin (donduruldu)")
    ax.axvline(anchor, color=MUTED, linewidth=0.8, linestyle="--")

    version = record.get("model_version", "v0")
    ax.set_title(
        f"{record['name']} · model {version} · {_model_title(fc)} · donduruldu {record['created_at_utc'][:10]}",
        loc="left", fontsize=12, color=INK, fontweight="bold",
    )
    _style(ax, record["unit"])
    _legend_below(ax)
    fig.text(0.99, 0.01, f"forecast_hash {record['forecast_hash'][:16]}…", ha="right", fontsize=7, color=MUTED)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_comparison(
    closes: pd.Series,
    name: str,
    unit: str,
    v0: dict | None,
    v1: dict | None,
    human: dict | None,
    path: Path,
    live: bool = False,
    dpi: int = 150,
) -> Path:
    """Aynı grafikte: gerçekleşen fiyat, v0, v1 (çift bant) ve insan tahmini.

    live=True: tahmin gününden sonra gerçekleşen kapanışlar kalın çizilir, son kapanış
    işaretlenir ve o kısım okunabilsin diye geçmişin yalnızca son 126 günü gösterilir.
    """
    history = closes.dropna().iloc[-126 if live else -252:]
    fig, ax = plt.subplots(figsize=(11, 5.6), dpi=dpi)

    if v1:
        fc1 = v1["forecast"]
        pts1 = pd.DataFrame(fc1["points"])
        pts1["date"] = pd.to_datetime(pts1["date"])
        _draw_bands(ax, fc1, pts1)

    ax.plot(history.index, history.values, color=INK, linewidth=1.3, label="Gerçekleşen kapanış")

    for rec, color, style, tag in ((v0, SLATE, "--", "v0"), (v1, NAVY, "-", "v1")):
        if not rec:
            continue
        fc = rec["forecast"]
        pts = pd.DataFrame(fc["points"])
        pts["date"] = pd.to_datetime(pts["date"])
        anchor = pd.Timestamp(fc["anchor_date"])
        ax.plot([anchor, *pts["date"]], [fc["anchor_price"], *pts["forecast"]],
                color=color, linewidth=1.8, linestyle=style,
                label=f"Model {tag} · {_model_title(fc)}")

    if human:
        h = human["forecast"]
        when = pd.Timestamp(h["horizon_end"]) + pd.Timedelta(days=4)
        ax.errorbar([when], [h["target"]],
                    yerr=[[h["target"] - h["lower"]], [h["upper"] - h["target"]]],
                    fmt="D", color=BURGUNDY, ecolor=BURGUNDY, elinewidth=2, capsize=5, markersize=6,
                    label=f"{h['author']} · hedef {h['target']:,.0f} (%{int(h['confidence'] * 100)} aralık)")

    ref = v1 or v0
    if live and ref:
        after = history[history.index >= pd.Timestamp(ref["forecast"]["anchor_date"])]
        ax.plot(after.index, after.values, color=INK, linewidth=2.6, label="Tahminden sonra gerçekleşen")
        ax.plot([after.index[-1]], [after.iloc[-1]], "o", color=INK, markersize=6,
                label=f"Son kapanış {after.iloc[-1]:,.2f} ({after.index[-1]:%d.%m.%Y})")
    if ref:
        ax.axvline(pd.Timestamp(ref["forecast"]["anchor_date"]), color=MUTED, linewidth=0.8, linestyle="--")
    suffix = " (canlı ara sonuç)" if live else ""
    ax.set_title(f"{name} · 31 Mart 2027 tahminleri: model ve insan{suffix}", loc="left",
                 fontsize=12, color=INK, fontweight="bold")
    _style(ax, unit)
    _legend_below(ax)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path
