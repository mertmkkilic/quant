"""Gazeteci çıktısının kod ile denetimi.

Yapay zekanın yazdığı her şey buradan geçer. Güven seviyesini yapay zeka değil,
bu dosyadaki kurallar belirler:
    yüksek : en az bir kademe 1 (resmi) kaynak YA DA iki farklı kademe 2 yayıncı
    orta   : tek bir kademe 2 kaynak
    düşük  : yalnızca kademe 3 kaynaklar
"""

from __future__ import annotations

import re
from datetime import date, timedelta

EVENT_ID = re.compile(r"^EVT-(\d{8})-[a-z0-9-]+$")
LINK_RELATIONS = {"neden_oldu", "hizlandirdi", "beklentisini_olusturdu", "tersine_cevirdi", "zayiflatti"}
INSTRUMENTS = {"BRENT", "NAS100", "XAUUSD", "other"}
MAX_EVENT_AGE_DAYS = 10  # günlük taramada olay en fazla bu kadar eski olabilir
SOURCE_BEFORE_EVENT_DAYS = 3  # planlanmamış bir olay için kaynak bundan önce yayımlanmış olamaz


def _d(value: str | None) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def confidence_from_sources(sources: list[dict]) -> str:
    tiers = [int(s.get("tier", 3)) for s in sources if s.get("url")]
    tier2_publishers = {str(s.get("publisher", "")).strip().lower() for s in sources if int(s.get("tier", 3)) == 2}
    if 1 in tiers or len(tier2_publishers) >= 2:
        return "high"
    if 2 in tiers:
        return "medium"
    return "low"


def validate_daily(payload: dict, run_date: date, known_event_dates: dict[str, str]) -> tuple[dict, list[str]]:
    """Gazeteci'nin günlük çıktısını temizler. Döndürür: (temiz veri, sorun listesi)."""
    issues: list[str] = []
    events_out: list[dict] = []
    dates = dict(known_event_dates)

    for ev in payload.get("events", []):
        eid = str(ev.get("event_id", ""))
        m = EVENT_ID.match(eid)
        ev_date = _d(ev.get("date"))
        if not m or not ev_date:
            issues.append(f"{eid or '?'}: geçersiz kimlik ya da tarih, atlandı")
            continue
        if m.group(1) != ev_date.strftime("%Y%m%d"):
            issues.append(f"{eid}: kimlikteki tarih ile olay tarihi uyuşmuyor, atlandı")
            continue
        if ev_date > run_date:
            issues.append(f"{eid}: gelecekte bir tarih, atlandı")
            continue
        if (run_date - ev_date).days > MAX_EVENT_AGE_DAYS:
            issues.append(f"{eid}: {MAX_EVENT_AGE_DAYS} günden eski, atlandı")
            continue

        sources = []
        for s in ev.get("sources", []):
            pub = _d(s.get("published"))
            tier = int(s.get("tier", 3)) if str(s.get("tier", "3")).isdigit() else 3
            if not s.get("url") or tier not in (1, 2, 3):
                continue
            if pub and pub > run_date + timedelta(days=1):
                issues.append(f"{eid}: kaynak gelecekte yayımlanmış görünüyor ({s.get('url')}), çıkarıldı")
                continue
            if pub and not ev.get("planned") and pub < ev_date - timedelta(days=SOURCE_BEFORE_EVENT_DAYS):
                issues.append(f"{eid}: kaynak olaydan {(ev_date - pub).days} gün önce yayımlanmış ({s.get('url')}), çıkarıldı")
                continue
            sources.append({**s, "tier": tier})
        if not sources:
            issues.append(f"{eid}: geçerli kaynak kalmadı, atlandı")
            continue

        computed = confidence_from_sources(sources)
        if ev.get("confidence") and ev["confidence"] != computed:
            issues.append(f"{eid}: güven '{ev['confidence']}' → '{computed}' (kurala göre düzeltildi)")
        events_out.append({**ev, "sources": sources, "confidence": computed})
        dates[eid] = ev_date.isoformat()

    links_out = []
    for ln in payload.get("event_links", []):
        a, b = ln.get("from_event_id"), ln.get("to_event_id")
        if a not in dates or b not in dates:
            issues.append(f"bağlantı {a} → {b}: bilinmeyen olay, atlandı")
            continue
        if dates[a] > dates[b]:
            issues.append(f"bağlantı {a} → {b}: neden sonuçtan sonra, atlandı")
            continue
        if ln.get("relation") not in LINK_RELATIONS or not ln.get("source_url"):
            issues.append(f"bağlantı {a} → {b}: ilişki türü ya da kaynak eksik, atlandı")
            continue
        links_out.append(ln)

    claims_out = []
    for c in payload.get("causal_claims", []):
        cause = c.get("cause_event_id")
        if cause not in dates or c.get("effect_instrument") not in INSTRUMENTS or not c.get("source_url"):
            issues.append(f"iddia {cause} → {c.get('effect_instrument')}: eksik ya da bilinmeyen, atlandı")
            continue
        eff = _d(c.get("effect_date"))
        if eff and eff.isoformat() < dates[cause]:
            issues.append(f"iddia {cause}: etki nedenden önce, atlandı")
            continue
        claims_out.append(c)

    clean = {
        **payload,
        "events": events_out,
        "event_links": links_out,
        "causal_claims": claims_out,
        "validation_issues": issues,
    }
    return clean, issues
