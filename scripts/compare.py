"""Her enstrüman için v0, v1 ve insan tahminini aynı grafikte gösterir.

Kullanım:
    uv run python scripts/compare.py --label baslangic
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from quant.config import CHART_DIR, FORECAST_DIR, HUMAN_DIR, INSTRUMENTS
from quant.data.prices import fetch_closes
from quant.forecast.chart import plot_comparison


def _load(pattern: str, directory: Path) -> dict | None:
    matches = sorted(directory.glob(pattern))
    return json.loads(matches[-1].read_text(encoding="utf-8")) if matches else None


def main() -> int:
    p = argparse.ArgumentParser(description="Tahmin karşılaştırma grafiği")
    p.add_argument("--label", required=True)
    a = p.parse_args()

    CHART_DIR.mkdir(parents=True, exist_ok=True)
    for code, inst in INSTRUMENTS.items():
        v0 = _load(f"{code}_*_{a.label}.json", FORECAST_DIR)
        v1 = _load(f"{code}_*_{a.label}_v1.json", FORECAST_DIR)
        human = _load(f"{code}_*_{a.label}.json", HUMAN_DIR)
        closes = fetch_closes(inst.ticker, period="2y")
        out = plot_comparison(closes, inst.name, inst.unit, v0, v1, human,
                              CHART_DIR / f"{code}_{a.label}_karsilastirma.png")
        print(f"{inst.name}: {out.relative_to(out.parents[2])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
