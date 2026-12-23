"""Yürüyen geçmiş testi (2020–2026) ve bant kalibrasyonu.

Kullanım:
    uv run python scripts/backtest.py
Çıktılar: data/backtest/ (ceyrekler.csv, ozet.csv, grafikler)
"""

from __future__ import annotations

import math
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from quant.backtest.walkforward import run_instrument, summarize
from quant.config import DATA_DIR, INSTRUMENTS
from quant.data.adjusted import fetch_adjusted
from quant.data.prices import fetch_closes
from quant.forecast.chart import BAND_INNER, BURGUNDY, GRID, INK, MUTED, NAVY, SLATE

OUT = DATA_DIR / "backtest"


def _style(ax):
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def chart_coverage(summary: pd.DataFrame, path):
    names = [INSTRUMENTS[c].name for c in summary["instrument"]]
    x = range(len(names))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
    for ax, (col, col_cal, nominal, title) in zip(axes, [
        ("coverage_1s", "coverage_1s_cal", 68.3, "İç bant (±1σ): hedef %68"),
        ("coverage_2s", "coverage_2s_cal", 95.4, "Dış bant (±2σ): hedef %95"),
    ]):
        w = 0.36
        ax.bar([i - w / 2 for i in x], summary[col], w, color=SLATE, label="Piyasa beklentisi σ")
        ax.bar([i + w / 2 for i in x], summary[col_cal], w, color=NAVY, label="Kalibre σ")
        ax.axhline(nominal, color=BURGUNDY, linestyle="--", linewidth=1.2, label="Hedef oran")
        for i, (v1, v2) in enumerate(zip(summary[col], summary[col_cal])):
            ax.text(i - w / 2, v1 + 1, f"{v1:.0f}", ha="center", fontsize=8.5, color=INK)
            if v2 == v2:
                ax.text(i + w / 2, v2 + 1, f"{v2:.0f}", ha="center", fontsize=8.5, color=INK)
        ax.set_xticks(list(x), names)
        ax.set_ylim(0, 105)
        ax.set_ylabel("Fiyatın bant içinde kaldığı günler (%)", color=MUTED, fontsize=9)
        ax.set_title(title, loc="left", fontsize=11, color=INK, fontweight="bold")
        _style(ax)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3, frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart_vol(quarters: pd.DataFrame, path):
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), dpi=150, sharex=True)
    for ax, (code, g) in zip(axes, quarters.groupby("instrument")):
        g = g.sort_values("anchor")
        d = pd.to_datetime(g["anchor"])
        ax.plot(d, g["sigma_used"] * math.sqrt(252) * 100, color=SLATE, linewidth=1.6, marker="o", markersize=3,
                label="Piyasanın beklediği (çeyrek başı)")
        ax.plot(d, g["sigma_realized"] * math.sqrt(252) * 100, color=NAVY, linewidth=1.6, marker="o", markersize=3,
                label="Gerçekleşen (çeyrek boyunca)")
        ax.set_ylabel("Yıllık oynaklık (%)", color=MUTED, fontsize=9)
        ax.set_title(INSTRUMENTS[code].name, loc="left", fontsize=11, color=INK, fontweight="bold")
        _style(ax)
    axes[0].legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart_error(summary: pd.DataFrame, path):
    names = [INSTRUMENTS[c].name for c in summary["instrument"]]
    x = range(len(names))
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    w = 0.26
    for j, (col, color, label) in enumerate([("mae_v0_pct", SLATE, "v0 (naif trend)"),
                                             ("mae_v1_pct", NAVY, "v1 (sönümlü / seçimli)"),
                                             ("mae_flat_pct", BAND_INNER, "Trend yok")]):
        ax.bar([i + (j - 1) * w for i in x], summary[col], w, color=color, label=label)
        for i, v in enumerate(summary[col]):
            ax.text(i + (j - 1) * w, v + 0.2, f"{v:.1f}", ha="center", fontsize=8.5, color=INK)
    ax.set_xticks(list(x), names)
    ax.set_ylabel("Çeyrek sonu ortalama mutlak hata (%)", color=MUTED, fontsize=9)
    ax.set_title("Hangi model çeyrek sonunu daha iyi tahmin etti?", loc="left", fontsize=11, color=INK,
                 fontweight="bold")
    _style(ax)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    for code, inst in INSTRUMENTS.items():
        print(f"{inst.name}: veri çekiliyor…")
        closes, _, res = fetch_adjusted(inst.ticker, period="10y")
        try:
            vol = fetch_closes(inst.vol_ticker, period="10y")
        except Exception as exc:
            print(f"  ! {inst.vol_ticker} alınamadı ({exc}); ağırlıklı σ kullanılacak")
            vol = None
        closes = closes[closes.index >= "2017-06-01"]
        adj = res.log_returns if res is not None else None
        r = run_instrument(code, closes, vol, first_year=2020, adj_returns=adj)
        print(f"  {len(r)} çeyrek test edildi" + (f" · {len(res.rolls)} kontrat geçişi düzeltildi" if res else ""))
        results += r

    quarters = pd.DataFrame([r.__dict__ for r in results])
    summary = summarize(results)
    quarters.to_csv(OUT / "ceyrekler.csv", index=False, float_format="%.5f")
    summary.to_csv(OUT / "ozet.csv", index=False, float_format="%.3f")
    chart_coverage(summary, OUT / "kapsama.png")
    chart_vol(quarters, OUT / "oynaklik.png")
    chart_error(summary, OUT / "hata.png")

    print("\nÖZET (2020–2026, çeyreklik yürüyen test)")
    print(f"{'Enstrüman':<14}{'Çeyrek':>7}{'Kapsama ±1σ':>13}{'kalibre':>9}{'±2σ':>7}{'kalibre':>9}"
          f"{'k':>7}{'Bant genişliği':>16}{'kalibre':>9}")
    for _, s in summary.iterrows():
        print(f"{INSTRUMENTS[s['instrument']].name:<14}{s['quarters']:>7}{s['coverage_1s']:>12.0f}%"
              f"{s['coverage_1s_cal']:>8.0f}%{s['coverage_2s']:>6.0f}%{s['coverage_2s_cal']:>8.0f}%"
              f"{s['k_mean']:>7.2f}{s['width_1s_pct']:>15.1f}%{s['width_1s_cal_pct']:>8.1f}%")
    print(f"\n{'Enstrüman':<14}{'MAE v0':>9}{'MAE v1':>9}{'Trend yok':>11}")
    for _, s in summary.iterrows():
        print(f"{INSTRUMENTS[s['instrument']].name:<14}{s['mae_v0_pct']:>8.1f}%{s['mae_v1_pct']:>8.1f}%"
              f"{s['mae_flat_pct']:>10.1f}%")
    print("\nÇıktılar: data/backtest/ (ceyrekler.csv, ozet.csv, kapsama.png, oynaklik.png, hata.png)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
