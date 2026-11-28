"""Projenin sabit ayarları: enstrümanlar, pencereler, eşikler, klasörler."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Proje kök klasörü (bu dosya quant/config.py içinde)
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
FORECAST_DIR = DATA_DIR / "forecasts"
HUMAN_DIR = FORECAST_DIR / "human"
CHART_DIR = DATA_DIR / "charts"
CACHE_DIR = DATA_DIR / "cache"


@dataclass(frozen=True)
class Instrument:
    code: str  # projedeki kısa ad
    ticker: str  # Yahoo Finance sembolü
    name: str  # Türkçe görünen ad
    unit: str  # fiyat birimi
    vol_ticker: str  # piyasanın beklediği oynaklık endeksi (CBOE)
    vol_note: str  # oynaklık endeksi hakkında not


INSTRUMENTS: dict[str, Instrument] = {
    "BRENT": Instrument(
        "BRENT", "BZ=F", "Brent Petrol", "USD/varil", "^OVX",
        "OVX, WTI petrol (USO) opsiyonlarından türetilir; Brent için vekil olarak kullanılır.",
    ),
    "NAS100": Instrument(
        "NAS100", "^NDX", "Nasdaq-100", "puan", "^VXN",
        "VXN, Nasdaq-100 opsiyonlarından türetilir.",
    ),
    "XAUUSD": Instrument(
        "XAUUSD", "GC=F", "Altın (ons)", "USD/ons", "^GVZ",
        "GVZ, altın ETF'i (GLD) opsiyonlarından türetilir.",
    ),
}

# Bir yıl yaklaşık 252 işlem günüdür.
TRADING_DAYS_PER_YEAR = 252
TRAIN_DAYS = 252

# --- Model v0 ---
# Model seçimi için eğitim verisinin son çeyreği (yaklaşık 63 gün) sınav olarak ayrılır.
VALIDATION_DAYS = 63
# Tahmin bandı: ±2 standart sapma (normal dağılımda yaklaşık %95)
BAND_SIGMA = 2.0

# --- Model v1 ---
# Sönümleme katsayısı φ adayları. φ = 0: trend yok (fiyat yerinde sayar),
# φ = 1: sönümsüz trend (v0 gibi). Arası: trend giderek yavaşlar.
DAMPING_GRID = (0.0, 0.90, 0.95, 0.98, 1.0)
# Model seçimi: geçmişte kaç farklı başlangıç noktasından sınav yapılacağı
VALIDATION_ORIGINS = 4
# Sınav başlangıç noktaları arasındaki mesafe (işlem günü)
VALIDATION_SPACING = 21
# Yakın günlere ağırlık veren standart sapma için ağırlık katsayısı λ
EWMA_LAMBDA = 0.94
# İç ve dış bant (standart sapma cinsinden)
INNER_BAND_SIGMA = 1.0  # yaklaşık %68
OUTER_BAND_SIGMA = 2.0  # yaklaşık %95
