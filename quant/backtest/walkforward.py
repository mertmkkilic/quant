"""Yürüyen (walk-forward) geçmiş testi ve bant kalibrasyonu.

YÖNTEM
    2020–2026 arasındaki her çeyreğin başında, model yalnızca o güne kadarki veriyi görerek
    kurulur ve çeyrek sonuna kadar tahmin çizer (geleceği bilmez). Sonra gerçekleşen fiyatlarla
    karşılaştırılır. Böylece yaklaşık 27 çeyrek × 3 enstrüman = 80 bağımsız sınav elde edilir.

ÖLÇÜLENLER
    1. Kapsama oranı: "%68 bant" dediğimiz aralığın içinde fiyat gerçekten günlerin yüzde
       kaçında kaldı? İyi bir bant için bu oran %68'e yakın olmalı; çok yüksekse bant gereğinden
       geniş, çok düşükse fazla dar (aşırı güvenli).
    2. Oynaklık primi: Opsiyon piyasasının beklediği oynaklık (σ_beklenen) ile sonradan
       gerçekleşen oynaklık (σ_gerçek) arasındaki oran:   k = σ_gerçek / σ_beklenen
       k < 1 ise piyasa riski abartıyor demektir.
    3. Kalibre bant: σ_kalibre = k · σ_beklenen. k, HER ÇEYREK İÇİN YALNIZCA ÖNCEKİ ÇEYREKLERDEN
       hesaplanır (geleceği görmeden). Ortalama yerine ORTANCA kullanılır: 2020'nin ilk çeyreğinde
       (COVID) gerçekleşen oynaklık beklenenin 3 katıydı; ortalama bu tek çeyrekle bozulurdu.
       Kalibrasyon için en az 4 önceki çeyrek gerekir. Dar ama dürüst bandın sınavı budur.
    4. Hata: çeyrek sonunda tahminin gerçekten yüzde kaç saptığı (v0, v1, "trend yok").
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from quant.config import TRADING_DAYS_PER_YEAR
from quant.forecast.build import build_forecast
from quant.forecast.build_v1 import build_forecast_v1, daily_sigma_from_index
from quant.mathlib.stats import median, std


def quarter_anchors(index: pd.DatetimeIndex, first_year: int, last_date: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(çapa günü, çeyrek sonu) çiftleri. Çapa: çeyrek başından önceki son işlem günü."""
    out = []
    for year in range(first_year, last_date.year + 1):
        for month in (1, 4, 7, 10):
            q_start = pd.Timestamp(year=year, month=month, day=1)
            q_end = q_start + pd.offsets.QuarterEnd(0)
            prior = index[index < q_start]
            if len(prior) == 0 or q_start > last_date:
                continue
            out.append((prior[-1], min(q_end, last_date)))
    return out


@dataclass
class QuarterResult:
    instrument: str
    anchor: str
    horizon_end: str
    days: int
    v1_model: str
    sigma_implied: float | None
    sigma_used: float
    sigma_realized: float
    inside_1s: float  # v1 iç bandın içinde kalınan günlerin oranı
    inside_2s: float
    inside_1s_cal: float | None  # kalibre bantla
    inside_2s_cal: float | None
    k_used: float | None
    err_v1_pct: float  # çeyrek sonu: (gerçek/tahmin − 1)
    err_v0_pct: float
    err_flat_pct: float
    width_1s_pct: float  # çeyrek sonunda iç bandın genişliği (% olarak)
    width_1s_cal_pct: float | None
    # v1'in günlük kümülatif z skorları (ham σ ile); kalibrasyon yöntemlerini karşılaştırmak için
    z_days: list[float] = field(default_factory=list, repr=False)


def _realized_sigma(prices: pd.Series) -> float:
    r = [math.log(b / a) for a, b in zip(prices.iloc[:-1], prices.iloc[1:])]
    return std(r) if len(r) >= 2 else float("nan")


def inside_share(z_days: list[float], n_sigma: float, k: float = 1.0) -> float:
    """Bandı k ile çarpınca (σ → k·σ) fiyatın ±n_sigma bandında kaldığı günlerin oranı."""
    return sum(abs(v) < n_sigma * k for v in z_days) / len(z_days)


def quarters_frame(results: list[QuarterResult]) -> pd.DataFrame:
    """Çeyrek başına bir satır (günlük z listesi hariç)."""
    return pd.DataFrame([r.__dict__ for r in results]).drop(columns="z_days", errors="ignore")


MIN_K_HISTORY = 4


def run_instrument(
    code: str,
    closes: pd.Series,
    vol_index: pd.Series | None,
    first_year: int = 2020,
    adj_returns: pd.Series | None = None,
) -> list[QuarterResult]:
    """closes: piyasada kote edilen (ham) fiyatlar. adj_returns: kontrat geçişlerinden arındırılmış
    günlük log getiriler; verilirse gerçekleşen oynaklık bunlardan hesaplanır."""
    closes = closes.dropna()
    results: list[QuarterResult] = []
    k_history: list[float] = []  # önceki çeyreklerin σ_gerçek / σ_beklenen oranları

    for anchor, q_end in quarter_anchors(closes.index, first_year, closes.index[-1]):
        train = closes[closes.index <= anchor]
        actual = closes[(closes.index > anchor) & (closes.index <= q_end)]
        if len(actual) < 10 or len(train) < 400:
            continue
        level = None
        if vol_index is not None:
            v = vol_index[vol_index.index <= anchor].dropna()
            level = float(v.iloc[-1]) if len(v) else None

        fc1 = build_forecast_v1(train, q_end, level)
        fc0 = build_forecast(train, q_end)
        pts = pd.DataFrame([p.__dict__ for p in fc1.points])
        pts["date"] = pd.to_datetime(pts["date"])
        pts = pts.set_index("date")
        common = pts.index.intersection(actual.index)
        if len(common) < 10:
            continue
        a = actual.loc[common]
        f1 = pts.loc[common, "forecast"]
        steps = pts.loc[common, "step"]

        if adj_returns is not None:
            r = adj_returns[(adj_returns.index > anchor) & (adj_returns.index <= q_end)].dropna()
            realized = std([float(v) for v in r]) if len(r) >= 2 else float("nan")
        else:
            realized = _realized_sigma(pd.concat([train.iloc[-1:], a]))
        implied = daily_sigma_from_index(level) if level else None
        k_used = median(k_history) if len(k_history) >= MIN_K_HISTORY else None
        sigma_cal = k_used * fc1.sigma_daily if k_used else None

        z_days = [math.log(p / f) / (fc1.sigma_daily * math.sqrt(h)) for p, f, h in zip(a, f1, steps)]

        last = common[-1]
        f0_last = {p.date: p.forecast for p in fc0.points}.get(f"{last:%Y-%m-%d}")
        h_last = float(steps.loc[last])
        results.append(QuarterResult(
            instrument=code,
            anchor=f"{anchor:%Y-%m-%d}",
            horizon_end=f"{last:%Y-%m-%d}",
            days=len(common),
            v1_model=fc1.model if fc1.model == "flat" else f"{fc1.model}@{fc1.phi:.2f}",
            sigma_implied=implied,
            sigma_used=fc1.sigma_daily,
            sigma_realized=realized,
            inside_1s=inside_share(z_days, 1.0),
            inside_2s=inside_share(z_days, 2.0),
            inside_1s_cal=inside_share(z_days, 1.0, k_used) if k_used else None,
            inside_2s_cal=inside_share(z_days, 2.0, k_used) if k_used else None,
            k_used=k_used,
            err_v1_pct=(a.loc[last] / f1.loc[last] - 1) * 100,
            err_v0_pct=(a.loc[last] / f0_last - 1) * 100 if f0_last else float("nan"),
            err_flat_pct=(a.loc[last] / fc1.anchor_price - 1) * 100,
            width_1s_pct=(math.exp(2 * fc1.sigma_daily * math.sqrt(h_last)) - 1) * 100,
            width_1s_cal_pct=(math.exp(2 * sigma_cal * math.sqrt(h_last)) - 1) * 100 if sigma_cal else None,
            z_days=z_days,
        ))
        # Bu çeyreğin oranı yalnızca SONRAKİ çeyreklerde kullanılır
        if fc1.vol_source == "implied" and realized == realized:
            k_history.append(realized / fc1.sigma_daily)
    return results


def summarize(results: list[QuarterResult]) -> pd.DataFrame:
    df = quarters_frame(results)
    if df.empty:
        return df
    rows = []
    for code, g in df.groupby("instrument"):
        cal = g.dropna(subset=["inside_1s_cal"])
        rows.append({
            "instrument": code,
            "quarters": len(g),
            "coverage_1s": g["inside_1s"].mean() * 100,
            "coverage_2s": g["inside_2s"].mean() * 100,
            "coverage_1s_cal": cal["inside_1s_cal"].mean() * 100 if len(cal) else float("nan"),
            "coverage_2s_cal": cal["inside_2s_cal"].mean() * 100 if len(cal) else float("nan"),
            # Adil karşılaştırma: ham bant, yalnızca kalibrasyonun da yapılabildiği çeyreklerde
            "quarters_cal": len(cal),
            "coverage_1s_same": cal["inside_1s"].mean() * 100 if len(cal) else float("nan"),
            "coverage_2s_same": cal["inside_2s"].mean() * 100 if len(cal) else float("nan"),
            "width_1s_same_pct": cal["width_1s_pct"].mean() if len(cal) else float("nan"),
            "k_mean": (g["sigma_realized"] / g["sigma_used"]).mean(),
            "width_1s_pct": g["width_1s_pct"].mean(),
            "width_1s_cal_pct": cal["width_1s_cal_pct"].mean() if len(cal) else float("nan"),
            "mae_v1_pct": g["err_v1_pct"].abs().mean(),
            "mae_v0_pct": g["err_v0_pct"].abs().mean(),
            "mae_flat_pct": g["err_flat_pct"].abs().mean(),
            "annual_sigma_implied_pct": g["sigma_used"].mean() * math.sqrt(TRADING_DAYS_PER_YEAR) * 100,
            "annual_sigma_realized_pct": g["sigma_realized"].mean() * math.sqrt(TRADING_DAYS_PER_YEAR) * 100,
        })
    return pd.DataFrame(rows)
