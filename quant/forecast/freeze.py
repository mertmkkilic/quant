"""Tahmin dondurma: bir tahmin kaydedildikten sonra asla değiştirilmez.

Her kayıt iki parmak izi (SHA-256 hash) taşır:
- data_hash:     tahminin kurulduğu fiyat verisinin parmak izi
- forecast_hash: tahminin kendisinin parmak izi
Dosya git'e commit edildiğinde, commit zaman damgası + hash birlikte
"bu tahmin o gün çizildi ve sonradan değiştirilmedi" kanıtı olur.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from quant.config import FORECAST_DIR, TRAIN_DAYS, Instrument
from quant.forecast.build import Forecast


def _sha256(obj: object) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def make_record(instrument: Instrument, closes: pd.Series, forecast: Forecast, label: str) -> dict:
    window = closes.dropna().iloc[-TRAIN_DAYS:]
    training_data = {d.strftime("%Y-%m-%d"): round(float(p), 6) for d, p in window.items()}
    body = asdict(forecast)
    record = {
        "schema_version": 1,
        "label": label,
        "instrument": instrument.code,
        "ticker": instrument.ticker,
        "name": instrument.name,
        "unit": instrument.unit,
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "horizon_end": forecast.points[-1].date,
        "data_hash": _sha256(training_data),
        "forecast": body,
    }
    record["forecast_hash"] = _sha256(body)
    return record


def save_record(record: dict, directory: Path = FORECAST_DIR) -> Path:
    """Kaydı JSON olarak yazar. Aynı isimde dosya varsa hata verir (üzerine yazmaz)."""
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{record['instrument']}_{record['forecast']['anchor_date']}_{record['label']}.json"
    path = directory / name
    if path.exists():
        raise FileExistsError(f"{path.name} zaten var. Dondurulmuş tahminler değiştirilemez.")
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def verify_record(path: Path) -> bool:
    """Dosyadaki tahminin hash'i hâlâ tutuyor mu? (Sonradan değiştirilmiş mi?)"""
    record = json.loads(path.read_text(encoding="utf-8"))
    return _sha256(record["forecast"]) == record["forecast_hash"]
