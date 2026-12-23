"""Canlı dönem etiket dosyasının bütünlüğü."""

import json

from quant.config import DATA_DIR, LABEL_DIR


def test_live_labels_are_complete_and_precursor_links_to_archive():
    data = json.loads((LABEL_DIR / "canli_2026-12.json").read_text(encoding="utf-8"))
    episodes = json.loads((DATA_DIR / "replay/2026-08-31/episodes.json").read_text(encoding="utf-8"))["episodes"]
    z = {e["episode_id"]: e["peak_z"] for e in episodes}
    for lb in data["labels"]:
        assert all(lb[k].strip() for k in ("mert_neden", "mert_guven", "mert_kaynak", "analist_notu"))
        assert isinstance(lb["kor_etiket"], bool)
        assert z[lb["episode_id"]] == lb["z_replay"]
    pre = data["oncul_olay"]
    events = json.loads((DATA_DIR / f"events/daily/{pre['hareket_tarihi']}.json").read_text(encoding="utf-8"))["events"]
    linked = next(e for e in events if e["event_id"] == pre["bagli_olay"])
    assert linked["story_id"] == pre["hikaye"] and pre["oncul_tarihi"] < linked["date"]
    nov30 = next(lb for lb in data["labels"] if lb["date"] == pre["oncul_tarihi"])
    assert pre["mert_neden"] == nov30["mert_neden"]
