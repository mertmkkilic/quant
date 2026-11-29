"""Sapma günlüğünün terminal özeti."""

from __future__ import annotations

from quant.config import INSTRUMENTS
from quant.deviation.engine import Episode

ARROW = {"yukarı": "▲", "aşağı": "▼"}


def print_episodes(episodes: list[Episode]) -> None:
    shock = [e for e in episodes if e.layer == "şok"]
    cumulative = [e for e in episodes if e.layer == "kümülatif"]

    print(f"\nŞOK EPİZODLARI ({len(shock)})")
    print(f"{'Başlangıç':<12}{'Enstrüman':<14}{'Gün':>4}{'Zirve z':>9}{'Pencere':>9}{'Hareket':>10}   Parmak izi → aday neden")
    print("-" * 100)
    for e in shock:
        name = INSTRUMENTS[e.instrument].name
        fp = e.fingerprint
        print(f"{e.start:<12}{name:<14}{e.days:>4}{e.peak_z:>+8.1f}{ARROW[e.direction]}{e.peak_window:>9}"
              f"{e.peak_move_pct:>+9.1f}%   "
              f"{fp.get('pattern', ''):<22} → {fp.get('verdict', '')}")

    print(f"\nKÜMÜLATİF SAPMALAR: ±2σ bant dışı ({len(cumulative)})")
    print(f"{'Başlangıç':<12}{'Bitiş':<12}{'Tahmin kaydı':<34}{'Gün':>4}{'Zirve z':>9}  Durum")
    print("-" * 100)
    for e in cumulative:
        tag = " · KALICI" if e.persistent else ""
        print(f"{e.start:<12}{e.end:<12}{e.source:<34}{e.days:>4}{e.peak_z:>+9.1f}  {e.status}{tag}")
    print()
