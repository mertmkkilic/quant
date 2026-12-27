"""Panonun sade dil katmanı: metinleri data/pano/ceviri.json dosyasından okur, HTML parçasına çevirir.

Metinler burada yazılmaz ve değiştirilmez; dosyada ne varsa sayfaya o çıkar.
"""

from __future__ import annotations

from functools import cache
from html import escape

from quant.config import DATA_DIR
from quant.pano.data import load_json

TEXT_FILE = DATA_DIR / "pano" / "ceviri.json"


@cache
def texts() -> dict:
    return load_json(TEXT_FILE)


# --- Sayıya kelime (z etiketleri) ---

def z_level(z: float) -> dict:
    """|z| değerinin düştüğü eşik satırı: alt ≤ |z| < üst."""
    for level in texts()["z_etiketleri"]["esikler"]:
        if abs(z) >= level["alt"] and (level["ust"] is None or abs(z) < level["ust"]):
            return level
    raise ValueError(f"z = {z} için etiket yok.")


def z_badge(z: float) -> str:
    level = z_level(z)
    return f'<span class="rozet {escape(level["renk"])}">{escape(level["etiket"])}</span>'


def z_sentences(models: dict) -> str:
    """Karttaki eşik cümlesi. v0 ve v1 aynı eşikteyse cümle bir kez yazılır."""
    levels = {v: z_level(m["z"]) for v, m in models.items()}
    if len({level["etiket"] for level in levels.values()}) == 1:
        return f'<p>{escape(next(iter(levels.values()))["cumle"])}</p>'
    return "".join(f'<p>{v}: {escape(level["cumle"])}</p>' for v, level in levels.items())
