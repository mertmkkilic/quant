"""Parmak izi / navigasyon karnesi testleri."""

import json

from quant.causal.scorecard import build_table, label_date, match_episodes, summarize
from quant.config import DATA_DIR, LABEL_DIR


def _ep(code, day, direction="aşağı", key=None):
    return {"episode_id": f"{code}-SOK-{day.replace('-', '')}", "instrument": code, "layer": "şok", "peak_date": day,
            "peak_z": -3.0, "peak_move_pct": -5.0, "direction": direction,
            "fingerprint": {"verdict": "x", "matches": [{"key": key}] if key else []}}


def _nav(ep, *stories):
    return {"target": ep["episode_id"], "routes": [
        {"confidence": 0.5, "root_cause": s, "trigger": "uzun tetikl…", "nodes": [s, ep["episode_id"]]} for s in stories]}


def _label(code, day, key="k"):
    return {"episode_id": f"{code}-SOK-{day.replace('-', '')}", "verified_key": key}


def test_exact_day_wins_and_near_match_needs_same_direction():
    eps = [_ep("BRENT", "2026-11-04"), _ep("NAS100", "2026-11-05"), _ep("NAS100", "2026-11-09", "yukarı")]
    t = [("BRENT", "2026-11-02", "aşağı"), ("NAS100", "2026-11-05", "aşağı"), ("NAS100", "2026-11-08", "aşağı"),
         ("XAUUSD", "2026-11-04", "aşağı")]
    got = match_episodes(t, eps)
    assert [how for _, how in got] == ["yakın tarih", "aynı gün", "şok değil", "şok değil"]
    assert got[0][0]["peak_date"] == "2026-11-04"
    assert match_episodes([("BRENT", "2026-10-31", "aşağı")], eps)[0][0] is None  # 4 gün: fazla uzak


def test_scoring_rules_and_unlabelled_shocks_do_not_count():
    a, b, new = _ep("BRENT", "2026-11-02", key="k"), _ep("NAS100", "2026-11-05", key="baska"), _ep("NAS100", "2026-12-10")
    roots = [{"instrument": "BRENT", "date": "2026-11-02", "accepted": ["S1"]},
             {"instrument": "NAS100", "date": "2026-11-05", "accepted": ["S2"]}]
    audits = [{"episode_id": "BRENT-SOK-20261102", "claimed_root": "S1", "claimed_trigger": "uzun tetikleyici", "verdict": "ONAY"}]
    t = build_table([_label("BRENT", "2026-11-02"), _label("NAS100", "2026-11-05")], roots, audits, [a, b, new],
                    [_nav(a, "S1", "S9"), _nav(b, "S9", "S2"), _nav(new, "S1")], {})
    assert t["parmak_izi_dogru"].tolist()[:2] == [True, False]
    assert t["rota1_dogru"].tolist()[:2] == [True, False]
    assert t["ilk2_dogru"].tolist()[:2] == [True, True]
    assert t["denetci_rota1"].tolist()[:2] == ["ONAY", "denetlenmedi"]
    assert t["eslesme"].iloc[2] == "etiket yok"
    assert summarize(t)[["dogru", "vaka"]].values.tolist() == [[1, 2], [1, 2], [2, 2]]


def test_every_label_has_accepted_root_that_exists():
    labels = json.loads((LABEL_DIR / "replay_2026-08-31.json").read_text(encoding="utf-8"))["labels"]
    roots = json.loads((LABEL_DIR / "navigasyon_kokleri_2026-08-31.json").read_text(encoding="utf-8"))["roots"]
    stories = {s["story_id"] for s in json.loads((DATA_DIR / "events/stories_2026.json").read_text(encoding="utf-8"))["stories"]}
    assert {label_date(lb) for lb in labels} == {(r["instrument"], r["date"]) for r in roots}
    assert all(s in stories for r in roots for s in r["accepted"])
