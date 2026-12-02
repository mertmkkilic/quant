"""Gazeteci ajanı testleri: API çağrılmadan, sahte istemciyle."""

import json
from datetime import date
from types import SimpleNamespace

import pytest

from quant.agents import gazeteci as gz
from quant.agents.validate import confidence_from_sources, validate_daily

RUN = date(2026, 12, 1)


def _event(eid="EVT-20261201-test", d="2026-12-01", sources=None, **kw):
    return {"event_id": eid, "date": d, "title": "t", "planned": False,
            "sources": sources if sources is not None else [{"url": "u", "publisher": "Reuters", "tier": 2,
                                                              "published": "2026-12-01"}], **kw}


def test_confidence_rule_is_decided_by_code():
    assert confidence_from_sources([{"url": "a", "tier": 1}]) == "high"
    assert confidence_from_sources([{"url": "a", "tier": 2, "publisher": "Reuters"},
                                    {"url": "b", "tier": 2, "publisher": "AP"}]) == "high"
    assert confidence_from_sources([{"url": "a", "tier": 2, "publisher": "Reuters"},
                                    {"url": "b", "tier": 2, "publisher": "reuters"}]) == "medium"
    assert confidence_from_sources([{"url": "a", "tier": 3}] * 5) == "low"


def test_validator_overrides_model_confidence_and_keeps_valid_event():
    clean, issues = validate_daily({"events": [_event(confidence="high")]}, RUN, {})
    assert clean["events"][0]["confidence"] == "medium"
    assert any("kurala göre düzeltildi" in i for i in issues)


@pytest.mark.parametrize(
    "event, reason",
    [
        (_event(eid="EVT-20261130-x"), "uyuşmuyor"),  # kimlik tarihi ≠ olay tarihi
        (_event(eid="EVT-20261205-x", d="2026-12-05"), "gelecekte"),
        (_event(eid="EVT-20261101-x", d="2026-11-01"), "eski"),
        (_event(sources=[{"url": "u", "tier": 2, "published": "2025-12-01"}]), "geçerli kaynak kalmadı"),
    ],
)
def test_validator_drops_bad_events(event, reason):
    clean, issues = validate_daily({"events": [event]}, RUN, {})
    assert clean["events"] == []
    assert any(reason in i for i in issues)


def test_old_year_source_is_removed_but_event_survives_with_other_source():
    ev = _event(sources=[{"url": "old", "tier": 2, "published": "2025-11-20"},
                         {"url": "new", "tier": 1, "published": "2026-12-01"}])
    clean, _ = validate_daily({"events": [ev]}, RUN, {})
    assert [s["url"] for s in clean["events"][0]["sources"]] == ["new"]
    assert clean["events"][0]["confidence"] == "high"


def test_links_must_point_forward_in_time_and_to_known_events():
    known = {"EVT-20261120-old": "2026-11-20"}
    payload = {"events": [_event()], "event_links": [
        {"from_event_id": "EVT-20261120-old", "to_event_id": "EVT-20261201-test", "relation": "neden_oldu",
         "source_url": "u", "tier": 2},
        {"from_event_id": "EVT-20261201-test", "to_event_id": "EVT-20261120-old", "relation": "neden_oldu",
         "source_url": "u", "tier": 2},
        {"from_event_id": "EVT-x", "to_event_id": "EVT-20261201-test", "relation": "neden_oldu",
         "source_url": "u", "tier": 2},
    ]}
    clean, issues = validate_daily(payload, RUN, known)
    assert len(clean["event_links"]) == 1
    assert sum("atlandı" in i for i in issues) == 2


def test_extract_json_from_fenced_block():
    text = 'Önce açıklama.\n```json\n{"date": "2026-12-01", "events": []}\n```\nSon.'
    assert gz.extract_json(text) == {"date": "2026-12-01", "events": []}


def test_cost_estimate():
    usage = {"input_tokens": 100_000, "output_tokens": 10_000, "web_search_requests": 12}
    assert gz.estimate_cost(usage) == pytest.approx(0.2 + 0.1 + 0.12)


class _FakeClient:
    """İlk cevapta 'pause_turn', ikincisinde sonuç döndüren sahte API istemcisi."""

    def __init__(self):
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(input_tokens=1000, output_tokens=100, cache_creation_input_tokens=0,
                                cache_read_input_tokens=0,
                                server_tool_use=SimpleNamespace(web_search_requests=2, web_fetch_requests=1))
        if len(self.calls) == 1:
            return SimpleNamespace(stop_reason="pause_turn", usage=usage,
                                   content=[SimpleNamespace(type="text", text="aranıyor")])
        payload = json.dumps({"date": "2026-12-01", "events": [_event()]})
        return SimpleNamespace(stop_reason="end_turn", usage=usage,
                               content=[SimpleNamespace(type="text", text=f"```json\n{payload}\n```")])


def test_run_continues_after_pause_turn_and_sums_usage():
    client = _FakeClient()
    result = gz.run(client, RUN, {"BRENT": -1.0, "NAS100": 1.7, "XAUUSD": -1.0}, [], [])
    assert len(client.calls) == 2
    assert client.calls[1]["messages"][-1]["role"] == "assistant"  # duraklayan cevap geri gönderildi
    assert result.usage["web_search_requests"] == 4
    assert result.payload["events"][0]["event_id"] == "EVT-20261201-test"


def test_budget_guard_reads_only_this_month(tmp_path):
    ledger = tmp_path / "costs.csv"
    ledger.write_text("run_at_utc,day,agent,model,input_tokens,output_tokens,web_search_requests,"
                      "web_fetch_requests,cost_usd\n2026-11-30T01:00:00Z,x,G,m,0,0,0,0,9.0\n"
                      "2026-12-01T01:00:00Z,x,G,m,0,0,0,0,0.5\n2026-12-02T01:00:00Z,x,G,m,0,0,0,0,0.25\n")
    assert gz.month_spend(ledger, date(2026, 12, 2)) == pytest.approx(0.75)


def test_event_links_create_multi_hop_channel(tmp_path):
    from quant.causal.build import build_graph

    daily = {
        "new_stories": [{"story_id": "STORY-war", "title": "Savaş", "start_date": "2026-03-01"}],
        "events": [
            {"event_id": "EVT-20261110-oil", "date": "2026-11-10", "title": "Petrol sıçradı", "category": "emtia_arz",
             "story_id": "STORY-war", "sources": [{"url": "a", "tier": 2}], "confidence": "medium"},
            {"event_id": "EVT-20261118-fed", "date": "2026-11-18", "title": "Fed şahin", "category": "merkez_bankasi",
             "sources": [{"url": "b", "tier": 1}], "confidence": "high", "market_moves_reported": {"XAUUSD": "-3%"}},
        ],
        "event_links": [{"from_event_id": "EVT-20261110-oil", "to_event_id": "EVT-20261118-fed",
                         "relation": "beklentisini_olusturdu", "source_url": "c", "tier": 2}],
        "causal_claims": [],
    }
    (tmp_path / "d.json").write_text(json.dumps(daily))
    ep = [{"episode_id": "M", "instrument": "XAUUSD", "layer": "şok", "start": "2026-11-18", "end": "2026-11-18",
           "peak_date": "2026-11-18", "peak_z": -3.0, "peak_move_pct": -3.0}]
    g = build_graph(None, [tmp_path / "d.json"], ep)
    top = g.explain("M")["routes"][0]
    assert top["root_cause"] == "Savaş"
    assert top["channel"] == ["Petrol sıçradı"]
    assert top["trigger"] == "Fed şahin"
