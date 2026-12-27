"""README.md içindeki tabloları data/ klasöründen yeniler. İşaretlerin (<!-- veri:ad -->) dışındaki metne dokunmaz.

Kullanım:
    uv run python scripts/build_readme.py
"""

from __future__ import annotations

import re
import sys

from quant.config import ROOT_DIR
from quant.pano.data import (
    TARGET_1S, TARGET_2S, band_status, cause_scores, coverage, frozen_forecasts, live_status, tr_date, tr_number, tr_pct,
)


def _table(head: list[str], rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in [head, ["---"] * len(head), *rows])


def findings() -> str:
    rows = []
    for c in coverage():
        rows.append([f"Geçmiş testi, {c['name']} ({c['quarters']} çeyrek)",
                     f"±1σ kapsama: ham {tr_pct(c['raw_1s'])}, kalibre {tr_pct(c['cal_1s'])} (hedef {tr_pct(TARGET_1S)}); "
                     f"±2σ: ham {tr_pct(c['raw_2s'])}, kalibre {tr_pct(c['cal_2s'])} (hedef {tr_pct(TARGET_2S)}); "
                     f"kalibre bant {tr_pct(c['narrower_pct'])} daha dar"])
    s = cause_scores()
    frac = {k: f"{a}/{b}" for k, (a, b) in s.items()}
    rows += [
        ["Parmak izi: nedeni kuralla tahmin", f"{frac['fingerprint']} doğru"],
        ["Navigasyon: doğru kök neden ilk iki rotada",
         f"Denetçi'nin incelediği vakalarda {frac['top2_audited']}; tüm etiketli vakalarda {frac['top2']}"],
        ["Navigasyon: doğru kök neden birinci rotada",
         f"Denetçi'nin incelediği vakalarda {frac['route1_audited']}; tüm etiketli vakalarda {frac['route1']}"],
    ]
    return _table(["Bulgu", "Sonuç"], rows)


def scorecard() -> str:
    live = live_status()
    rows = [[s["name"], f"{tr_number(s['close'])} ({tr_date(s['close_date'])})",
             tr_number(s["models"]["v0"]["z"], sign=True), tr_number(s["models"]["v1"]["z"], sign=True),
             band_status(s["models"]["v1"]), tr_pct(s["progress_pct"], sign=True), str(len(s["live_shocks"]))] for s in live]
    return _table(["Enstrüman", "Son kapanış", "v0 z", "v1 z", "v1 bandı", "Mert: hedefe ilerleme", "Şok"], rows)


def hashes() -> str:
    return _table(["Enstrüman", "Tahminci", "Dosya", "SHA-256"],
                  [[f["name"], f["who"], f"[`{f['file'].rsplit('/', 1)[1]}`]({f['file']})", f"`{f['hash']}`"]
                   for f in frozen_forecasts()])


def render(text: str) -> str:
    for key, build in {"bulgular": findings, "karne": scorecard, "hash": hashes}.items():
        pattern = re.compile(rf"(<!-- veri:{key} -->\n).*?(<!-- /veri:{key} -->)", re.S)
        if len(pattern.findall(text)) != 1:
            raise ValueError(f"README'de veri:{key} işareti bir kez bulunmalı.")
        text = pattern.sub(lambda m: m[1] + build() + "\n" + m[2], text)
    return text


def main() -> int:
    path = ROOT_DIR / "README.md"
    path.write_text(render(path.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Güncellendi: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
