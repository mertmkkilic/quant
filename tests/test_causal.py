"""Nedensellik navigasyonu testleri."""

import math

import pytest

from quant.causal.graph import (
    CausalGraph,
    Edge,
    Node,
    combine_sources,
    noise_probability,
    proximity_confidence,
)


def _toy_graph() -> CausalGraph:
    """İran savaşı örneği: iki ayrı kanaldan Brent'e ve altına ulaşan yollar."""
    g = CausalGraph()
    for n in [
        Node("S-iran", "hikâye", "2026-03-01", "İran savaşı"),
        Node("S-fed", "hikâye", "2026-04-01", "Fed faiz artırım döngüsü"),
        Node("E-oilspike", "olay", "2026-10-25", "Hürmüz riski: petrol 6 ayın zirvesinde"),
        Node("E-cpi", "olay", "2026-11-10", "Yüksek enflasyon verisi"),
        Node("E-qatar", "olay", "2026-11-02", "Katar arabuluculuğu, barış umudu"),
        Node("E-rumor", "olay", "2026-11-01", "Doğrulanmamış söylenti"),
        Node("M-brent", "hareket", "2026-11-02", "Brent −%10.9"),
        Node("M-gold", "hareket", "2026-11-12", "Altın −%3"),
    ]:
        g.add_node(n)
    g.add_edge(Edge("S-iran", "E-qatar", 0.9, "hikâye"))
    g.add_edge(Edge("E-qatar", "M-brent", combine_sources([2, 2]), "kaynak"))
    g.add_edge(Edge("E-rumor", "M-brent", proximity_confidence(1), "zaman"))
    g.add_edge(Edge("S-iran", "E-oilspike", 0.9, "hikâye"))
    g.add_edge(Edge("E-oilspike", "E-cpi", 0.6, "kaynak"))
    g.add_edge(Edge("S-fed", "E-cpi", 0.5, "hikâye"))
    g.add_edge(Edge("E-cpi", "M-gold", 0.8, "kaynak"))
    return g


def test_combine_sources_is_at_least_one_true_probability():
    assert combine_sources([2]) == pytest.approx(0.8)
    assert combine_sources([2, 2]) == pytest.approx(0.95)  # 0.96 → tavan 0.95
    assert combine_sources([3, 3]) == pytest.approx(0.40)  # yalnızca kademe 3: tavan 0.40
    assert combine_sources([3] * 10) == pytest.approx(0.40)
    assert combine_sources([2, 3]) == pytest.approx(1 - 0.2 * 0.6)


def test_proximity_decays_smoothly_without_hard_cutoff():
    assert proximity_confidence(0) == pytest.approx(0.25)
    assert proximity_confidence(7) == pytest.approx(0.125)
    assert proximity_confidence(70) > 0  # sert bir sınır yok
    assert proximity_confidence(-1) == 0  # gelecekteki olay neden olamaz


def test_noise_probability_matches_normal_table():
    assert noise_probability(1.96) == pytest.approx(0.05, abs=1e-3)
    assert noise_probability(-2.5) == pytest.approx(0.0124, abs=1e-3)


def test_cause_cannot_come_after_effect():
    g = CausalGraph()
    g.add_node(Node("A", "olay", "2026-11-05", "a"))
    g.add_node(Node("B", "hareket", "2026-11-02", "b"))
    with pytest.raises(ValueError):
        g.add_edge(Edge("A", "B", 0.8, "kaynak"))


def test_best_route_prefers_sourced_chain_over_rumor():
    g = _toy_graph()
    routes = g.routes_to("M-brent", k=3)
    assert routes[0].nodes == ["S-iran", "E-qatar", "M-brent"]
    assert routes[0].confidence == pytest.approx(0.9 * 0.95)
    assert routes[-1].nodes == ["E-rumor", "M-brent"]


def test_cost_is_minus_log_of_product():
    g = _toy_graph()
    best = g.routes_to("M-brent")[0]
    assert best.cost == pytest.approx(-math.log(best.confidence))


def test_explain_finds_root_channel_and_trigger_across_markets():
    g = _toy_graph()
    result = g.explain("M-gold", z=-3.1)
    top = result["routes"][0]
    assert top["root_cause"] == "İran savaşı"
    assert top["channel"] == ["Hürmüz riski: petrol 6 ayın zirvesinde"]
    assert top["trigger"] == "Yüksek enflasyon verisi" and top["lead_days"] == 2
    assert top["confidence"] == pytest.approx(0.9 * 0.6 * 0.8)
    alternatives = [r["root_cause"] for r in result["routes"]]
    assert "Fed faiz artırım döngüsü" in alternatives
    assert result["verdict"] == "Orta güvenli açıklama"  # 0.43: üç halkalı zincir zayıflar


def test_weak_explanation_flags_noise_possibility():
    g = CausalGraph()
    g.add_node(Node("E", "olay", "2026-10-01", "Uzak ve zayıf olay"))
    g.add_node(Node("M", "hareket", "2026-11-01", "Küçük hareket"))
    g.add_edge(Edge("E", "M", proximity_confidence(31), "zaman"))
    assert g.explain("M", z=2.3)["verdict"] == "Zayıf açıklama · gürültü ihtimali göz ardı edilemez"
    assert g.explain("M", z=4.5)["verdict"] == "Zayıf açıklama"
    assert g.explain("M")["noise_probability"] is None


def test_duplicate_evidence_merges_into_one_stronger_edge():
    g = CausalGraph()
    g.add_node(Node("A", "olay", "2026-11-01", "a"))
    g.add_node(Node("B", "hareket", "2026-11-02", "b"))
    g.add_edge(Edge("A", "B", 0.8, "kaynak", [{"url": "x"}]))
    g.add_edge(Edge("A", "B", 0.4, "zaman"))
    assert len(g.edges) == 1
    assert g.edges[0].confidence == pytest.approx(1 - 0.2 * 0.6)
    assert g.edges[0].basis == "kaynak+zaman"


def test_build_graph_from_journalist_files(tmp_path):
    import json

    from quant.causal.build import build_graph

    stories = {"stories": [{
        "story_id": "STORY-iran-war", "title": "İran savaşı", "start_date": "2026-03-01",
        "milestones": [{"event_id": "EVT-20261102-qatar", "date": "2026-11-02", "title": "Katar arabuluculuğu",
                        "confidence": "high", "sources": [{"url": "u", "tier": 2}],
                        "market_moves_reported": {"BRENT": "-7%"}}],
        "causal_claims": [{"cause_event_id": "EVT-20261102-qatar", "effect_instrument": "BRENT",
                           "effect_date": "2026-11-02", "tier": 2, "source_url": "u2", "effect": "Brent düştü"}],
    }]}
    events = {"events": [{"event_id": "EVT-20261030-noise", "date": "2026-10-30", "title": "Alakasız olay",
                          "story_hint": "other", "sources": [{"url": "x", "tier": 3}],
                          "market_moves_reported": {"BRENT": "+1%"}}], "causal_claims": []}
    (tmp_path / "stories.json").write_text(json.dumps(stories))
    (tmp_path / "events.json").write_text(json.dumps(events))
    episodes = [{"episode_id": "BRENT-SOK-20261102", "instrument": "BRENT", "layer": "şok", "start": "2026-11-02",
                 "end": "2026-11-06", "peak_date": "2026-11-02", "peak_z": -4.1, "peak_move_pct": -10.9}]
    g = build_graph(tmp_path / "stories.json", [tmp_path / "events.json"], episodes)
    res = g.explain("BRENT-SOK-20261102", z=-4.1)
    top = res["routes"][0]
    assert top["root_cause"] == "İran savaşı" and top["trigger"] == "Katar arabuluculuğu"
    assert "kaynak+piyasa" in top["bases"] or "piyasa+kaynak" in top["bases"]
    assert res["routes"][-1]["root_cause"] == "Alakasız olay"


def test_market_recap_events_cannot_explain_themselves(tmp_path):
    import json

    from quant.causal.build import build_graph

    events = {"events": [
        {"event_id": "EVT-recap", "date": "2026-11-20", "title": "Nasdaq çöktü", "category": "piyasa",
         "confidence": "high", "sources": [{"url": "a", "tier": 2}], "market_moves_reported": {"NAS100": "-5%"}},
        {"event_id": "EVT-sec", "date": "2026-11-20", "title": "SEC soruşturması", "category": "sirket",
         "confidence": "low", "sources": [{"url": "b", "tier": 3}], "market_moves_reported": {"NAS100": "-5%"}},
    ], "causal_claims": []}
    (tmp_path / "e.json").write_text(json.dumps(events))
    ep = [{"episode_id": "M", "instrument": "NAS100", "layer": "şok", "start": "2026-11-20", "end": "2026-11-20",
           "peak_date": "2026-11-20", "peak_z": -4.6, "peak_move_pct": -5.6}]
    g = build_graph(None, [tmp_path / "e.json"], ep)
    roots = [r["root_cause"] for r in g.explain("M", z=-4.6)["routes"]]
    assert roots == ["SEC soruşturması"]
    assert g.explain("M")["routes"][0]["confidence"] == pytest.approx(0.40 * 0.9)


def test_no_effect_text_is_not_market_evidence():
    from quant.causal.build import _reports_move

    for text in ("İlgisiz.", "Haberde yok", "Etkisi yok", "Etki bildirilmedi (haber seans sonuna doğru geldi)",
                 "Veriye özgü hareket bildirilmedi; faiz yükselişi altına baskı yaptı", "", None):
        assert not _reports_move(text), text
    for text in ("-%3,25 (kapanış)", "+%3,33, 3.632,30; neden belirtilmedi", "Sert düştü.", "AVGO genel satışa karşı yükseldi."):
        assert _reports_move(text), text
