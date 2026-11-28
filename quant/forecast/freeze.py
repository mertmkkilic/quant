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
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from quant.config import FORECAST_DIR, HUMAN_DIR, TRAIN_DAYS, Instrument


def _sha256(obj: object) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_record(
    instrument: Instrument,
    closes: pd.Series,
    forecast: object,
    label: str,
    version: str = "v0",
) -> dict:
    window = closes.dropna().iloc[-TRAIN_DAYS:]
    training_data = {d.strftime("%Y-%m-%d"): round(float(p), 6) for d, p in window.items()}
    body = asdict(forecast) if is_dataclass(forecast) else dict(forecast)
    record = {
        "schema_version": 1 if version == "v0" else 2,
        "kind": "model",
        "model_version": version,
        "label": label,
        "instrument": instrument.code,
        "ticker": instrument.ticker,
        "name": instrument.name,
        "unit": instrument.unit,
        "created_at_utc": _now_utc(),
        "horizon_end": body["points"][-1]["date"],
        "data_hash": _sha256(training_data),
        "forecast": body,
    }
    record["forecast_hash"] = _sha256(body)
    return record


def make_human_record(
    instrument: Instrument,
    author: str,
    target: float,
    lower: float,
    upper: float,
    horizon_end: str,
    rationale: str,
    label: str,
    confidence: float = 0.90,
) -> dict:
    if not lower < target < upper:
        raise ValueError("Hedef, alt ve üst sınırın arasında olmalı.")
    body = {
        "author": author,
        "target": float(target),
        "lower": float(lower),
        "upper": float(upper),
        "confidence": confidence,
        "horizon_end": horizon_end,
        "rationale": rationale,
    }
    record = {
        "schema_version": 2,
        "kind": "human",
        "label": label,
        "instrument": instrument.code,
        "ticker": instrument.ticker,
        "name": instrument.name,
        "unit": instrument.unit,
        "created_at_utc": _now_utc(),
        "horizon_end": horizon_end,
        "forecast": body,
    }
    record["forecast_hash"] = _sha256(body)
    return record


def record_filename(record: dict) -> str:
    if record.get("kind") == "human":
        return f"{record['instrument']}_{record['created_at_utc'][:10]}_{record['label']}.json"
    base = f"{record['instrument']}_{record['forecast']['anchor_date']}_{record['label']}"
    version = record.get("model_version", "v0")
    return f"{base}.json" if version == "v0" else f"{base}_{version}.json"


def save_record(record: dict, directory: Path | None = None) -> Path:
    """Kaydı JSON olarak yazar. Aynı isimde dosya varsa hata verir (üzerine yazmaz)."""
    if directory is None:
        directory = HUMAN_DIR if record.get("kind") == "human" else FORECAST_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / record_filename(record)
    if path.exists():
        raise FileExistsError(f"{path.name} zaten var. Dondurulmuş tahminler değiştirilemez.")
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def verify_record(path: Path) -> bool:
    """Dosyadaki tahminin hash'i hâlâ tutuyor mu? (Sonradan değiştirilmiş mi?)"""
    record = json.loads(path.read_text(encoding="utf-8"))
    return _sha256(record["forecast"]) == record["forecast_hash"]
