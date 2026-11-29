"""Sapma motoru: iki katmanlı ölçüm.

1. KÜMÜLATİF SAPMA (her dondurulmuş tahmin için ayrı)
   Bugünkü fiyat, tahmin çizgisinden kaç standart sapma uzakta?

       z_kümülatif = ln(gerçek / tahmin) / (σ · √h)

   h: tahminin başlangıcından bu yana geçen işlem günü. Bant √h ile genişlediği
   için aynı yüzde sapma, ilk günlerde büyük, aylar sonra küçük bir z verir.
   |z| < 1: normal · 1–2: dikkat (iç bant dışı) · ≥ 2: anlamlı sapma (dış bant dışı)

2. ANLIK ŞOK (enstrüman başına bir kez)
   Son 1 ve 5 günde fiyat, modelin o günler için beklediği değişimden kaç σ saptı?

       z_k = (gerçek k günlük log getiri − beklenen k günlük log getiri) / (σ · √k)

   Bu katman bandın genişliğinden bağımsızdır: tahminin 3. ayında bile tek
   günlük sert bir hareket (Fed kararı, OPEC açıklaması) anında yakalanır.

Ardışık sapma günleri EPİZOD olarak gruplanır: sapma günlüğünün her satırı
bir epizoddur, tek tek günler değil.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import pandas as pd

from quant.config import EPISODE_GAP_DAYS, PERSISTENT_DAYS, SHOCK_WINDOWS, SHOCK_Z


def _points_frame(record: dict) -> pd.DataFrame:
    pts = pd.DataFrame(record["forecast"]["points"])
    pts["date"] = pd.to_datetime(pts["date"])
    return pts.set_index("date")


def zone_of(z: float) -> str:
    a = abs(z)
    if a < 1:
        return "normal"
    if a < 2:
        return "dikkat"
    return "anlamlı"


def track_model_record(record: dict, actual: pd.Series) -> pd.DataFrame:
    """Kümülatif katman: tahminin her günü için gerçek fiyat ve z skoru."""
    fc = record["forecast"]
    sigma = fc["sigma_daily"]
    pts = _points_frame(record)
    actual = actual.dropna()
    common = pts.index.intersection(actual.index)
    df = pts.loc[common].copy()
    df["actual"] = actual.loc[common].astype(float)
    df["dev_pct"] = (df["actual"] / df["forecast"] - 1) * 100
    df["z_cum"] = [
        math.log(a / f) / (sigma * math.sqrt(h)) for a, f, h in zip(df["actual"], df["forecast"], df["step"])
    ]
    df["zone"] = [zone_of(z) for z in df["z_cum"]]

    # Kaç gündür üst üste dış bandın dışında?
    streak, streaks = 0, []
    for z in df["z_cum"]:
        streak = streak + 1 if abs(z) >= 2 else 0
        streaks.append(streak)
    df["outside_streak"] = streaks
    df["persistent"] = df["outside_streak"] >= PERSISTENT_DAYS
    return df


def shock_table(record: dict, actual: pd.Series) -> pd.DataFrame:
    """Anlık şok katmanı: her gün için 1 ve 5 günlük z skorları."""
    fc = record["forecast"]
    sigma = fc["sigma_daily"]
    pts = _points_frame(record)
    actual = actual.dropna()
    common = pts.index.intersection(actual.index)

    anchor = pd.Timestamp(fc["anchor_date"])
    prices = pd.concat([pd.Series([fc["anchor_price"]], index=[anchor]), actual.loc[common].astype(float)])
    path = pd.concat([pd.Series([fc["anchor_price"]], index=[anchor]), pts.loc[common, "forecast"]])

    out = pd.DataFrame(index=common)
    out["actual"] = prices.iloc[1:]
    out["ret_1d_pct"] = (prices / prices.shift(1) - 1).iloc[1:] * 100
    for k in SHOCK_WINDOWS:
        realized = (prices / prices.shift(k)).apply(lambda v: math.log(v) if pd.notna(v) else float("nan"))
        expected = (path / path.shift(k)).apply(lambda v: math.log(v) if pd.notna(v) else float("nan"))
        out[f"z_{k}d"] = ((realized - expected) / (sigma * math.sqrt(k))).iloc[1:]
    zcols = [f"z_{k}d" for k in SHOCK_WINDOWS]
    out["shock"] = out[zcols].abs().max(axis=1) >= SHOCK_Z
    return out


@dataclass
class Episode:
    episode_id: str
    instrument: str
    layer: str  # "şok" | "kümülatif"
    source: str  # şokta enstrüman, kümülatifte tahmin kaydı (ör. NAS100_..._v1)
    start: str
    end: str
    days: int  # epizoddaki işaretli gün sayısı
    peak_date: str
    peak_z: float
    peak_window: str  # "1d" | "5d" | "kümülatif"
    direction: str  # "yukarı" | "aşağı"
    move_pct: float  # epizod boyunca fiyat değişimi (%)
    status: str  # "kapandı" | "açık" | "banda döndü" | "devam ediyor"
    persistent: bool = False
    peak_move_pct: float = 0.0  # zirve penceresindeki fiyat değişimi (ör. 5 günlük şokta son 5 gün)
    fingerprint: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def _group_flagged(dates: list[pd.Timestamp], all_dates: pd.DatetimeIndex, gap: int) -> list[list[pd.Timestamp]]:
    """Aralarında en fazla `gap` sakin gün olan işaretli günleri gruplar."""
    pos = {d: i for i, d in enumerate(all_dates)}
    groups: list[list[pd.Timestamp]] = []
    for d in sorted(dates):
        if groups and pos[d] - pos[groups[-1][-1]] <= gap + 1:
            groups[-1].append(d)
        else:
            groups.append([d])
    return groups


def _day_direction(day: pd.Timestamp, shocks: pd.DataFrame, zcols: list[str]) -> int:
    row = shocks.loc[day, zcols]
    z = row[row.abs().idxmax()]
    return 1 if z > 0 else -1


def _split_on_direction_change(group: list, shocks: pd.DataFrame, zcols: list[str]) -> list[list]:
    """Çöküşün hemen ardından gelen toparlanma ayrı bir olaydır: yön değişince epizodu böl."""
    parts: list[list] = [[group[0]]]
    for day in group[1:]:
        if _day_direction(day, shocks, zcols) != _day_direction(parts[-1][-1], shocks, zcols):
            parts.append([day])
        else:
            parts[-1].append(day)
    return parts


def shock_episodes(instrument: str, shocks: pd.DataFrame, gap: int = EPISODE_GAP_DAYS) -> list[Episode]:
    flagged = list(shocks.index[shocks["shock"]])
    if not flagged:
        return []
    zcols = [f"z_{k}d" for k in SHOCK_WINDOWS]
    last_date = shocks.index[-1]
    pos = {d: i for i, d in enumerate(shocks.index)}
    episodes: list[Episode] = []
    groups = []
    for group in _group_flagged(flagged, shocks.index, gap):
        groups += _split_on_direction_change(group, shocks, zcols)
    for group in groups:
        block = shocks.loc[group, zcols]
        abs_block = block.abs()
        peak_date = abs_block.max(axis=1).idxmax()
        peak_col = abs_block.loc[peak_date].idxmax()
        peak_z = float(block.loc[peak_date, peak_col])
        first_pos = pos[group[0]]
        before = shocks["actual"].iloc[first_pos - 1] if first_pos > 0 else None
        start_price = before if before is not None else shocks["actual"].iloc[0] / (1 + shocks["ret_1d_pct"].iloc[0] / 100)
        move = (shocks.loc[group[-1], "actual"] / start_price - 1) * 100
        anchor_price = shocks["actual"].iloc[0] / (1 + shocks["ret_1d_pct"].iloc[0] / 100)
        path = [anchor_price, *shocks["actual"].tolist()]
        k = int(peak_col.replace("z_", "").replace("d", ""))
        peak_i = pos[peak_date] + 1
        peak_move = (path[peak_i] / path[max(peak_i - k, 0)] - 1) * 100
        closed = pos[last_date] - pos[group[-1]] > gap
        episodes.append(
            Episode(
                episode_id=f"{instrument}-SOK-{group[0]:%Y%m%d}",
                instrument=instrument,
                layer="şok",
                source=instrument,
                start=f"{group[0]:%Y-%m-%d}",
                end=f"{group[-1]:%Y-%m-%d}",
                days=len(group),
                peak_date=f"{peak_date:%Y-%m-%d}",
                peak_z=round(peak_z, 2),
                peak_window=peak_col.replace("z_", ""),
                direction="yukarı" if peak_z > 0 else "aşağı",
                move_pct=round(float(move), 2),
                status="kapandı" if closed else "açık",
                peak_move_pct=round(float(peak_move), 2),
            )
        )
    return episodes


def cumulative_episodes(instrument: str, source: str, tracked: pd.DataFrame) -> list[Episode]:
    """Fiyatın dış bandın (±2σ) dışında kaldığı kesintisiz dönemler."""
    outside = tracked.index[tracked["z_cum"].abs() >= 2]
    if len(outside) == 0:
        return []
    last_date = tracked.index[-1]
    episodes: list[Episode] = []
    for group in _group_flagged(list(outside), tracked.index, gap=0):
        block = tracked.loc[group]
        peak_date = block["z_cum"].abs().idxmax()
        peak_z = float(block.loc[peak_date, "z_cum"])
        still_out = group[-1] == last_date
        episodes.append(
            Episode(
                episode_id=f"{source}-KUM-{group[0]:%Y%m%d}",
                instrument=instrument,
                layer="kümülatif",
                source=source,
                start=f"{group[0]:%Y-%m-%d}",
                end=f"{group[-1]:%Y-%m-%d}",
                days=len(group),
                peak_date=f"{peak_date:%Y-%m-%d}",
                peak_z=round(peak_z, 2),
                peak_window="kümülatif",
                direction="yukarı" if peak_z > 0 else "aşağı",
                move_pct=round(float(block.loc[peak_date, "dev_pct"]), 2),
                status="devam ediyor" if still_out else "banda döndü",
                persistent=bool(len(group) >= PERSISTENT_DAYS),
            )
        )
    return episodes


def track_human_record(record: dict, actual: pd.Series, anchor_price: float) -> pd.DataFrame:
    """İnsan tahmini: hedefe ne kadar yol alındı, fiyat aralıkta mı?"""
    h = record["forecast"]
    created = pd.Timestamp(record["created_at_utc"][:10])
    actual = actual.dropna()
    actual = actual[actual.index >= created - pd.Timedelta(days=3)]
    df = pd.DataFrame({"actual": actual.astype(float)})
    span = h["target"] - anchor_price
    df["progress_pct"] = (df["actual"] - anchor_price) / span * 100 if span else float("nan")
    df["in_range"] = (df["actual"] >= h["lower"]) & (df["actual"] <= h["upper"])
    df["to_target_pct"] = (h["target"] / df["actual"] - 1) * 100
    return df
