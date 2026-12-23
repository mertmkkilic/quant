"""Olay pencereleri: piyasa olayı önceden mi fiyatlıyor?

GÜNLÜK ŞOK
    z_t = r_t / σ_(t−1)     r_t: düzeltilmiş günlük log getiri, σ_(t−1): bir önceki günün oynaklık endeksinden günlük σ
    Böylece bütün yıl aynı ölçekte ölçülür ve olay günü sıçrayan oynaklık kendi z'sini küçültmez.

PENCERELER (işlem günü):  öncesi −10…−1,  olay günü 0,  sonrası +1…+5.  Her pencerede z'ler toplanır.

YÖNLÜ TOPLAM
    İyi ve kötü haberlerin z'leri ortalamada birbirini götürür. Bu yüzden toplam, olay günü z'sinin işaretiyle çarpılır:
        yönlü = işaret(z_0) · Σz
    Öncesi yönlü > 0: fiyat olaydan önce de aynı yöne gidiyordu (önceden fiyatlama işareti).
    Sonrası yönlü > 0: hareket sürdü;  < 0: geri alındı.

ŞANS ARALIĞI
    Rastgele günlerde m bağımsız z'nin toplamının standart sapması √m'dir; n olayın ortalamasında √m/√n.
    n olarak FARKLI GÜN sayısı alınır (aynı günün iki enstrümanı bağımsız sayılmaz).

İLGİLİ ENSTRÜMAN sonuca bakmadan, olay kategorisine göre sabittir (RELEVANT). Kaynağın "hareket etti" dediği enstrümanı
seçmek, zaten hareket etmiş olanı seçmek olurdu.
"""

from __future__ import annotations

import math

import pandas as pd

from quant.forecast.build_v1 import daily_sigma_from_index
from quant.mathlib.stats import mean

PRE_DAYS, POST_DAYS = 10, 5
CONFIDENT = ("high", "medium")
RELEVANT = {
    "bilanco": ("NAS100",),
    "merkez_bankasi": ("NAS100", "XAUUSD"),
    "jeopolitik": ("BRENT", "XAUUSD"),
    "siyaset": ("NAS100",),
    "makro_veri": ("NAS100", "XAUUSD"),
}
CLOSE_HOUR_ET = 16


def daily_z(returns: pd.Series, vol_index: pd.Series) -> pd.Series:
    """z_t = r_t / σ_(t−1); oynaklık endeksinin olaydan ÖNCEKİ son değeri kullanılır."""
    level = vol_index.dropna().reindex(vol_index.index.union(returns.index)).ffill().shift(1).reindex(returns.index)
    return (returns / level.map(daily_sigma_from_index)).dropna()


def event_day(event: dict, index: pd.DatetimeIndex) -> int | None:
    """Olay gününün sırası. Tatildeyse ya da kapanıştan sonra açıklandıysa bir sonraki işlem günü."""
    day = pd.Timestamp(event["date"])
    time = event.get("time_et") or ""
    if time[:2].isdigit() and int(time[:2]) >= CLOSE_HOUR_ET:
        day += pd.Timedelta(days=1)
    i = int(index.searchsorted(day))
    return i if i < len(index) else None


def window_table(events: list[dict], z: dict[str, pd.Series]) -> pd.DataFrame:
    """Olay günü × kategori × enstrüman başına bir satır (aynı günün kopya olayları birleşir)."""
    rows: dict[tuple, dict] = {}
    for ev in sorted(events, key=lambda e: e["date"]):
        cat = ev.get("category")
        if ev.get("confidence") not in CONFIDENT or cat not in RELEVANT:
            continue
        for code in RELEVANT[cat]:
            s = z[code]
            i = event_day(ev, s.index)
            if i is None or i < PRE_DAYS:
                continue
            key = (s.index[i], cat, code)
            if key in rows:
                if ev["event_id"] not in rows[key]["olaylar"].split("; "):
                    rows[key]["olaylar"] += f"; {ev['event_id']}"
                continue
            sign = 1 if s.iloc[i] >= 0 else -1
            pre = float(s.iloc[i - PRE_DAYS:i].sum())
            post = float(s.iloc[i + 1:i + 1 + POST_DAYS].sum()) if i + POST_DAYS < len(s) else float("nan")
            rows[key] = {"gun": f"{s.index[i]:%Y-%m-%d}", "kategori": cat, "enstruman": code, "olaylar": ev["event_id"],
                         "z_oncesi": pre, "z_olay": float(s.iloc[i]), "z_sonrasi": post,
                         "yonlu_oncesi": sign * pre, "yonlu_sonrasi": sign * post}
    return pd.DataFrame(list(rows.values()))


def ordinary_abs_z(z: dict[str, pd.Series], start: str) -> dict[str, float]:
    """Enstrüman başına, `start`tan beri bütün günlerin ortalama |z|'si: olay günü bununla karşılaştırılır."""
    return {code: mean(s.loc[start:].abs().tolist()) for code, s in z.items()}


def summarize(table: pd.DataFrame, ordinary: dict[str, float]) -> pd.DataFrame:
    """Kategori ortalamaları ve şans aralığı (±2 standart hata)."""
    out = []
    for cat, g in [(c, table[table["kategori"] == c]) for c in RELEVANT] + [("TÜMÜ", table)]:
        if g.empty:
            continue
        full = g.dropna(subset=["z_sonrasi"])
        days, days_post = g["gun"].nunique(), full["gun"].nunique()
        chance_pre = 2 * math.sqrt(PRE_DAYS / days)
        chance_post = 2 * math.sqrt(POST_DAYS / days_post) if days_post else float("nan")
        pre = mean(g["yonlu_oncesi"].tolist())
        post = mean(full["yonlu_sonrasi"].tolist()) if days_post else float("nan")
        out.append({
            "kategori": cat, "farkli_gun": days, "olcum": len(g),
            "z_oncesi": mean(g["z_oncesi"].tolist()), "z_olay": mean(g["z_olay"].tolist()),
            "z_sonrasi": mean(full["z_sonrasi"].tolist()) if days_post else float("nan"),
            "olay_gunu_mutlak_z": mean(g["z_olay"].abs().tolist()),
            "siradan_gun_mutlak_z": mean([ordinary[c] for c in g["enstruman"]]),
            "yonlu_oncesi": pre, "sans_araligi_oncesi": chance_pre, "oncesi_belirgin": abs(pre) > chance_pre,
            "yonlu_sonrasi": post, "sans_araligi_sonrasi": chance_post, "sonrasi_belirgin": abs(post) > chance_post,
        })
    return pd.DataFrame(out)
