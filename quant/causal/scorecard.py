"""Parmak izi ve navigasyon karnesi: makinenin önerdiği nedenler, doğrulanmış nedenlerle karşılaştırılır.

EŞLEŞTİRME
    Epizod kimlikleri veri düzeltilince değişebilir; bu yüzden etiketler enstrüman + tarihle eşlenir:
    1. "aynı gün": epizodun zirve günü etiketin günüdür.
    2. "yakın tarih": aynı enstrümanda ve aynı yönde, en fazla 3 takvim günü uzaktaki en yakın epizod.
    Hiçbiri yoksa etiket "şok değil" olur (o gün artık eşiği aşmıyor) ve oranlara katılmaz.

DOĞRU SAYILMA
    Parmak izi  : tek bir imza eşleşti ve anahtarı doğrulanmış nedenin anahtarıyla aynı.
    Navigasyon  : rotanın ilk düğümü (kök hikâye) kabul edilen kök hikâyelerden biri.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

MAX_DATE_GAP_DAYS = 3


def _gap(a: str, b: str) -> int:
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)


def label_date(label: dict) -> tuple[str, str]:
    """Kimlikten (enstrüman, tarih): "BRENT-SOK-20261102" → ("BRENT", "2026-11-02")"""
    code, _, d = label["episode_id"].rsplit("-", 2)
    return code, f"{d[:4]}-{d[4:6]}-{d[6:]}"


def match_episodes(targets: list[tuple[str, str, str | None]], episodes: list[dict]) -> list[tuple[dict | None, str]]:
    """Her (enstrüman, tarih, yön) için (epizod, eşleşme türü). Bir epizod en fazla bir etikete verilir."""
    shocks = [e for e in episodes if e["layer"] == "şok"]
    used: set[str] = set()
    out: list[tuple[dict | None, str]] = [(None, "şok değil")] * len(targets)
    for i, (code, day, _) in enumerate(targets):
        for e in shocks:
            if e["instrument"] == code and e["peak_date"] == day:
                out[i] = (e, "aynı gün")
                used.add(e["episode_id"])
    for i, (code, day, direction) in enumerate(targets):
        if out[i][0]:
            continue
        near = [e for e in shocks if e["instrument"] == code and e["episode_id"] not in used
                and direction in (None, e["direction"]) and _gap(e["peak_date"], day) <= MAX_DATE_GAP_DAYS]
        if near:
            e = min(near, key=lambda e: _gap(e["peak_date"], day))
            out[i] = (e, "yakın tarih")
            used.add(e["episode_id"])
    return out


def _audit_verdict(route: dict, code: str, day: str, audits: list[dict]) -> str:
    """Denetçi bu rotayı (aynı vaka, kök ve tetikleyici) incelediyse kararı."""
    trigger = (route["trigger"] or "").rstrip("…")
    for a in audits:
        if label_date(a) == (code, day) and a["claimed_root"] == route["root_cause"] and a["claimed_trigger"].startswith(trigger):
            return a["verdict"]
    return "denetlenmedi"


def build_table(labels: list[dict], roots: list[dict], audits: list[dict],
                episodes: list[dict], navigation: list[dict], directions: dict[str, str]) -> pd.DataFrame:
    """Etiketli her vaka için bir satır; sonda etiketi olmayan yeni şoklar.

    directions: etiket kimliği → hareketin yönü ("yukarı" / "aşağı"), yakın tarih eşleşmesinde kullanılır.
    """
    accepted = {(r["instrument"], r["date"]): r["accepted"] for r in roots}
    routes_of = {n["target"]: n["routes"] for n in navigation}
    targets = [(*label_date(lb), directions.get(lb["episode_id"])) for lb in labels]
    rows, seen = [], set()

    def base(ep: dict) -> dict:
        r = routes_of.get(ep["episode_id"], [])
        return {
            "epizod_tarihi": ep["peak_date"], "zirve_z": ep["peak_z"], "hareket_yuzde": ep["peak_move_pct"],
            "parmak_izi": ep["fingerprint"]["verdict"],
            "rota1_guven": r[0]["confidence"] if r else None,
            "rota1_kok": r[0]["root_cause"] if r else None, "rota1_tetikleyici": r[0]["trigger"] if r else None,
            "rota2_kok": r[1]["root_cause"] if len(r) > 1 else None,
        }

    for lb, (code, day, _), (ep, how) in zip(labels, targets, match_episodes(targets, episodes)):
        row = {"enstruman": code, "etiket_tarihi": day, "eslesme": how, "dogrulanmis_neden": lb["verified_key"]}
        if ep:
            seen.add(ep["episode_id"])
            matches = ep["fingerprint"]["matches"]
            routes = routes_of.get(ep["episode_id"], [])
            hit = [r["nodes"][0] in accepted[(code, day)] for r in routes[:2]]
            row |= base(ep) | {
                "parmak_izi_dogru": len(matches) == 1 and matches[0]["key"] == lb["verified_key"],
                "rota1_dogru": bool(hit) and hit[0],
                "ilk2_dogru": any(hit),
                "denetci_rota1": _audit_verdict(routes[0], code, day, audits) if routes else None,
            }
        rows.append(row)
    for ep in episodes:
        if ep["layer"] == "şok" and ep["episode_id"] not in seen:
            rows.append({"enstruman": ep["instrument"], "eslesme": "etiket yok"} | base(ep))
    cols = ["enstruman", "etiket_tarihi", "epizod_tarihi", "eslesme", "zirve_z", "hareket_yuzde", "dogrulanmis_neden",
            "parmak_izi", "parmak_izi_dogru", "rota1_kok", "rota1_tetikleyici", "rota1_guven", "rota1_dogru",
            "denetci_rota1", "rota2_kok", "ilk2_dogru"]
    return pd.DataFrame(rows, columns=cols)


def summarize(table: pd.DataFrame) -> pd.DataFrame:
    """Kaç vakada doğru? Yalnızca etiketli ve hâlâ şok sayılan vakalar sayılır."""
    t = table[table["eslesme"].isin(["aynı gün", "yakın tarih"])]
    rows = []
    for col, name in (("parmak_izi_dogru", "Parmak izi doğru"), ("rota1_dogru", "Navigasyon: rota 1 kökü doğru"),
                      ("ilk2_dogru", "Navigasyon: doğru kök ilk 2 rotada")):
        k, n = int(t[col].astype(bool).sum()), len(t)
        rows.append({"olcut": name, "dogru": k, "vaka": n, "oran_yuzde": 100 * k / n if n else float("nan")})
    return pd.DataFrame(rows)
