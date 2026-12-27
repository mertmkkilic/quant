"""Panonun sade dil katmanı: metinleri data/pano/ceviri.json dosyasından okur, HTML parçasına çevirir.

Metinler burada yazılmaz ve değiştirilmez; dosyada ne varsa sayfaya o çıkar.
"""

from __future__ import annotations

import re
from functools import cache
from html import escape

from quant.config import DATA_DIR
from quant.pano.data import load_json

TEXT_FILE = DATA_DIR / "pano" / "ceviri.json"


@cache
def texts() -> dict:
    return load_json(TEXT_FILE)


# --- Sayıya kelime (z etiketleri) ---

def z_level(z: float, shock: bool = False) -> dict:
    """|z| değerinin düştüğü eşik satırı: alt ≤ |z| < üst.

    shock=True: 1/5 günlük şok z'si. Kümülatif sapmada "Şok" etiketi kullanılmaz; |z| ≥ 2 hep "Sıra dışı"dır
    (ceviri.json → z_etiketleri.kullanim).
    """
    levels = texts()["z_etiketleri"]["esikler"]
    if not shock:
        *calm, last, _ = levels
        levels = [*calm, last | {"ust": None}]
    for level in levels:
        if abs(z) >= level["alt"] and (level["ust"] is None or abs(z) < level["ust"]):
            return level
    raise ValueError(f"z = {z} için etiket yok.")


def z_badge(z: float, shock: bool = False) -> str:
    level = z_level(z, shock)
    return f'<span class="rozet {escape(level["renk"])}">{escape(level["etiket"])}</span>'


def z_sentences(models: dict) -> str:
    """Karttaki eşik cümlesi. v0 ve v1 aynı eşikteyse cümle bir kez yazılır."""
    levels = {v: z_level(m["z"]) for v, m in models.items()}
    if len({level["etiket"] for level in levels.values()}) == 1:
        return f'<p>{escape(next(iter(levels.values()))["cumle"])}</p>'
    return "".join(f'<p>{v}: {escape(level["cumle"])}</p>' for v, level in levels.items())


# --- Sözlük ---

# Bu etiketlerin içindeki metin işaretlenmez: başlıklar, bağlantılar, formüller, kapalı kutular
_SKIP_TAGS = {"h1", "h2", "h3", "th", "a", "code", "svg", "button", "summary", "details"}
_VOID_TAGS = {"br", "img", "hr", "input", "meta", "link"}
_WHOLE_WORD = {"red", "roll"}  # kısa anahtarlar: ek almış hali başka sözcük olabilir ("reddetti")
_NOT_AFTER = {"güven": "li|lik|il"}  # "güvenli", "güvenlik", "güvenilir" başka anlamdadır


def _tr_lower(text: str) -> str:
    """Türkçe küçük harf (İ → i, I → ı); harf sayısı değişmez, konumlar korunur."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def _pattern(key: str) -> re.Pattern:
    """Anahtar için arama deseni. Tek harfli anahtarlar yalnızca tek başına duran sembolle eşleşir."""
    k = re.escape(_tr_lower(key))
    if key == "σ":
        return re.compile(r"(?<![±+−][12])σ(?!\w)")  # "2,5σ" olur; "±1σ" bant terimidir
    if len(key) == 1:  # özgün metinde aranır: "8-K" ya da "R" sembol değildir
        return re.compile(rf"(?<![\w-]){re.escape(key)}(?![\w-])")
    if key in _WHOLE_WORD:
        return re.compile(rf"(?<!\w){k}(?!\w)")
    stop = f"(?!{_NOT_AFTER[key]})" if key in _NOT_AFTER else ""
    tail = r"\w*" if key[-1].isalnum() else ""
    return re.compile(rf"(?<!\w){k}{stop}{tail}")


def _text_nodes(parts: list[str]) -> list[int]:
    """Etiket/metin parçaları içinde işaretlenebilir metinlerin sıra numaraları."""
    out, stack = [], []
    for i, part in enumerate(parts):
        if not part.startswith("<"):
            if part.strip() and not any(stack):
                out.append(i)
            continue
        name = re.match(r"</?([a-zA-Z0-9]+)", part)[1]
        if part.startswith("</"):
            stack.pop()
        elif name not in _VOID_TAGS and not part.endswith("/>"):
            stack.append(name in _SKIP_TAGS or 'class="formul"' in part)
    return out


def _box(entry: dict) -> str:
    return (f'<p>{escape(entry["gunluk"])}</p><p><strong>Lise karşılığı:</strong> {escape(entry["lise"])}</p>'
            f'<p><strong>Örnek:</strong> {escape(entry["ornek"])}</p>')


def mark_terms(body: str) -> str:
    """Her sözlük teriminin sayfada ilk geçtiği yeri düğmeye çevirir ve açılan kutuları sona ekler.

    Önce uzun anahtarlar aranır; tek harfli anahtar (k, r, z, σ) yalnızca uzun anahtar sayfada hiç
    yoksa kullanılır. Böylece Yöntem sayfasındaki getiri "r"si korelasyon sanılmaz.
    """
    parts = re.split(r"(<[^>]+>)", body)
    nodes = _text_nodes(parts)
    lowered = {i: _tr_lower(parts[i]) for i in nodes}
    taken: dict[int, list[tuple[int, int, int]]] = {}  # metin → [(baş, son, terim)]
    for number, entry in enumerate(texts()["sozluk"]):
        for keys in ([k for k in entry["anahtar"] if len(k) > 1], [k for k in entry["anahtar"] if len(k) == 1]):
            hits = [(i, m.start(), m.end()) for k in keys for i in nodes for m in _pattern(k).finditer(parts[i] if len(k) == 1 else lowered[i])
                    if not any(m.start() < end and start < m.end() for start, end, _ in taken.get(i, []))]
            if hits:
                i, start, end = min(hits, key=lambda h: (h[0], h[1], -h[2]))
                taken.setdefault(i, []).append((start, end, number))
                break
    for i, spans in taken.items():
        for start, end, number in sorted(spans, reverse=True):
            word = parts[i][start:end]
            parts[i] = f'{parts[i][:start]}<button type="button" class="terim" popovertarget="terim-{number}">{word}</button>{parts[i][end:]}'
    used = sorted({number for spans in taken.values() for _, _, number in spans})
    boxes = "".join(f'<div popover id="terim-{n}" class="terim-kutu" role="note"><p class="terim-ad">{escape(texts()["sozluk"][n]["terim"])}</p>'
                    f'{_box(texts()["sozluk"][n])}</div>' for n in used)
    return "".join(parts) + boxes


def glossary_list() -> str:
    return "".join(f'<section class="sozluk-madde"><h2>{escape(e["terim"])}</h2><div>{_box(e)}</div></section>' for e in texts()["sozluk"])


# --- Grafik ve tablo açıklamaları ---

def explain(key: str) -> str:
    """Grafiğin ya da tablonun hemen üstüne konan "Bu grafik ne söylüyor?" kutusu. Üç canlı grafiğin metni ortaktır."""
    notes = texts()["grafik_aciklamalari"]
    text = notes["sekil_canli" if key.startswith("sekil_canli") else key]
    return f'<aside class="aciklama"><p class="aciklama-ad">{escape(notes["baslik"])}</p><p>{escape(text)}</p></aside>'


# --- Anlatı bölümleri ---

def _steps(steps: list[dict]) -> str:
    return "".join(f'<li><h3>{escape(s["baslik"])}</h3><p>{escape(s["metin"])}</p></li>' for s in steps)


def sixty_seconds() -> str:
    """Ana sayfanın başındaki dört adımlı özet (yan yana, telefonda alt alta)."""
    t = texts()["altmis_saniye"]
    return (f'<section class="ozet"><h2>{escape(t["baslik"])}</h2><p class="giris">{escape(t["giris"])}</p>'
            f'<ol class="adimlar">{_steps(t["adimlar"])}</ol></section>')


def shock_story() -> str:
    """Şok günlüğünün başındaki örnek vaka (dikey zaman çizgisi)."""
    t = texts()["sok_hikayesi"]
    return f'<section><h2>{escape(t["baslik"])}</h2><ol class="zaman">{_steps(t["adimlar"])}</ol></section>'
