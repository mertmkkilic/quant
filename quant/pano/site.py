"""Canlı pano: data/ klasöründen statik HTML sayfaları üretir (çerçeve ve dış istek yok; tek betik sozluk.js)."""

from __future__ import annotations

import re
import shutil
import struct
from html import escape
from pathlib import Path

import pandas as pd

from quant.config import (
    DAMPING_GRID, EWMA_LAMBDA, FIGURE_DIR, SHOCK_WINDOWS, SHOCK_Z, TABLE_DIR, TRAIN_DAYS, VALIDATION_ORIGINS,
)
from quant.pano.data import (
    REPLAY_ANCHOR, REPO_URL, SITE_URL, TARGET_1S, TARGET_2S, band_status, cause_scores, coverage, frozen_forecasts,
    live_status, shock_log, tr_date, tr_number, tr_pct,
)
from quant.pano.plain import explain, glossary_list, mark_terms, shock_story, sixty_seconds, z_badge, z_sentences

PAGES = (("index.html", "Ana sayfa"), ("tahmin.html", "Tahmin ve bant"), ("sok-gunlugu.html", "Şok günlüğü"),
         ("gecmis-testi.html", "Geçmiş testi"), ("yontem.html", "Yöntem"),
         ("sozluk.html", "Sözlük"), ("hakkinda.html", "Hakkında"))
FIGURES = ("sekil_canli_BRENT.png", "sekil_canli_NAS100.png", "sekil_canli_XAUUSD.png",
           "sekil_01_kapsama.png", "sekil_02_oynaklik.png", "sekil_03_hata.png")
METHOD_TR = {"ham": "Ham (k = 1)", "ortanca": "Ortanca (kullanılan)", "yari_yol": "Yarı yol: (1 + ortanca) / 2",
             "kirpilmis": "Kırpılmış: k en az %95 kapsamaya yetecek kadar"}


# --- Küçük HTML parçaları ---

def table(head: list[str], rows: list[list[str]], numeric: set[int] = frozenset(), label: str = "Tablo") -> str:
    """Hücreler hazır HTML'dir; düz metni çağıran taraf escape eder. numeric: sağa yaslanan sütunlar."""
    def cell(tag, i, v):
        return f'<{tag}{" class=s" if i in numeric else ""}{" scope=col" if tag == "th" else ""}>{v}</{tag}>'
    top = "".join(cell("th", i, h) for i, h in enumerate(head))
    body = "".join("<tr>" + "".join(cell("td", i, v) for i, v in enumerate(r)) + "</tr>" for r in rows)
    return (f'<div class="kaydir" role="region" aria-label="{escape(label)}" tabindex="0"><table><thead><tr>{top}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def figure(name: str, alt: str, caption: str) -> str:
    # Genişlik ve yükseklik PNG başlığından: tarayıcı yeri baştan ayırır, sayfa yüklenirken kaymaz
    width, height = struct.unpack(">II", (FIGURE_DIR / name).read_bytes()[16:24])
    return explain(name) + f'<figure><img src="img/{name}" alt="{escape(alt)}" width="{width}" height="{height}" loading="lazy"><figcaption>{caption}</figcaption></figure>'


def _inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text, quote=False))
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def note_html(text: str) -> str:
    """Analist notundaki sade markdown (kalın, kod, iki düzeyli liste) → HTML. Metin değiştirilmez."""
    items: list[list] = []  # [düzey, metin]; düzey -1: paragraf
    for line in text.split("\n"):
        bullet = re.match(r"^(\s*)- (.*)", line)
        if bullet:
            items.append([1 if bullet[1] else 0, bullet[2]])
        elif items and items[-1][0] >= 0:
            items[-1][1] += " " + line.strip()
        else:
            items.append([-1, line.strip()])
    html, depth = "", -1
    for level, content in items:
        while depth > level:
            html += "</li></ul>"
            depth -= 1
        if level == -1:
            html += f"<p>{_inline(content)}</p>"
            continue
        if depth == level:
            html += "</li>"
        while depth < level:
            html += "<ul>"
            depth += 1
        html += f"<li>{_inline(content)}"
    return html + "</li></ul>" * (depth + 1)


def links_html(sources: str) -> str:
    urls = [u.strip() for u in sources.split(";") if u.strip().startswith("https://")]
    return ", ".join(f'<a href="{escape(u)}" rel="noopener nofollow">{escape(u.split("/")[2].removeprefix("www."))}</a>' for u in urls)


def ruler(models: dict) -> str:
    """z cetveli: ±1σ ve ±2σ bantları üzerinde v0 ve v1'in yeri. Cetvel ±3σ'da biter, taşan işaret kenarda durur."""
    def x(z):
        return 300 + 90 * max(-3.0, min(3.0, z))
    z0, z1 = models["v0"]["z"], models["v1"]["z"]
    ticks = "".join(f'<text x="{x(t)}" y="68" text-anchor="middle">{"0" if t == 0 else tr_number(t, 0, True) + "σ"}</text>'
                    for t in (-2, -1, 0, 1, 2))
    label = f"v0 sapması {tr_number(z0, sign=True)}, v1 sapması {tr_number(z1, sign=True)} standart sapma"
    return (f'<svg class="cetvel" viewBox="0 0 600 76" role="img" aria-label="{label}">'
            f'<rect x="{x(-2)}" y="18" width="360" height="32" fill="#DDE3EB"/><rect x="{x(-1)}" y="18" width="180" height="32" fill="#B7C4D6"/>'
            f'<line x1="30" x2="570" y1="34" y2="34" stroke="#8A94A3"/><line x1="300" x2="300" y1="18" y2="50" stroke="#FFFFFF" stroke-width="2"/>'
            f'<circle cx="{x(z0):.1f}" cy="34" r="10" fill="#FFFFFF" stroke="#2B2B2B" stroke-width="2.5"/>'
            f'<circle cx="{x(z1):.1f}" cy="34" r="6" fill="#1F3A5F"/>{ticks}</svg>')


# --- Sayfalar ---

def page_index() -> tuple[str, str]:
    live = live_status()
    latest = max(s["close_date"] for s in live)
    shocks = sum(len(s["live_shocks"]) for s in live)
    outside = [s["name"] for s in live if not all(m["outer"] for m in s["models"].values())]
    headline = "Üç enstrüman da tahmin bandının içinde" if not outside else f"Dış bandın dışında: {', '.join(outside)}"
    blocks = ""
    for s in live:
        last = s["live_shocks"][-1] if s["live_shocks"] else s["last_replay_shock"]
        where = "canlı takip" if s["live_shocks"] else "geriye dönük deneme"
        shock = (f'Son şok: {tr_date(last["peak_date"])}, {tr_pct(last["peak_move_pct"], 2, True)} ({where})' if last else "Kayıtlı şok yok")
        v0, v1 = s["models"]["v0"], s["models"]["v1"]
        blocks += (f'<section class="durum"><div><h3>{s["name"]}</h3><div class="fiyat">{tr_number(s["close"])}</div>'
                   f'<p class="not">{s["unit"]}, {tr_date(s["close_date"])} kapanışı</p></div><div>{ruler(s["models"])}'
                   f'<p>v0 {tr_number(v0["z"], sign=True)}σ {z_badge(v0["z"])} ({band_status(v0)}); '
                   f'v1 {tr_number(v1["z"], sign=True)}σ {z_badge(v1["z"])} ({band_status(v1)})</p>{z_sentences(s["models"])}'
                   f'<p class="not">{shock}</p></div></section>')
    rows = [[s["name"], tr_number(s["start"]), tr_number(s["close"]), tr_number(s["models"]["v0"]["end"]), tr_number(s["models"]["v1"]["end"]),
             f'{tr_number(s["target"], 0)} ({tr_number(s["low"], 0)}–{tr_number(s["high"], 0)})', tr_pct(s["progress_pct"], sign=True),
             "<br>".join(f'{v} {tr_number(m["z"], sign=True)} {z_badge(m["z"])}' for v, m in s["models"].items())] for s in live]
    versus = table(["Enstrüman", "Başlangıç", "Son kapanış", "Model v0", "Model v1", "Mert (%90 aralık)", "Mert’in hedefine ilerleme", "Modelden uzaklık (z)"],
                   rows, set(range(1, 8)), "Mert ve model tahminleri")
    s0 = live[0]
    shock_text = "hiç şok ölçülmedi" if shocks == 0 else f"{shocks} şok ölçüldü"
    return "Lise matematiğiyle küresel piyasa tahmini", f"""
{sixty_seconds()}
<h1>{headline}</h1>
<p class="giris">Quant, Brent petrol, Nasdaq-100 ve altın için lise matematiğiyle tahmin çizer, tahmini dondurur ve fiyat saptığında nedenini arar.
Son veri: {tr_date(latest)}. Canlı dönemdeki {s0["days"]} işlem gününde {shock_text}.</p>
{blocks}
<p class="not">Dolu nokta v1, halka v0 modelidir. Koyu alan ±1σ (iç bant), açık alan ±2σ (dış bant). Şok, 1 ya da 5 günlük hareketin beklenenden
{tr_number(SHOCK_Z, 1)}σ ya da daha fazla sapmasıdır.</p>
<section class="kutu"><h2>Mert ve Model</h2>
<p>31 Mart 2027 için dondurulmuş tahminler. İlerleme, başlangıçtan hedefe giden yolun alınan kısmıdır; eksi değer ters yönü gösterir. Kazanan çeyrek sonunda belli olur.</p>
{explain("karne")}
{versus}</section>
"""


def page_forecast() -> tuple[str, str]:
    figs = ""
    for s in live_status():
        v0, v1 = s["models"]["v0"], s["models"]["v1"]
        figs += (f'<h2>{s["name"]}</h2>' + figure(
            f'sekil_canli_{s["code"]}.png', f'{s["name"]}: v0 ve v1 tahminleri, bantlar, Mert’in hedefi ve gerçekleşen fiyat',
            f'{tr_date(s["close_date"])} kapanışı {tr_number(s["close"])} {s["unit"]}. Fiyat v0 yolundan {tr_pct(v0["deviation_pct"], 1, True)}, '
            f'v1 yolundan {tr_pct(v1["deviation_pct"], 1, True)} uzakta. Mert’in hedefi {tr_number(s["target"], 0)}.'))
    rows = [[f["name"], f["who"], f'<a href="{REPO_URL}/blob/main/{f["file"]}"><code>{f["hash"]}</code></a>'] for f in frozen_forecasts()]
    return "Tahmin ve bant", f"""
<h1>Tahmin ve bant</h1>
<p class="giris">Tahminler 27 Kasım 2026 kapanışından başlar ve 31 Mart 2027’de biter. Kesikli dikey çizgiden sonrası, tahmin dondurulduktan sonra gerçekleşen fiyattır.</p>
{figs}
<h2>Tahminler değişmedi mi?</h2>
<p>Her tahmin SHA-256 özetiyle kaydedildi ve 28 Kasım 2026’da GitHub’a gönderildi. Bu sayfa her üretildiğinde özetler yeniden hesaplanır; biri bile tutmazsa sayfa yayımlanmaz.</p>
{table(["Enstrüman", "Tahminci", "SHA-256"], rows, label="Dondurulmuş tahminlerin hash değerleri")}
"""


def _shock_article(e: dict) -> str:
    strength = "güçlü" if e["confidence"] >= 0.5 else "orta" if e["confidence"] >= 0.2 else "zayıf"
    same = e["trigger"] == e["route1"]
    rows = [("Makinenin 1. rotası", escape(e["route1"]) + ("" if same else f'<br><span class="not">Tetikleyici: {escape(e["trigger"])}</span>')
             + f'<br><span class="not">Güven {tr_number(e["confidence"])} ({strength} açıklama)</span>')]
    details, dec = "", e["december"]
    if dec:
        blind = "evet" if dec["kor_etiket"] else "hayır, makinenin sonucunu görmüştü"
        rows += [("Mert’in etiketi", f'{escape(dec["mert_neden"])}<br><span class="not">Mert’in güveni: {escape(dec["mert_guven"])}. '
                  f'Kör etiket: {blind}. Kaynak: {links_html(dec["mert_kaynak"])}</span>')]
        extra = f'<p>{_inline(dec["not"])}</p>' if dec.get("not") else ""
        details = f'<details><summary>Analist notu (yapay zekâ)</summary><div>{note_html(dec["analist_notu"])}{extra}</div></details>'
    elif e["verified"]:
        rows += [("Doğrulanmış etiket", escape(e["verified"]))]
        verdict = "doğru" if e["route1_correct"] else "yanlış"
        audit = "Denetçi bu rotayı incelemedi" if e["audit"] == "denetlenmedi" else f'Denetçi kararı: {e["audit"].replace("ŞÜPHELİ", "şüpheli").replace("ONAY", "onay").replace("RED", "ret")}'
        rows += [("Sonuç", f"1. rotanın kök nedeni {verdict}. {audit}.")]
        if e["label_date"] != e["date"]:
            rows += [("Eşleştirme", f'Etiket {tr_date(e["label_date"])} hareketi için verildi. Kontrat geçişi düzeltilince o gün eşiğin altında kaldı; etiket, aynı yöndeki en yakın şokla eşleştirildi.')]
    direction = "yukari" if e["move_pct"] > 0 else "asagi"
    body = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    return (f'<article class="sok"><header><h3>{tr_date(e["date"])}, {e["name"]}</h3><span class="hareket {direction}">{tr_pct(e["move_pct"], 2, True)}</span>'
            f'<span class="not">{e["window"]} günlük hareket</span>'
            f'<span class="not">z {tr_number(e["z"], sign=True)}</span>{z_badge(e["z"], shock=True)}</header><dl>{body}</dl>{details}</article>')


def page_shocks() -> tuple[str, str]:
    log, s = shock_log(), cause_scores()
    live = live_status()
    n_live = sum(len(x["live_shocks"]) for x in live)
    start = live[0]["start_date"]
    recent = [e for e in log if e["date"] > start]
    unscored = sum(e["route1_correct"] is None for e in log)
    cmp = pd.read_csv(TABLE_DIR / "tablo_sok_canli_replay.csv").iloc[0]
    rows = [["Parmak izi (sabit kurallar)", "{}/{}".format(*s["fingerprint"]), "–"],
            ["Navigasyon: doğru neden 1. rotada", "{}/{}".format(*s["route1"]), "{}/{}".format(*s["route1_audited"])],
            ["Navigasyon: doğru neden ilk iki rotada", "{}/{}".format(*s["top2"]), "{}/{}".format(*s["top2_audited"])]]
    return "Şok günlüğü", f"""
<h1>Şok günlüğü</h1>
<p class="giris">Fiyat beklenenden {tr_number(SHOCK_Z, 1)}σ ya da daha çok saptığında makine bir neden önerir. Öneri, insan etiketiyle karşılaştırılır.</p>
{shock_story()}
<h2>Makine ne kadar doğru buldu?</h2>
{table(["Yöntem", "Etiketli vakalar", "Denetçi’nin incelediği vakalar"], rows, {1, 2}, "Neden bulma karnesi")}
<p class="not">Vaka sayısı az olduğu için bu oranlar kesin bir başarı ölçüsü değildir. Listenin sonradan etiketlenen son {unscored} şoku bu oranlara katılmaz.</p>
<h2>Bu şoklar nereden geliyor?</h2>
<p>Liste, {tr_date(REPLAY_ANCHOR)} gününde tahmin yapılmış gibi kurulan geriye dönük denemeden gelir. Bu denemede {tr_date(start)} sonrasında {len(recent)} şok var; aynı günlerde canlı takipte {n_live}.
Farkın ana nedeni oynaklıktır: Nasdaq-100 için beklenen günlük σ canlı takipte {tr_pct(cmp["sigma_canli_yuzde"], 2)}, denemede {tr_pct(cmp["sigma_replay_yuzde"], 2)}.
Aynı hareket, daha sakin bir beklentiye göre daha büyük bir sürprizdir. 30 Kasım farklıdır: o şok 5 günlük hareketten gelir ve canlı takipte henüz 5 gün dolmamıştı.</p>
<h2>Vakalar</h2>
<p class="not">“Doğrulanmış etiket” Mert’in kaynak önerisi, haber taraması ve Denetçi ajanının incelemesiyle oluştu. “Mert’in etiketi” Mert’in birebir metnidir; analist notu onu değiştirmez.</p>
{explain("sok_gunlugu")}
{"".join(_shock_article(e) for e in log)}
"""


def page_backtest() -> tuple[str, str]:
    cov = coverage()
    rows = [[c["name"], tr_pct(c["raw_1s"]), tr_pct(c["cal_1s"]), tr_pct(c["raw_2s"]), tr_pct(c["cal_2s"]), tr_pct(c["narrower_pct"])] for c in cov]
    cal = pd.read_csv(TABLE_DIR / "tablo_kalibrasyon_duyarlilik.csv")
    cal = cal[cal["enstruman"] == "ORTALAMA"]
    cal_rows = [[METHOD_TR[r["yontem"]], tr_number(r["k_ortalama"]), tr_pct(r["kapsama_1s"]), tr_pct(r["kapsama_2s"]), tr_pct(r["genislik_1s_yuzde"])]
                for r in cal.to_dict("records")]
    err = [[c["name"], tr_pct(c["mae_v0"]), tr_pct(c["mae_v1"]), tr_pct(c["mae_flat"])] for c in cov]
    return "Geçmiş testi", f"""
<h1>Geçmiş testi</h1>
<p class="giris">2020–2026 arasında her çeyreğin başında model yalnızca o güne kadarki veriyle kuruldu, sonra gerçekleşen fiyatla karşılaştırıldı.</p>
<h2>Bant sözünü tutuyor mu?</h2>
<p>±1σ bandın günlerin {tr_pct(TARGET_1S)}’ünü, ±2σ bandın {tr_pct(TARGET_2S)}’ünü içermesi beklenir. Ham ve kalibre bant aynı {cov[0]["quarters"]} çeyrekte karşılaştırıldı.</p>
{table(["Enstrüman", "±1σ ham", "±1σ kalibre", "±2σ ham", "±2σ kalibre", "Bant daralması"], rows, set(range(1, 6)), "Kapsama oranları")}
{figure("sekil_01_kapsama.png", "Ham ve kalibre bantların kapsama oranları", "Kalibre bant daha dardır. Bedeli: Brent ve Nasdaq-100’de kapsama hedefin altında kalır.")}
<h2>Kalibrasyon seçimi sonucu ne kadar değiştiriyor?</h2>
<p>Üç enstrümanın ortalaması. Ortanca yöntemi korundu; diğerleri yalnızca duyarlılık analizidir, çünkü aynı veride en iyi görüneni seçmek aşırı uyum riski taşır.</p>
{explain("kalibrasyon_tablosu")}
{table(["Yöntem", "Ortalama k", "±1σ kapsama", "±2σ kapsama", "±1σ genişliği"], cal_rows, {1, 2, 3, 4}, "Kalibrasyon duyarlılığı")}
<h2>Piyasa oynaklığı doğru tahmin ediyor mu?</h2>
{figure("sekil_02_oynaklik.png", "Beklenen ve gerçekleşen oynaklık, çeyrek çeyrek", "Opsiyon piyasasının beklediği oynaklık ile sonradan gerçekleşen oynaklık.")}
<h2>Çeyrek sonu hatası</h2>
{table(["Enstrüman", "v0", "v1", "Trend yok"], err, {1, 2, 3}, "Çeyrek sonu ortalama mutlak hata")}
{figure("sekil_03_hata.png", "Çeyrek sonu ortalama mutlak hata", "Çeyrek sonunda ortalama mutlak hata. “Trend yok”, fiyatın yerinde sayacağını söyleyen en basit rakiptir.")}
"""


def page_method() -> tuple[str, str]:
    phi = ", ".join(tr_number(p, 2) for p in DAMPING_GRID)
    lam = tr_number(EWMA_LAMBDA)
    windows = " ve ".join(str(w) for w in SHOCK_WINDOWS)
    rows = [
        ("Log getiri", "r = ln(P<sub>t</sub> / P<sub>t−1</sub>)", "Logaritma", "Günlük değişim. Günler toplanabildiği için yüzde yerine kullanılır."),
        ("Standart sapma", "s = √( Σ(x<sub>i</sub> − x̄)² / (n − 1) )", "Yayılım ölçüleri", "Getirilerin ortalamadan tipik uzaklığı."),
        ("Ağırlıklı σ", f"σ² = {lam} · σ²<sub>dün</sub> + {tr_number(1 - EWMA_LAMBDA)} · r²<sub>dün</sub>", "Ağırlıklı ortalama", "Piyasanın beklediği oynaklık bulunamazsa kullanılır."),
        ("Doğrusal trend", "y = m·x + n", "Doğru denklemi", f"Eğim, son {TRAIN_DAYS} günün en küçük kareler doğrusundan gelir."),
        ("Üstel trend", "P = A·e<sup>k·x</sup>", "Üstel fonksiyon", "ln P üzerine doğru çizilerek bulunur."),
        ("Sönümlü trend", "φ + φ² + … + φ<sup>h</sup>", "Geometrik dizi", f"Eğim her gün φ ile küçülür. Adaylar: {phi}. En iyisi {VALIDATION_ORIGINS} geçmiş sınavla seçilir."),
        ("Tahmin bandı", "P(h) · e<sup>±zσ√h</sup>", "Karekök, üstel fonksiyon", "Belirsizlik zamanın kareköküyle büyür; bant koni biçimini alır."),
        ("Kümülatif sapma", "z = ln(gerçek / tahmin) / (σ√h)", "Standart puan", "Fiyatın tahmin yolundan kaç σ uzakta olduğu."),
        ("Şok", "z<sub>k</sub> = (r<sub>gerçek</sub> − r<sub>beklenen</sub>) / (σ√k)", "Standart puan", f"k = {windows} gün. |z| ≥ {tr_number(SHOCK_Z, 1)} ise şok."),
        ("Kalibrasyon", "k = σ<sub>gerçek</sub> / σ<sub>beklenen</sub>", "Oran, ortanca", "Yalnızca önceki çeyreklerin ortancası kullanılır; en az 4 çeyrek gerekir."),
        ("Kontrat geçişi", "r<sub>düzeltilmiş</sub> = β · r<sub>ikiz</sub>", "Doğrunun eğimi", "Brent kontratı değiştiği gün, getiri WTI petrolünden hesaplanır."),
        ("En güvenilir neden", "maliyet = Σ −ln(güven)", "Logaritma, çarpma kuralı", "Halkaların güveni çarpılır. Logaritma çarpımı toplama çevirir ve soru “en kısa yol” problemine dönüşür."),
        ("Korelasyon", "r = Σ(x<sub>i</sub>−x̄)(y<sub>i</sub>−ȳ) / √(Σ(x<sub>i</sub>−x̄)²·Σ(y<sub>i</sub>−ȳ)²)", "İki değişkenli veri", "İki piyasanın birlikte hareket edip etmediği."),
    ]
    body = [[f"<strong>{a}</strong>", f'<span class="formul">{b}</span>', c, d] for a, b, c, d in rows]
    return "Yöntem", f"""
<h1>Yöntem</h1>
<p class="giris">Kullanılan her formülün bir lise karşılığı var. Temel hesaplar elle yazıldı ve hazır kütüphanelerin sonuçlarıyla karşılaştırılarak sınandı.</p>
{table(["Adım", "Formül", "Lise karşılığı", "Ne işe yarar"], body, label="Formüller ve lise karşılıkları")}
<h2>Akış</h2>
<ol>
<li>Model tahmini ve bandı çizer; tahmin dondurulur.</li>
<li>Her kapanışta sapma ve şok ölçülür.</li>
<li>Şok varsa haber kaynaklarından olaylar toplanır; kaynağın türüne göre güven değerini kod verir.</li>
<li>Kök nedenden fiyat hareketine giden en güvenilir yol bulunur.</li>
<li>Bulunan neden, insan etiketiyle karşılaştırılır.</li>
</ol>
<h2>Sınırlılıklar</h2>
<ul>
<li>Fiyat getirileri tam olarak normal dağılmaz; büyük hareketler formülün söylediğinden sık görülür.</li>
<li>Etiketli şok sayısı azdır; neden bulma oranları ancak bir ön sonuçtur.</li>
<li>Yüksek güvenli bir yol, nedenselliğin kanıtı değildir; kaynakların desteklediği en güçlü adaydır.</li>
</ul>
"""


def page_about() -> tuple[str, str]:
    return "Hakkında", f"""
<h1>Hakkında</h1>
<p class="giris">Quant bir lise araştırma projesidir. Sorusu şu: basit bir tahmin tutmadığında, nedeni ölçülebilir biçimde bulunabilir mi?</p>
<blockquote>Lise matematiğiyle kurulan basit fiyat modellerinden sapmalar rastgele değildir. Bu sapmalar belirli küresel olay kategorileriyle açıklanabilir ve ölçülebilir.</blockquote>
<h2>Yapay zekâ kullanımı</h2>
{table(["Kim", "Ne yaptı"], [
    ["Mert", "Fikir, hipotez, kararlar, uzman etiketleri ve kendi fiyat tahminleri"],
    ["Yazılım ajanı (Claude Code)", "Kod, testler, veri çekme, tablolar, şekiller ve bu pano"],
    ["Baş analist (Claude)", "Çıktıların yorumu ve etiketlerin denetimi; notları Mert’in metninden ayrı tutulur"],
    ["Gazeteci (Claude API)", "Haber taraması; güven düzeyini yapay zekâ değil kod belirler"]], label="Görev dağılımı")}
<h2>Kod ve veri</h2>
<p>Bütün kod, veri ve dondurulmuş tahminler herkese açık: <a href="{REPO_URL}">{REPO_URL.removeprefix("https://")}</a>. Fiyatlar Yahoo Finance’ten günlük kapanış olarak alınır.</p>
<p>Bu bir araştırma çalışmasıdır, yatırım tavsiyesi değildir.</p>
"""


def page_glossary() -> tuple[str, str]:
    return "Sözlük", f"""
<h1>Sözlük</h1>
<p class="giris">Panoda geçen terimlerin günlük dildeki anlamı, lise matematiğindeki karşılığı ve projeden bir örnek.</p>
{glossary_list()}
"""


BUILDERS = (page_index, page_forecast, page_shocks, page_backtest, page_method, page_glossary, page_about)


def _layout(file: str, title: str, body: str, updated: str) -> str:
    nav = "".join(f'<a href="{f}"{" aria-current=page" if f == file else ""}>{n}</a>' for f, n in PAGES)
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Quant</title>
<meta name="description" content="Brent petrol, Nasdaq-100 ve altın için dondurulmuş tahminler, sapmalar ve nedenleri.">
<link rel="canonical" href="{SITE_URL}{"" if file == "index.html" else file}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' fill='%231F3A5F'/%3E%3C/svg%3E">
<link rel="stylesheet" href="stil.css">
<script src="sozluk.js" defer></script>
</head>
<body>
<a class="atla" href="#icerik">İçeriğe geç</a>
<header><div class="sar"><a class="ad" href="index.html">Quant</a><nav aria-label="Sayfalar">{nav}</nav></div></header>
<main class="sar" id="icerik">{body}</main>
<footer><div class="sar">Son veri: {tr_date(updated)}. Sayılar depodaki <a href="{REPO_URL}/tree/main/data">data/</a> klasöründen üretilir. Yatırım tavsiyesi değildir.</div></footer>
</body>
</html>
"""


def build_site(out: Path) -> list[Path]:
    """Bütün sayfaları, şekilleri ve stil dosyasını `out` klasörüne yazar."""
    (out / "img").mkdir(parents=True, exist_ok=True)
    updated = max(s["close_date"] for s in live_status())
    for name in FIGURES:
        shutil.copyfile(FIGURE_DIR / name, out / "img" / name)
    for name in ("stil.css", "sozluk.js"):
        shutil.copyfile(Path(__file__).with_name(name), out / name)
    written = []
    for (file, _), build in zip(PAGES, BUILDERS):
        title, body = build()
        if file != "sozluk.html":  # sözlük sayfasında açıklamalar zaten açık duruyor
            body = mark_terms(body)
        (out / file).write_text(_layout(file, title, body, updated), encoding="utf-8")
        written.append(out / file)
    return written
