"""Pano adresinin siyah-beyaz QR kodu (rapor için, 300 dpi).

Kullanım:
    uv run python scripts/build_qr.py
Çıktı: data/report_figures/qr_pano.png
"""

from __future__ import annotations

import sys

import segno

from quant.config import FIGURE_DIR
from quant.pano.data import SITE_URL

DPI = 300
SCALE = 16  # bir karenin piksel genişliği
BORDER = 4  # QR standardının istediği boş kenar (kare sayısı)


def make_qr() -> segno.QRCode:
    """Hata düzeltme düzeyi M: kodun yaklaşık %15'i hasar görse de okunur."""
    return segno.make(SITE_URL, error="m", micro=False)


def main() -> int:
    out = FIGURE_DIR / "qr_pano.png"
    qr = make_qr()
    qr.save(out, scale=SCALE, border=BORDER, dpi=DPI)
    width = qr.symbol_size(SCALE, BORDER)[0]
    print(f"{out}: {width} piksel, 300 dpi'de {width / DPI * 2.54:.1f} cm · {SITE_URL}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
