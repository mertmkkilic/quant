"""Canlı panoyu data/ klasöründen üretir.

Kullanım:
    uv run python scripts/build_site.py            # site/ klasörüne yazar
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from quant.config import ROOT_DIR
from quant.pano.site import build_site


def main() -> int:
    p = argparse.ArgumentParser(description="Canlı pano")
    p.add_argument("--out", type=Path, default=ROOT_DIR / "site")
    a = p.parse_args()
    for path in build_site(a.out):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
