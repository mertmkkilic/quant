"""README ve panonun ortak veri kaynağı.

Vitrindeki her sayı buradan geçer ve data/ altındaki dosyalardan okunur; elle yazılmış sayı yoktur.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from quant.config import DATA_DIR, FORECAST_DIR, HUMAN_DIR, INSTRUMENTS, JOURNAL_DIR, LABEL_DIR, REPLAY_DIR, TABLE_DIR
from quant.forecast.freeze import verify_record

LABEL = "baslangic"
REPLAY_ANCHOR = "2026-08-31"
REPO_URL = "https://github.com/mertmkkilic/quant"
SITE_URL = "https://mertmkkilic.github.io/quant/"
MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
# Bant içinde kalması beklenen gün yüzdesi (normal dağılım)
TARGET_1S, TARGET_2S = 68.3, 95.4


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def tr_number(x: float, digits: int = 2, sign: bool = False) -> str:
    """Türkçe sayı yazımı: 28003.51 → "28.003,51". Eksi işareti tipografik (−); sıfıra yuvarlanan sayı işaretsizdir."""
    x = round(float(x), digits)
    s = f"{abs(x):,.{digits}f}".translate(str.maketrans(",.", ".,"))
    return ("−" if x < 0 else "+" if sign and x > 0 else "") + s


def tr_pct(x: float, digits: int = 1, sign: bool = False) -> str:
    """Türkçe yüzde yazımı: −30.5 → "−%30,5"."""
    s = tr_number(x, digits, sign)
    return f"{s[0]}%{s[1:]}" if s[0] in "+−" else f"%{s}"


def tr_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def live_status() -> list[dict]:
    """Enstrüman başına canlı durum: son kapanış, v0/v1 sapması, Mert'in hedefi, canlı şok sayısı."""
    table = pd.read_csv(TABLE_DIR / "tablo_karne_canli.csv")
    episodes = load_json(JOURNAL_DIR / LABEL / "episodes.json")["episodes"]
    replay = load_json(REPLAY_DIR / REPLAY_ANCHOR / "episodes.json")["episodes"]
    out = []
    for code, inst in INSTRUMENTS.items():
        rows = table[table["enstruman"] == code].set_index("tahminci")
        past = [e for e in replay if e["layer"] == "şok" and e["instrument"] == code]
        out.append({
            "code": code, "name": inst.name, "unit": inst.unit,
            "close": rows.loc["v1", "son_kapanis"], "close_date": rows.loc["v1", "son_kapanis_tarihi"],
            "days": int(rows.loc["v1", "islem_gunu"]), "start": rows.loc["v1", "baslangic_fiyati"],
            "start_date": rows.loc["v1", "baslangic_tarihi"],
            "models": {v: {"z": rows.loc[v, "z_kumulatif"], "path": rows.loc[v, "tahmin_yolu"],
                           "deviation_pct": rows.loc[v, "sapma_yuzde"],
                           "inner": str(rows.loc[v, "ic_bantta"]) == "True",
                           "outer": str(rows.loc[v, "dis_bantta"]) == "True",
                           "end": _model_end(code, v)} for v in ("v0", "v1")},
            "target": rows.loc["Mert", "hedef"], "low": rows.loc["Mert", "aralik_alt"], "high": rows.loc["Mert", "aralik_ust"],
            "progress_pct": rows.loc["Mert", "hedefe_ilerleme_yuzde"], "in_range": str(rows.loc["Mert", "aralikta"]) == "True",
            "live_shocks": [e for e in episodes if e["layer"] == "şok" and e["instrument"] == code],
            "last_replay_shock": max(past, key=lambda e: e["peak_date"]) if past else None,
        })
    return out


def _model_end(code: str, version: str) -> float:
    """Dondurulmuş model tahmininin son günündeki değeri."""
    suffix = "" if version == "v0" else f"_{version}"
    (path,) = FORECAST_DIR.glob(f"{code}_*_{LABEL}{suffix}.json")
    return load_json(path)["forecast"]["points"][-1]["forecast"]


def band_status(model: dict) -> str:
    return "iç bant içinde" if model["inner"] else "iç bant dışında, dış bant içinde" if model["outer"] else "dış bant dışında"


def coverage() -> list[dict]:
    """Aynı 24 çeyrekte ham ve kalibre kapsama, bant daralması ve çeyrek sonu hata."""
    out = []
    for r in pd.read_csv(DATA_DIR / "backtest" / "ozet.csv").to_dict("records"):
        out.append({
            "name": INSTRUMENTS[r["instrument"]].name, "quarters": int(r["quarters_cal"]),
            "raw_1s": r["coverage_1s_same"], "cal_1s": r["coverage_1s_cal"],
            "raw_2s": r["coverage_2s_same"], "cal_2s": r["coverage_2s_cal"],
            "narrower_pct": 100 * (1 - r["width_1s_cal_pct"] / r["width_1s_same_pct"]),
            "mae_v0": r["mae_v0_pct"], "mae_v1": r["mae_v1_pct"], "mae_flat": r["mae_flat_pct"],
        })
    return out


def navigation_table() -> pd.DataFrame:
    return pd.read_csv(TABLE_DIR / "tablo_parmakizi_navigasyon.csv")


def cause_scores() -> dict[str, tuple[int, int]]:
    """(doğru, vaka) sayıları: parmak izi, navigasyon ve yalnızca Denetçi'nin incelediği vakalar."""
    t = navigation_table()
    t = t[t["eslesme"].isin(["aynı gün", "yakın tarih"])]
    audited = t[t["denetci_rota1"] != "denetlenmedi"]

    def score(frame, col):
        return int((frame[col].astype(str) == "True").sum()), len(frame)

    return {
        "fingerprint": score(t, "parmak_izi_dogru"),
        "route1": score(t, "rota1_dogru"), "top2": score(t, "ilk2_dogru"),
        "route1_audited": score(audited, "rota1_dogru"), "top2_audited": score(audited, "ilk2_dogru"),
    }


def shock_log() -> list[dict]:
    """Şok günlüğü: geriye dönük denemenin her şoku, makinenin rota 1'i ve insan etiketiyle birlikte."""
    verified = {}
    for lb in load_json(LABEL_DIR / f"replay_{REPLAY_ANCHOR}.json")["labels"]:
        code, _, d = lb["episode_id"].rsplit("-", 2)
        verified[(code, f"{d[:4]}-{d[4:6]}-{d[6:]}")] = lb
    windows = {(e["instrument"], e["peak_date"]): int(e["peak_window"].removesuffix("d"))
               for e in load_json(REPLAY_DIR / REPLAY_ANCHOR / "episodes.json")["episodes"] if e["layer"] == "şok"}
    december = {(lb["instrument"], lb["date"]): lb for lb in load_json(LABEL_DIR / "canli_2026-12.json")["labels"]}
    out = []
    for r in navigation_table().to_dict("records"):
        code, day = r["enstruman"], r["epizod_tarihi"]
        labelled = verified.get((code, r["etiket_tarihi"]))
        out.append({
            "date": day, "name": INSTRUMENTS[code].name, "move_pct": r["hareket_yuzde"], "z": r["zirve_z"], "window": windows[(code, day)],
            "route1": r["rota1_kok"], "trigger": r["rota1_tetikleyici"], "confidence": r["rota1_guven"],
            "route1_correct": str(r["rota1_dogru"]) == "True" if labelled else None,
            "audit": r["denetci_rota1"] if labelled else None,
            "label_date": r["etiket_tarihi"] if labelled else None,
            "verified": labelled["verified_detail"] if labelled else None,
            "december": december.get((code, day)),
        })
    return sorted(out, key=lambda e: (e["date"], e["name"]))  # eskiden yeniye: sok_gunlugu açıklaması bu sırayı anlatır


def frozen_forecasts() -> list[dict]:
    """Dondurulmuş tahminler ve hash'leri. Hash tutmuyorsa vitrin üretilmez."""
    out = []
    for path in sorted(FORECAST_DIR.glob(f"*_{LABEL}*.json")) + sorted(HUMAN_DIR.glob(f"*_{LABEL}.json")):
        if not verify_record(path):
            raise ValueError(f"{path.name}: hash tutmuyor, dondurulmuş tahmin değişmiş!")
        rec = load_json(path)
        out.append({"file": path.relative_to(DATA_DIR.parent).as_posix(), "name": rec["name"], "hash": rec["forecast_hash"],
                    "who": "Mert" if rec.get("kind") == "human" else rec.get("model_version", "v0"), "created": rec["created_at_utc"]})
    return out
