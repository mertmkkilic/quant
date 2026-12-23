"""Yürüyen geçmiş testi (2020–2026) ve bant kalibrasyonu.

Kullanım:
    uv run python scripts/backtest.py              # veriyi yeniler
    uv run python scripts/backtest.py --onbellek   # Yahoo'ya sormadan, önbellekle (saniyeler sürer)
Çıktılar: data/backtest/ (ceyrekler.csv, ozet.csv, grafikler)
          data/report_figures/ (sekil_01_kapsama, sekil_02_oynaklik, sekil_03_hata; 300 dpi)
          data/report_tables/tablo_backtest_ozet.csv (çeyrek bazında ham ve kalibre kapsama)
          data/report_tables/tablo_kalibrasyon_duyarlilik.csv (dört k yönteminin karşılaştırması)
"""

from __future__ import annotations

import argparse
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from quant.backtest.calibration import compare_methods, sensitivity_table
from quant.backtest.walkforward import quarters_frame, run_instrument, summarize
from quant.config import DATA_DIR, FIGURE_DIR, INSTRUMENTS, TABLE_DIR
from quant.data.adjusted import fetch_adjusted
from quant.data.prices import fetch_closes
from quant.forecast.chart import BAND_INNER, BURGUNDY, GRID, INK, MUTED, NAVY, REPORT_DPI, SLATE

OUT = DATA_DIR / "backtest"
LABEL_BOX = {"facecolor": "white", "edgecolor": "none", "pad": 0.3}  # hedef çizgisi sayının üstünden geçmesin


def _style(ax):
    ax.set_axisbelow(True)  # ızgara çubukların arkasında kalsın
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def chart_coverage(summary: pd.DataFrame, path, dpi=150):
    """Ham ve kalibre bant AYNI çeyreklerde karşılaştırılır (kalibrasyon için geçmişi olmayan ilk 4 çeyrek hariç)."""
    names = [INSTRUMENTS[c].name for c in summary["instrument"]]
    x = range(len(names))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=dpi)
    for ax, (col, col_cal, nominal, title) in zip(axes, [
        ("coverage_1s_same", "coverage_1s_cal", 68.3, "İç bant (±1σ): hedef %68"),
        ("coverage_2s_same", "coverage_2s_cal", 95.4, "Dış bant (±2σ): hedef %95"),
    ]):
        w = 0.36
        ax.bar([i - w / 2 for i in x], summary[col], w, color=SLATE, label="Piyasa beklentisi σ")
        ax.bar([i + w / 2 for i in x], summary[col_cal], w, color=NAVY, label="Kalibre σ")
        ax.axhline(nominal, color=BURGUNDY, linestyle="--", linewidth=1.2, label="Hedef oran")
        for i, (v1, v2) in enumerate(zip(summary[col], summary[col_cal])):
            ax.text(i - w / 2, v1 + 1.8, f"{v1:.0f}", ha="center", fontsize=8.5, color=INK, bbox=LABEL_BOX, zorder=5)
            if v2 == v2:
                ax.text(i + w / 2, v2 + 1.8, f"{v2:.0f}", ha="center", fontsize=8.5, color=INK, bbox=LABEL_BOX, zorder=5)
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


def chart_vol(quarters: pd.DataFrame, path, dpi=150):
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), dpi=dpi, sharex=True)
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


def chart_error(summary: pd.DataFrame, path, dpi=150):
    names = [INSTRUMENTS[c].name for c in summary["instrument"]]
    x = range(len(names))
    fig, ax = plt.subplots(figsize=(8, 4), dpi=dpi)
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


def report_table(quarters: pd.DataFrame) -> pd.DataFrame:
    """Çeyrek bazında kapsama (%), her enstrümanın sonunda iki ortalama satırı."""
    cols = {"inside_1s": "ham_1s", "inside_1s_cal": "kalibre_1s", "inside_2s": "ham_2s", "inside_2s_cal": "kalibre_2s"}
    t = quarters[["instrument", "anchor", "horizon_end", "days", "k_used", *cols]].rename(columns=cols)
    t[list(cols.values())] *= 100
    end = pd.to_datetime(t["horizon_end"])
    t.insert(1, "ceyrek", [f"{d.year}-Ç{d.quarter}" for d in end])
    parts = []
    for _, g in t.groupby("instrument", sort=False):
        cal = g[g["kalibre_1s"].notna()]
        rows = [{"instrument": g["instrument"].iloc[0], "ceyrek": f"ORTALAMA ({name}, {len(s)} çeyrek)",
                 "days": s["days"].sum(), **{c: s[c].mean() for c in cols.values() if s is cal or c.startswith("ham")}}
                for name, s in (("tümü", g), ("kalibre edilebilen", cal))]
        parts += [g, pd.DataFrame(rows)]
    out = pd.concat(parts, ignore_index=True)
    return out.rename(columns={"instrument": "enstruman", "anchor": "baslangic", "horizon_end": "bitis",
                               "days": "gun", "k_used": "k"})


def main() -> int:
    p = argparse.ArgumentParser(description="Yürüyen geçmiş testi")
    p.add_argument("--onbellek", action="store_true", help="Yahoo'ya sormadan yerel önbelleği kullan")
    offline = p.parse_args().onbellek
    for d in (OUT, FIGURE_DIR, TABLE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    jobs = []
    for code, inst in INSTRUMENTS.items():
        print(f"{inst.name}: veri çekiliyor…")
        closes, _, res = fetch_adjusted(inst.ticker, period="10y", offline=offline)
        try:
            vol = fetch_closes(inst.vol_ticker, period="10y", offline=offline)
        except Exception as exc:
            print(f"  ! {inst.vol_ticker} alınamadı ({exc}); ağırlıklı σ kullanılacak")
            vol = None
        closes = closes[closes.index >= "2017-06-01"]
        adj = res.log_returns if res is not None else None
        print(f"  veri {closes.index[0]:%Y-%m-%d} – {closes.index[-1]:%Y-%m-%d}"
              + (f" · {len(res.rolls)} kontrat geçişi düzeltildi" if res else ""))
        jobs.append((code, closes, vol, 2020, adj))
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:  # enstrümanlar birbirinden bağımsız
        results = [r for f in [pool.submit(run_instrument, *j) for j in jobs] for r in f.result()]

    quarters = quarters_frame(results)
    summary = summarize(results)
    quarters.to_csv(OUT / "ceyrekler.csv", index=False, float_format="%.5f")
    summary.to_csv(OUT / "ozet.csv", index=False, float_format="%.3f")
    report_table(quarters).to_csv(TABLE_DIR / "tablo_backtest_ozet.csv", index=False, float_format="%.2f")
    sens = sensitivity_table(compare_methods(results))
    sens.to_csv(TABLE_DIR / "tablo_kalibrasyon_duyarlilik.csv", index=False, float_format="%.3f")
    for i, (draw, data, name) in enumerate([(chart_coverage, summary, "kapsama"), (chart_vol, quarters, "oynaklik"),
                                            (chart_error, summary, "hata")], start=1):
        draw(data, OUT / f"{name}.png")
        draw(data, FIGURE_DIR / f"sekil_{i:02d}_{name}.png", dpi=REPORT_DPI)

    print("\nÖZET (2020–2026, çeyreklik yürüyen test)")
    print(f"{'Enstrüman':<14}{'Çeyrek':>7}{'Kapsama ±1σ':>13}{'kalibre':>9}{'±2σ':>7}{'kalibre':>9}"
          f"{'k':>7}{'Bant genişliği':>16}{'kalibre':>9}")
    for _, s in summary.iterrows():
        print(f"{INSTRUMENTS[s['instrument']].name:<14}{s['quarters']:>7}{s['coverage_1s']:>12.0f}%"
              f"{s['coverage_1s_cal']:>8.0f}%{s['coverage_2s']:>6.0f}%{s['coverage_2s_cal']:>8.0f}%"
              f"{s['k_mean']:>7.2f}{s['width_1s_pct']:>15.1f}%{s['width_1s_cal_pct']:>8.1f}%")
    print("\nAynı çeyreklerde (yalnızca kalibre edilebilenler):")
    for _, s in summary.iterrows():
        print(f"{INSTRUMENTS[s['instrument']].name:<14}{s['quarters_cal']:>3} çeyrek · ±1σ ham %{s['coverage_1s_same']:.1f} → "
              f"%{s['coverage_1s_cal']:.1f} · ±2σ ham %{s['coverage_2s_same']:.1f} → %{s['coverage_2s_cal']:.1f} · "
              f"genişlik %{s['width_1s_same_pct']:.1f} → %{s['width_1s_cal_pct']:.1f}")
    print(f"\n{'Enstrüman':<14}{'MAE v0':>9}{'MAE v1':>9}{'Trend yok':>11}")
    for _, s in summary.iterrows():
        print(f"{INSTRUMENTS[s['instrument']].name:<14}{s['mae_v0_pct']:>8.1f}%{s['mae_v1_pct']:>8.1f}%"
              f"{s['mae_flat_pct']:>10.1f}%")
    print("\nKALİBRASYON DUYARLILIĞI (ölçüm; seçim yapılmaz)")
    print(sens.round(2).to_string(index=False))
    print("\nÇıktılar: data/backtest/ (ceyrekler.csv, ozet.csv, kapsama.png, oynaklik.png, hata.png)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
