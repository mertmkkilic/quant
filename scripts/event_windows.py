"""Olay pencereleri: olaydan önce, olay günü ve sonrasında günlük şok z'leri.

Kullanım:
    uv run python scripts/event_windows.py [--onbellek]
Çıktılar: data/report_tables/tablo_olay_pencereleri.csv (kategori özeti), tablo_olay_pencereleri_detay.csv (olay olay),
          data/report_figures/sekil_olay_pencereleri.png
"""

from __future__ import annotations

import argparse
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from quant.causal.event_windows import daily_z, ordinary_abs_z, summarize, window_table
from quant.config import DATA_DIR, FIGURE_DIR, INSTRUMENTS, TABLE_DIR
from quant.data.adjusted import fetch_adjusted
from quant.data.prices import fetch_closes
from quant.data.rolls import log_returns
from quant.forecast.chart import BAND_INNER, BAND_OUTER, BURGUNDY, GRID, INK, MUTED, NAVY, REPORT_DPI, SLATE

EVENTS = DATA_DIR / "events"
CATEGORY_TR = {"bilanco": "Bilanço", "merkez_bankasi": "Merkez bankası", "jeopolitik": "Jeopolitik",
               "siyaset": "Siyaset", "makro_veri": "Makro veri", "TÜMÜ": "Tümü"}


def load_events() -> list[dict]:
    events = [m for st in json.loads((EVENTS / "stories_2026.json").read_text(encoding="utf-8"))["stories"]
              for m in st.get("milestones", [])]
    for f in sorted(EVENTS.glob("events_*.json")) + sorted((EVENTS / "daily").glob("*.json")):
        events += json.loads(f.read_text(encoding="utf-8")).get("events", [])
    return events


def draw(summary: pd.DataFrame, path) -> None:
    x = range(len(summary))
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6), dpi=REPORT_DPI)
    panels = [("yonlu_oncesi", "sans_araligi_oncesi", "Olaydan önceki 10 gün", SLATE),
              ("olay_gunu_mutlak_z", None, "Olay günü (|z|)", NAVY),
              ("yonlu_sonrasi", "sans_araligi_sonrasi", "Olaydan sonraki 5 gün", BAND_INNER)]
    for ax, (col, chance, title, color) in zip(axes, panels):
        if chance:
            for i, c in zip(x, summary[chance]):
                ax.fill_between([i - 0.42, i + 0.42], -c, c, color=BAND_OUTER, linewidth=0,
                                label="Şansla beklenen aralık (±2 standart hata)" if i == 0 else None)
        else:
            ax.hlines(summary["siradan_gun_mutlak_z"], [i - 0.42 for i in x], [i + 0.42 for i in x], color=BURGUNDY,
                      linewidth=2, zorder=4, label="2026'nın bütün günlerinin ortalama |z|'si")
        ax.bar(x, summary[col], 0.5, color=color)
        for i, v in zip(x, summary[col]):
            if v == v:
                ax.annotate(f"{v:+.1f}" if chance else f"{v:.1f}", (i, v), xytext=(0, 4 if v >= 0 else -12),
                            textcoords="offset points", ha="center", fontsize=8.5, color=INK, zorder=5,
                            bbox=None if chance else {"facecolor": "white", "edgecolor": "none", "pad": 0.5})
        ax.axhline(0, color=MUTED, linewidth=0.8)
        ax.set_title(title, loc="left", fontsize=11, color=INK, fontweight="bold")
        ax.set_xticks(list(x), [f"{CATEGORY_TR[k]}\n({n} gün)" for k, n in zip(summary["kategori"], summary["farkli_gun"])],
                      rotation=45, ha="right", fontsize=8.5)
        ax.margins(y=0.15)
        ax.grid(True, axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, labelsize=8.5)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
    axes[0].set_ylabel("z toplamı (+ : olay günüyle aynı yön)", color=MUTED, fontsize=9)
    handles = [ax.get_legend_handles_labels() for ax in axes[:2]]
    fig.legend(sum((h for h, _ in handles), []), sum((lb for _, lb in handles), []), loc="upper center",
               bbox_to_anchor=(0.5, 0.02), ncol=2, frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    p = argparse.ArgumentParser(description="Olay pencereleri")
    p.add_argument("--onbellek", action="store_true", help="Yahoo'ya sormadan yerel önbelleği kullan")
    offline = p.parse_args().onbellek
    z = {}
    for code, inst in INSTRUMENTS.items():
        raw, _, res = fetch_adjusted(inst.ticker, period="2y", offline=offline)
        returns = res.log_returns if res is not None else log_returns(raw)
        z[code] = daily_z(returns.dropna(), fetch_closes(inst.vol_ticker, period="2y", offline=offline))
    detail = window_table(load_events(), z)
    summary = summarize(detail, ordinary_abs_z(z, "2026-01-01"))
    detail.to_csv(TABLE_DIR / "tablo_olay_pencereleri_detay.csv", index=False, float_format="%.3f")
    summary.to_csv(TABLE_DIR / "tablo_olay_pencereleri.csv", index=False, float_format="%.3f")
    draw(summary, FIGURE_DIR / "sekil_olay_pencereleri.png")
    print(summary.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
