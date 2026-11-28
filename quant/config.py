"""Projenin sabit ayarları: enstrümanlar, pencereler, eşikler, klasörler."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Proje kök klasörü (bu dosya quant/config.py içinde)
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
FORECAST_DIR = DATA_DIR / "forecasts"
CACHE_DIR = DATA_DIR / "cache"


@dataclass(frozen=True)
class Instrument:
    code: str  # projedeki kısa ad
    ticker: str  # Yahoo Finance sembolü
    name: str  # Türkçe görünen ad
    unit: str  # fiyat birimi


INSTRUMENTS: dict[str, Instrument] = {
    "BRENT": Instrument("BRENT", "BZ=F", "Brent Petrol", "USD/varil"),
    "NAS100": Instrument("NAS100", "^NDX", "Nasdaq-100", "puan"),
    "XAUUSD": Instrument("XAUUSD", "GC=F", "Altın (ons)", "USD/ons"),
}

# Bir yıl yaklaşık 252 işlem günüdür.
TRAIN_DAYS = 252
# Model seçimi için eğitim verisinin son çeyreği (yaklaşık 63 gün) sınav olarak ayrılır.
VALIDATION_DAYS = 63
# Tahmin bandı: ±2 standart sapma (normal dağılımda yaklaşık %95)
BAND_SIGMA = 2.0
