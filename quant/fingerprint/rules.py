"""Parmak izi kuralları.

Bir şok gününde üç enstrümanın aynı günkü z skorlarına bakılır:
    "+"  : z > +1   (beklenenden belirgin yukarı)
    "−"  : z < −1   (beklenenden belirgin aşağı)
    "0"  : |z| ≤ 1  (belirgin hareket yok)
    "*"  : ne olursa olsun

Her kural bir olay türünün "imzasıdır". Örneğin jeopolitik bir kriz petrolü ve
altını yukarı, Nasdaq'ı aşağı iter. Bu imza ile o günün işaretleri eşleşirse kural
"aday neden" olarak önerilir. Bu bir KANIT değil, bir HİPOTEZDİR: son kararı
olay takvimi, haberler ve yapay zeka yorumcu (Faz 3–4) birlikte verir.
"""

from __future__ import annotations

from dataclasses import dataclass

from quant.config import FINGERPRINT_MOVE_Z

ORDER = ("BRENT", "NAS100", "XAUUSD")


@dataclass(frozen=True)
class Rule:
    key: str
    name: str  # Türkçe kategori adı
    signature: dict[str, str]  # enstrüman → "+", "−", "0", "*"
    explanation: str


RULES: tuple[Rule, ...] = (
    Rule("jeopolitik", "Jeopolitik risk",
         {"BRENT": "+", "XAUUSD": "+", "NAS100": "−"},
         "Arz endişesi petrolü, güvenli liman talebi altını yükseltir; riskli varlıklar satılır."),
    Rule("resesyon", "Resesyon / büyüme korkusu",
         {"BRENT": "−", "NAS100": "−", "XAUUSD": "+"},
         "Talep beklentisi düşer, hisseler satılır, para güvenli limana kaçar."),
    Rule("fed_sahin", "Fed şahin / faiz yükselişi",
         {"NAS100": "−", "XAUUSD": "−", "BRENT": "*"},
         "Yüksek faiz beklentisi, gelecekteki kazançları iskontolayan teknoloji hisselerini ve getirisi olmayan altını baskılar."),
    Rule("fed_guvercin", "Fed güvercin / faiz indirimi",
         {"NAS100": "+", "XAUUSD": "+", "BRENT": "0"},
         "Düşük faiz beklentisi hem hisseleri hem altını destekler."),
    Rule("dolar_zayif", "Dolar zayıflaması",
         {"BRENT": "+", "NAS100": "+", "XAUUSD": "+"},
         "Dolar cinsinden fiyatlanan varlıkların hepsi aynı anda yükselir."),
    Rule("risk_istahi", "Risk iştahı / güçlü büyüme",
         {"BRENT": "+", "NAS100": "+", "XAUUSD": "0"},
         "Büyüme beklentisi petrol talebini ve hisseleri birlikte destekler."),
    Rule("risk_kacisi", "Genel risk kaçışı / likidite sıkışması",
         {"BRENT": "−", "NAS100": "−", "XAUUSD": "−"},
         "Her şey birlikte satılır; yatırımcılar nakde geçer."),
    Rule("petrol_ozel", "Petrole özel (OPEC+, stok, arz)",
         {"BRENT": "±", "NAS100": "0", "XAUUSD": "0"},
         "Yalnızca petrol hareket eder: üretim kararı, stok verisi ya da arz kesintisi."),
    Rule("teknoloji_ozel", "Teknolojiye özel (bilanço, yapay zeka, regülasyon)",
         {"NAS100": "±", "BRENT": "0", "XAUUSD": "0"},
         "Yalnızca Nasdaq hareket eder: büyük şirket bilançosu ya da sektör haberi."),
    Rule("altin_ozel", "Altına özel (merkez bankası alımı, fiziki talep)",
         {"XAUUSD": "±", "BRENT": "0", "NAS100": "0"},
         "Yalnızca altın hareket eder: merkez bankası alımları, ETF akışları."),
)


_ARROW = {"+": "▲", "−": "▼", "0": "·", "?": "?"}


def sign_of(z: float | None, threshold: float = FINGERPRINT_MOVE_Z) -> str:
    if z is None or z != z:  # NaN
        return "?"
    if z > threshold:
        return "+"
    if z < -threshold:
        return "−"
    return "0"


def _matches(required: str, actual: str) -> bool:
    if required == "*":
        return True
    if actual == "?":
        return False
    if required == "±":
        return actual in ("+", "−")
    return required == actual


def classify(z_by_instrument: dict[str, float | None]) -> dict:
    """Bir günün üç z skorundan parmak izi ve eşleşen olay türlerini döndürür."""
    signs = {code: sign_of(z_by_instrument.get(code)) for code in ORDER}
    matches = [
        {"key": r.key, "name": r.name, "explanation": r.explanation}
        for r in RULES
        if all(_matches(r.signature[c], signs[c]) for c in ORDER)
    ]
    return {
        "z": {c: (None if z_by_instrument.get(c) is None else round(float(z_by_instrument[c]), 2)) for c in ORDER},
        "signs": signs,
        "pattern": " ".join(f"{c}{_ARROW[signs[c]]}" for c in ORDER),
        "matches": matches,
        "verdict": matches[0]["name"] if len(matches) == 1 else (
            "Belirsiz (birden fazla imza)" if matches else "Sınıflandırılamadı"
        ),
    }
