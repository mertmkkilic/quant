"""İnsan tahminini dondurur (model tahminleriyle aynı hash sistemi).

Kullanım:
    uv run python scripts/freeze_human.py --instrument NAS100 --target 30000 \
        --lower 28600 --upper 31400 --end 2027-03-31 --author Mert \
        --label baslangic --rationale "Gerekçe"
"""

from __future__ import annotations

import argparse
import sys

from quant.config import INSTRUMENTS
from quant.forecast.freeze import make_human_record, save_record


def main() -> int:
    p = argparse.ArgumentParser(description="İnsan tahmini dondur")
    p.add_argument("--instrument", required=True, choices=list(INSTRUMENTS))
    p.add_argument("--target", required=True, type=float)
    p.add_argument("--lower", required=True, type=float)
    p.add_argument("--upper", required=True, type=float)
    p.add_argument("--end", required=True, help="ufuk sonu, YYYY-MM-DD")
    p.add_argument("--author", required=True)
    p.add_argument("--label", required=True)
    p.add_argument("--rationale", default="")
    p.add_argument("--confidence", type=float, default=0.90)
    a = p.parse_args()

    inst = INSTRUMENTS[a.instrument]
    record = make_human_record(
        inst, a.author, a.target, a.lower, a.upper, a.end, a.rationale, a.label, a.confidence
    )
    path = save_record(record)
    print(f"{inst.name}: hedef {a.target:,.2f} · aralık {a.lower:,.2f} – {a.upper:,.2f} · donduruldu")
    print(f"  {path.relative_to(path.parents[3])}")
    print(f"  forecast_hash {record['forecast_hash'][:16]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())
