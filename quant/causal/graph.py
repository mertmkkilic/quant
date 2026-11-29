"""Nedensellik navigasyonu.

Navigasyon uygulaması gibi çalışır: hedef bir fiyat hareketidir, başlangıç noktaları
olaylar ve hikâyelerdir. Aradaki tüm "yollar" taranır, en güvenilir olanı sunulur.

DÜĞÜMLER
    hikâye  : aylarca süren kök süreç (ör. İran savaşı, Fed'in faiz artırım döngüsü)
    olay    : tarihli tek bir gelişme (ör. 2 Kasım Katar arabuluculuğu)
    hareket : fiyattaki sapma epizodu (ör. 2 Kasım Brent −%10.9)

KENARLAR (neden → sonuç), her birinin bir GÜVEN değeri vardır (0 ile 1 arası):
    - Güvenilir bir kaynak bu bağlantıyı açıkça yazmışsa (kademe 1: 0.9, kademe 2: 0.8, kademe 3: 0.4).
      Birbirinden bağımsız birden fazla kaynak varsa "en az biri doğru" olasılığıyla birleşir:
          güven = 1 − (1 − g1)(1 − g2)...
    - Olay bir hikâyenin parçasıysa (hikâye → olay).
    - Yalnızca zamanca yakınlık varsa: düşük taban güven, zaman uzadıkça YUMUŞAKÇA azalır
          güven = taban · (1/2)^(gün / yarı_ömür)
      Sabit bir "±10 gün" sınırı YOKTUR; uzak bir neden de bağlanabilir, ama bunun için
      kaynak ya da hikâye gibi daha güçlü bir kanıt gerekir.

EN GÜVENİLİR YOL
    Bir yolun güveni, kenar güvenlerinin ÇARPIMIDIR (zincirin her halkası tutmalı).
    Çarpımı en büyüklemek, logaritma ile toplamı en küçüklemeye dönüşür:
          maliyet(kenar) = −ln(güven),   maliyet(yol) = Σ −ln(güven)
    Böylece problem, navigasyondaki "en kısa yol" problemine dönüşür.

KARAR
    En iyi yolun güvenine göre: ≥ 0.50 güçlü, 0.20–0.50 orta, < 0.20 zayıf açıklama.
    Ayrıca bu büyüklükte bir hareketin şans eseri olma olasılığı da raporlanır
    (normal dağılımda P(|Z| ≥ z)). Açıklama zayıf ve bu olasılık %1'den büyükse
    "gürültü ihtimali göz ardı edilemez" uyarısı eklenir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

TIER_CONFIDENCE = {1: 0.90, 2: 0.80, 3: 0.40}
CONFIDENCE_CAP = 0.95
PROXIMITY_BASE = 0.25  # yalnızca zaman yakınlığına dayanan bağlantının taban güveni
PROXIMITY_HALF_LIFE_DAYS = 7.0
MAX_PATH_EDGES = 6
STRONG = 0.50
MODERATE = 0.20


@dataclass
class Node:
    node_id: str
    kind: str  # "hikâye" | "olay" | "hareket"
    date: str  # YYYY-MM-DD (hikâye için başlangıç tarihi)
    title: str
    meta: dict = field(default_factory=dict)


@dataclass
class Edge:
    source: str
    target: str
    confidence: float
    basis: str  # "kaynak" | "hikâye" | "zaman" | "piyasa"
    evidence: list[dict] = field(default_factory=list)

    @property
    def cost(self) -> float:
        return -math.log(self.confidence)


TIER3_ONLY_CAP = 0.40  # yalnızca kademe 3 kaynak varsa: kaç tane olursa olsun "doğrulanmış" sayılmaz


def combine_sources(tiers: list[int]) -> float:
    """Bağımsız kaynakların güvenini birleştir: en az birinin doğru olma olasılığı.

    Yalnızca kademe 3 (doğrulanmamış) kaynaklar varsa sonuç 0.40 ile sınırlanır:
    on blog aynı söylentiyi tekrarlasa da bir resmi kaynağın yerini tutmaz.
    """
    if not tiers:
        return 0.0
    miss = 1.0
    for t in tiers:
        miss *= 1 - TIER_CONFIDENCE.get(t, 0.3)
    result = min(1 - miss, CONFIDENCE_CAP)
    if min(tiers) >= 3:
        result = min(result, TIER3_ONLY_CAP)
    return result


def proximity_confidence(days: float, base: float = PROXIMITY_BASE, half_life: float = PROXIMITY_HALF_LIFE_DAYS) -> float:
    """Yalnızca zaman yakınlığına dayanan bağlantı: her yarı ömürde güven yarıya iner."""
    if days < 0:
        return 0.0
    return base * 0.5 ** (days / half_life)


def noise_probability(z: float) -> float:
    """Normal dağılımda |Z| ≥ |z| olasılığı (iki yönlü): hareketin şans eseri olma ihtimali."""
    return math.erfc(abs(z) / math.sqrt(2))


@dataclass
class Path:
    nodes: list[str]
    edges: list[Edge]

    @property
    def confidence(self) -> float:
        return math.prod(e.confidence for e in self.edges) if self.edges else 0.0

    @property
    def cost(self) -> float:
        return sum(e.cost for e in self.edges)


class CausalGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, Node] = {}
        self.edges: list[Edge] = []
        self._incoming: dict[str, list[Edge]] = {}

    def add_node(self, node: Node) -> None:
        self.nodes[node.node_id] = node
        self._incoming.setdefault(node.node_id, [])

    def add_edge(self, edge: Edge) -> None:
        if edge.source not in self.nodes or edge.target not in self.nodes:
            raise KeyError(f"Bilinmeyen düğüm: {edge.source} → {edge.target}")
        if not 0 < edge.confidence <= 1:
            raise ValueError("Güven 0 ile 1 arasında olmalı.")
        if self.nodes[edge.source].date > self.nodes[edge.target].date:
            raise ValueError(f"Neden sonuçtan sonra olamaz: {edge.source} → {edge.target}")
        # Aynı iki düğüm arasında birden fazla kanıt varsa birleştir
        for existing in self._incoming[edge.target]:
            if existing.source == edge.source:
                existing.confidence = min(1 - (1 - existing.confidence) * (1 - edge.confidence), CONFIDENCE_CAP)
                existing.evidence += edge.evidence
                if edge.basis not in existing.basis:
                    existing.basis += f"+{edge.basis}"
                return
        self.edges.append(edge)
        self._incoming[edge.target].append(edge)

    def routes_to(self, target: str, k: int = 3, max_edges: int = MAX_PATH_EDGES) -> list[Path]:
        """Hedefe varan en güvenilir k yolu döndürür (geriye doğru arama).

        Her yol bir başlangıç düğümünden (kendisine gelen kenarı olmayan: kök) hedefe gider.
        Kısmi yolların maliyeti, şimdiye kadar bulunan k. en iyi yoldan büyükse o dal budanır.
        """
        if target not in self.nodes:
            raise KeyError(target)
        best: list[Path] = []

        def bound() -> float:
            return best[-1].cost if len(best) >= k else math.inf

        def walk(node: str, chain_nodes: list[str], chain_edges: list[Edge], cost: float) -> None:
            incoming = self._incoming.get(node, [])
            if chain_edges and not incoming:  # köke ulaştık
                best.append(Path(list(reversed(chain_nodes)), list(reversed(chain_edges))))
                best.sort(key=lambda p: p.cost)
                del best[k:]
                return
            if len(chain_edges) >= max_edges:
                return
            for e in sorted(incoming, key=lambda e: e.cost):
                if e.source in chain_nodes:
                    continue
                new_cost = cost + e.cost
                if new_cost >= bound():
                    continue
                walk(e.source, chain_nodes + [e.source], chain_edges + [e], new_cost)

        walk(target, [target], [], 0.0)
        return best

    def explain(self, target: str, z: float | None = None, k: int = 3) -> dict:
        """Hedef hareket için kök neden, aktarım kanalı ve tetikleyiciyi açıklar."""
        routes = self.routes_to(target, k=k)
        noise = noise_probability(z) if z is not None else None
        out = {"target": target, "noise_probability": noise, "routes": []}
        for p in routes:
            chain = [self.nodes[n] for n in p.nodes]
            out["routes"].append({
                "confidence": round(p.confidence, 4),
                "root_cause": chain[0].title,
                "channel": [n.title for n in chain[1:-2]],
                "trigger": chain[-2].title if len(chain) >= 2 else None,
                "trigger_date": chain[-2].date if len(chain) >= 2 else None,
                "lead_days": _days_between(chain[-2].date, chain[-1].date) if len(chain) >= 2 else None,
                "nodes": p.nodes,
                "bases": [e.basis for e in p.edges],
            })
        best = routes[0].confidence if routes else 0.0
        if not routes:
            verdict = "Açıklama bulunamadı"
        elif best >= STRONG:
            verdict = "Güçlü açıklama"
        elif best >= MODERATE:
            verdict = "Orta güvenli açıklama"
        else:
            verdict = "Zayıf açıklama"
        if best < MODERATE and noise is not None and noise >= 0.01:
            verdict += " · gürültü ihtimali göz ardı edilemez"
        out["verdict"] = verdict
        return out


def _days_between(a: str, b: str) -> int:
    from datetime import date

    return (date.fromisoformat(b) - date.fromisoformat(a)).days
