"""İşlem günü takvimi.

Tahmin noktaları yalnızca ABD piyasalarının açık olduğu günlere konur.
Faz 1'de bu liste geçmiş testi için 2015'e kadar genişletilecek.
"""

from __future__ import annotations

import pandas as pd

# ABD borsa tatilleri (NYSE). Hafta sonları zaten otomatik atlanır.
US_MARKET_HOLIDAYS = [
    "2026-01-01",  # Yılbaşı
    "2026-01-19",  # Martin Luther King Günü
    "2026-02-16",  # Başkanlar Günü
    "2026-04-03",  # Kutsal Cuma
    "2026-05-25",  # Anma Günü
    "2026-06-19",  # Juneteenth
    "2026-07-03",  # Bağımsızlık Günü (4 Temmuz cumartesi → cuma)
    "2026-09-07",  # İşçi Bayramı
    "2026-11-26",  # Şükran Günü
    "2026-12-25",  # Noel
    "2027-01-01",  # Yılbaşı
    "2027-01-18",  # Martin Luther King Günü
    "2027-02-15",  # Başkanlar Günü
    "2027-03-26",  # Kutsal Cuma
    "2027-05-31",  # Anma Günü
    "2027-06-18",  # Juneteenth (19 Haziran cumartesi → cuma)
    "2027-07-05",  # Bağımsızlık Günü (4 Temmuz pazar → pazartesi)
    "2027-09-06",  # İşçi Bayramı
    "2027-11-25",  # Şükran Günü
    "2027-12-24",  # Noel (25 Aralık cumartesi → cuma)
]

TRADING_DAY = pd.offsets.CustomBusinessDay(holidays=US_MARKET_HOLIDAYS)


def future_trading_days(after: pd.Timestamp, until: pd.Timestamp) -> pd.DatetimeIndex:
    """`after` gününden sonraki ilk işlem gününden `until` dahil tüm işlem günleri."""
    start = pd.Timestamp(after) + TRADING_DAY
    return pd.date_range(start=start, end=pd.Timestamp(until), freq=TRADING_DAY)
