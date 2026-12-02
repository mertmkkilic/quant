"""Gizli anahtarları .env dosyasından okur. Anahtarlar asla ekrana yazılmaz ve asla git'e girmez."""

from __future__ import annotations

import os

from quant.config import ROOT_DIR

ENV_FILE = ROOT_DIR / ".env"


def load_env() -> None:
    """.env dosyasındaki ANAHTAR=değer satırlarını ortam değişkenlerine yükler (varsa üzerine yazmaz)."""
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_secret(name: str) -> str:
    load_env()
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"{name} bulunamadı. .env dosyasını kontrol et.")
    return value


def masked(value: str) -> str:
    """Anahtarı göstermeden tanınabilir kılar: ilk 7 ve son 2 karakter."""
    return f"{value[:7]}…{value[-2:]}" if len(value) > 12 else "…"
