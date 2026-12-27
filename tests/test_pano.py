"""Vitrin testleri: sayı yazımı ve README ile data/ uyumu."""

import importlib.util

import pytest

from quant.config import ROOT_DIR
from quant.pano import data


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT_DIR / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("value, digits, sign, expected", [
    (28003.51, 2, False, "28.003,51"), (-0.876, 2, True, "−0,88"), (0.51, 2, True, "+0,51"), (-0.001, 2, True, "0,00"),
])
def test_tr_number(value, digits, sign, expected):
    assert data.tr_number(value, digits, sign) == expected


def test_tr_pct_puts_sign_before_percent():
    assert data.tr_pct(-30.537, sign=True) == "−%30,5"
    assert data.tr_pct(39.013, sign=True) == "+%39,0"
    assert data.tr_pct(68.3) == "%68,3"


def test_audited_cases_are_a_subset_of_labelled_cases():
    s = data.cause_scores()
    assert s["top2_audited"][1] < s["top2"][1]
    assert s["route1"][0] <= s["top2"][0]


def test_frozen_forecasts_verify_and_cover_three_forecasters():
    frozen = data.frozen_forecasts()
    assert len(frozen) == 9
    assert {f["who"] for f in frozen} == {"v0", "v1", "Mert"}


def test_readme_tables_match_data():
    text = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    assert _script("build_readme").render(text) == text, "README eski: scripts/build_readme.py çalıştır."


def test_site_builds_with_working_links_and_no_unfilled_values(tmp_path):
    import re

    from quant.pano.site import PAGES, build_site

    pages = build_site(tmp_path)
    assert [p.name for p in pages] == [f for f, _ in PAGES]
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert not re.search(r"\bnan\b|\bNone\b|NaN", re.sub(r"<[^>]+>", " ", html)), page.name
        for target in re.findall(r'(?:href|src)="([^"#:]+)"', html):
            assert (tmp_path / target).exists(), f"{page.name} → {target}"


def test_note_html_nests_lists_and_escapes():
    from quant.pano.site import note_html

    html = note_html("**Başlık**\n- bir\n  devamı\n- iki\n  - alt <b>")
    assert html == "<p><strong>Başlık</strong></p><ul><li>bir devamı</li><li>iki<ul><li>alt &lt;b&gt;</li></ul></li></ul>"


def test_qr_image_matches_site_address_and_prints_at_least_3_cm():
    import matplotlib.image as mpimg

    from quant.config import FIGURE_DIR

    qr = _script("build_qr")
    img = mpimg.imread(FIGURE_DIR / "qr_pano.png")
    img = img if img.ndim == 2 else img[..., 0]
    code = img[::qr.SCALE, ::qr.SCALE][qr.BORDER:-qr.BORDER, qr.BORDER:-qr.BORDER]
    assert (code < 0.5).astype(int).tolist() == [list(row) for row in qr.make_qr().matrix]
    assert code.shape[0] * qr.SCALE / qr.DPI * 2.54 >= 3


@pytest.mark.parametrize("z, label", [
    (0.0, "Normal"), (-0.88, "Normal"), (1.0, "Dikkat"), (-1.99, "Dikkat"), (2.0, "Sıra dışı"), (-2.5, "Şok"), (5.15, "Şok"),
])
def test_z_label_uses_absolute_value_and_lower_bound(z, label):
    from quant.pano.plain import z_level

    assert z_level(z, shock=True)["etiket"] == label


@pytest.mark.parametrize("z, label", [(-0.88, "Normal"), (1.5, "Dikkat"), (2.0, "Sıra dışı"), (-2.5, "Sıra dışı"), (4.0, "Sıra dışı")])
def test_cumulative_z_is_never_called_a_shock(z, label):
    from quant.pano.plain import z_level

    assert z_level(z)["etiket"] == label


def _marked(html):
    import re

    from quant.pano.plain import mark_terms, texts

    terms = [e["terim"] for e in texts()["sozluk"]]
    return [(terms[int(n)].split(" ")[0], word) for n, word in re.findall(r'popovertarget="terim-(\d+)">([^<]+)<', mark_terms(html))]


@pytest.mark.parametrize("html, expected", [
    ("<p>Bir şok, sonra başka şoklar.</p>", [("Şok", "şok")]),  # yalnızca ilk geçtiği yer
    ("<h2>Şok</h2><p>ŞOKLAR arttı</p>", [("Şok", "ŞOKLAR")]),  # başlık atlanır, büyük harf bulunur
    ("<p>kar zarar kırk, SEC 8-K, K</p>", []),  # tek harfli anahtarlar sözcük içinde eşleşmez
    ("<p>k = 1, z +2</p>", [("Kalibrasyon", "k"), ("z", "z")]),
    ('<p><span class="formul">r = 1</span></p>', []),  # formüldeki r getiridir
    ("<p>siber güvenlik ve güvenilir kaynak reddetti</p>", []),
    ("<p>±1σ sınırı, sonra 2,5σ</p>", [("Bant", "±1σ"), ("σ", "σ")]),
])
def test_glossary_marks_only_real_terms(html, expected):
    assert sorted(_marked(html)) == sorted(expected)


def test_marking_terms_does_not_change_visible_text():
    import re

    from quant.pano.plain import mark_terms
    from quant.pano.site import BUILDERS

    for build in BUILDERS:
        body = build()[1]
        marked = mark_terms(body).split('<div popover')[0]
        assert re.sub(r"<[^>]+>", "", marked) == re.sub(r"<[^>]+>", "", body)


def test_every_figure_has_its_explanation_right_above():
    import re

    from quant.pano.plain import explain
    from quant.pano.site import BUILDERS, FIGURES

    html = "".join(build()[1] for build in BUILDERS)
    for name in FIGURES:
        assert re.search(re.escape(explain(name)) + rf'<figure><img src="img/{re.escape(name)}"', html), name
    for key in ("karne", "kalibrasyon_tablosu", "sok_gunlugu"):
        assert html.count(explain(key)) == 1


def test_home_starts_with_sixty_seconds():
    from quant.pano.plain import sixty_seconds
    from quant.pano.site import page_index

    assert page_index()[1].strip().startswith(sixty_seconds())
    assert sixty_seconds().count("<li>") == 4


def test_shock_story_comes_before_the_score_and_matches_the_case():
    from quant.pano.data import shock_log, tr_number
    from quant.pano.plain import shock_story
    from quant.pano.site import page_shocks

    html = page_shocks()[1]
    assert html.index(shock_story()) < html.index("Makine ne kadar doğru buldu?")
    case = next(e for e in shock_log() if e["date"] == "2026-10-30")
    for number in (tr_number(abs(case["move_pct"])), tr_number(case["z"]), tr_number(case["confidence"])):
        assert number in shock_story()
