# Baş Analist → Yazılım Ajanı iş listesi

Her madde bittiğinde `[x]` yap ve altına bir satır not düş: hangi komut, hangi çıktı dosyası, öne çıkan sayı.
Rapora girecek şekiller `data/report_figures/` altına `sekil_XX_kisa-ad.png` (300 dpi) olarak, tablolar
`data/report_tables/` altına CSV olarak yazılır. Sayılar elle değil, bu dosyalardan rapora geçer.

## Öncelik 0: TESLİM (27 Aralık akşamı, baş analistten)

Rapor 28 Aralık'ta TÜBİTAK'a gidiyor. Baş analist bu akşam raporu yazıyor; sen paralelde şunları yap, sırayla, her birinden sonra commit + push:

- [x] **0.1 Son veri kesiti (önce bu, rapor bu sayıları bekliyor).** Son kapanış 24 Aralık 2026 (25 Noel, 26–27 hafta sonu).
      `scripts/scorecard.py --label baslangic`, `scripts/track.py --label baslangic` ve `scripts/replay_scorecard.py --anchor 2026-08-31` yeniden çalıştır.
      Nasdaq'ta eksik gün (22 Aralık) hâlâ eksikse handoff'a yaz. Çıktı: güncel `data/report_tables/*` ve `sekil_canli_*.png`.
      Not olarak: her enstrümanın son kapanışı, v0/v1 z, Mert'in hedefe ilerlemesi, canlı dönemdeki şok sayısı.
      > **Not (27 Aralık):** üç komut çalıştı → `tablo_karne_canli.csv`, `sekil_canli_{BRENT,NAS100,XAUUSD}.png`, `data/journal/baslangic/`.
      > Üç enstrümanda da son kapanış **24 Aralık 2026** (tahminden sonra 19 işlem günü). **Nasdaq'ın eksik 22 Aralık satırı geldi** (27.528,26); eksik gün yok.
      >
      > | Enstrüman | Son kapanış | v0 z | v1 z | Mert: hedefe ilerleme | Şok |
      > |---|---|---|---|---|---|
      > | Brent | 87,94 | −0.73 | −0.88 | −%30.5 | 0 |
      > | Nasdaq-100 | 28.003,51 | +0.49 | +0.51 | +%39.0 | 0 |
      > | Altın | 3.651,50 | +0.24 | +0.04 | +%3.3 | 0 |
      >
      > - v0 ve v1 üçünde de iç bantta. Fiyat, Mert'in üç %90 aralığının da dışında (aralık 31 Mart 2027 için; henüz "yanlış" demek değil).
      > - Canlı dönemde **0 şok**; eşiğe (2.5) en çok yaklaşan gün Brent 11 Aralık, z −2.19.
      > - Brent 23 Aralık'taki nottan sonra iki günde −%3.5 ve −%3.0 düştü (düzeltilmiş getiri); eski −%6.3 ilerleme sayısı artık geçersiz.
      > - Parmak izi / navigasyon tablosu değişmedi: 0/7, 4/7, 6/7. `replay_scorecard.py` kayıtlı epizodları okur; `replay.py` yeniden
      >   çalıştırılmadı (istenmedi), yani geriye dönük deneme verisi 21 Aralık'ta (Nasdaq) bitiyor.
- [x] **0.2 Gizlilik taraması.** Tüm takip edilen dosyalarda (git ls-files) isim-soyisim, okul, aile, e-posta, telefon, adres, konum geçen satırları listele.
      Kod ve commit yazar bilgisi hariç. Silme veya değiştirme YAPMA; listeyi handoff'a yaz, Mert karar verir.
      > **Not (27 Aralık):** takip edilen bütün dosyalar arandı (satır numaraları `faa3ada` commit'ine göre). Hiçbir şey silinmedi, değiştirilmedi.
      > Depo herkese açık olduğu için bulunan bilgi burada tekrar yazılmadı, yalnızca yeri verildi.
      >
      > **Mert'in karar vereceği yerler**
      > 1. `CLAUDE.md:4` — ad + sınıf düzeyi + yarışma alanı aynı satırda. Kimliği en çok daraltan satır bu.
      > 2. `docs/handoff.md:39` — GitHub kullanıcı adı (ad ve büyük olasılıkla soyad içeriyor). Depo adresinde, commit yazarında ve pano
      >    adresinde de aynı ad var; satırı silmek tek başına bir şey değiştirmez.
      > 3. `docs/mert_girdileri.md:6` — kişisel bölümlerin varlığından söz ediyor, içeriği yok (içerik `docs/ozel/` altında ve git dışında).
      > 4. `docs/mert_girdileri.md:8-14`, `data/labels/canli_2026-12.json` (`mert_*` alanları) ve `data/forecasts/human/*.json:12,18` —
      >    Mert'in birebir metinleri. Kişisel bilgi yok, ama kendi sözleri herkese açık. Tahmin dosyaları dondurulmuştur, değiştirilemez.
      > 5. `CLAUDE.md:44` — özel bir Claude oturumunun bağlantısı (her commit mesajında da var).
      >
      > **Yalnızca "Mert" adı geçen yerler:** `CLAUDE.md` (11, 38, 74, 77), `ROADMAP.md` (29, 37), `docs/handoff.md`, `docs/mert_girdileri.md`,
      > `data/labels/*.json`, `data/report_tables/tablo_karne_canli.csv` (4, 7, 10); ayrıca `sekil_canli_*` ve `data/charts/*` görsellerinin açıklama kutusu.
      >
      > **Bulunmayanlar:** açık yazılmış soyad, okul adı, aile bilgisi, kişisel e-posta, telefon, adres, şehir. (`CLAUDE.md:43`'teki e-posta Anthropic'in noreply adresi;
      > telefona benzeyen eşleşmeler fiyat ondalıkları.) Commit yazarı GitHub'ın noreply adresi. Commit geçmişi okul, aile, soyad ve
      > e-posta için ayrıca arandı, eşleşme yok. Sınırlılık: arama anahtar sözcüklerle yapıldı; görsellerin içindeki yazılar tek tek okunmadı.
- [x] **0.3 README vitrini (Türkçe).** Üç cümlelik özet; ana bulgular tablosu (geçmiş testi kapsama, navigasyon 5/6 Denetçi'nin incelediği vakalarda, parmak izi 0/7,
      canlı karne); 3 şekil (`sekil_01_kapsama.png`, `sekil_korelasyon.png`, `sekil_canli_NAS100.png`); "Nasıl çalıştırılır"; dondurulmuş tahminlerin hash'leri
      ve "GitHub noter" açıklaması; yapay zekâ kullanım notu (kod yazılım ajanı tarafından, fikir/kararlar/etiketler Mert). Parlak rozet ve emoji yok.
      > **Not (27 Aralık):** `README.md` yenilendi. Tabloları `scripts/build_readme.py` `data/` klasöründen üretir (ortak okuyucu `quant/pano/data.py`);
      > README eski kalırsa `tests/test_pano.py` kırmızıya düşer. Karne her yenilendiğinde bu komut da çalıştırılmalı.
      > - **5/6 sayısının tanımı (rapor için önemli):** Denetçi'nin incelediği 6 vakada doğru kök neden **ilk iki rotada** 5/6. **Birinci rotada
      >   yalnızca 3/6.** Tüm etiketli vakalarda sırasıyla 6/7 ve 4/7. README dört sayıyı da veriyor; raporda "5/6" tek başına yazılmamalı.
      > - 9 dondurulmuş tahminin hash'i yeniden hesaplandı, hepsi tutuyor.
      > - "GitHub noter" bölümüne sınırlılık yazıldı: commit tarihini gönderen bilgisayar yazar, tek başına kesin zaman damgası değildir.
- [x] **0.4 Canlı pano (GitHub Pages), en fazla 2 saat.** Çerçevesiz statik HTML (tek `site/` klasörü, derleme aracı yok), Türkçe, CLAUDE.md paleti,
      IBM Plex Sans veya sistem yazı tipi. Sayfalar: Ana sayfa (üç enstrümanın son durumu: bant içi/dışı, son şok; "Mert ve Model" karşılaştırma kutusu),
      Tahmin ve bant (sekil_canli_*), Şok günlüğü (tablo_parmakizi_navigasyon + canli_2026-12 etiketleri: tarih, hareket, rota-1, Mert'in etiketi, analist notu),
      Geçmiş testi (sekil_01–03 + kalibrasyon tablosu), Yöntem (formüller ve lise karşılıkları), Hakkında (yapay zekâ kullanımı, repo bağlantısı).
      Veri `scripts/build_site.py` ile `data/` klasöründen üretilsin (sayılar elle yazılmasın). Yayın: `.github/workflows/pages.yml` (push'ta derle ve yayınla),
      Pages'i `gh api` ile "workflow" kaynağına çevir. Adres: https://mertmkkilic.github.io/quant/ . 2 saatte bitmezse çalışan hali yayınla, not düş.
      > **Not (27 Aralık):** pano yayında: https://mertmkkilic.github.io/quant/ (6 sayfa). Üretim: `scripts/build_site.py` (sayfalar `quant/pano/site.py`);
      > yayın: `.github/workflows/pages.yml`. Her push'ta önce testler çalışır; test ya da hash kontrolü düşerse yeni sürüm yayımlanmaz.
      > - Sayılar `data/` klasöründen okunur. JavaScript, dış yazı tipi ve izleyici yok; IBM Plex Sans cihazda yoksa sistem yazı tipi kullanılır.
      > - Şok günlüğündeki 10 vaka geriye dönük denemeden gelir; canlı takipte şok 0. Sayfa bunu ve nedenini açıkça yazıyor.
      > - İlk 7 vakada etiket yalnızca Mert'in değil (Mert + haber taraması + Denetçi); bu yüzden orada "Doğrulanmış etiket" yazıyor.
      >   "Mert'in etiketi" yalnızca son 3 vakada ve birebir.
      > - Pano kendi kendine veri çekmez (0.6 yapılmadı): yeni kapanış için karne ve takip komutları çalıştırılıp push edilmeli.
      > - Tahminlerin 28 Kasım'da gönderildiği GitHub'ın sunucu kaydıyla doğrulandı (depo Activity sayfası: 28 Kasım, 18:16 ve 19:58 UTC).
- [x] **0.5 QR kod.** Pano adresi için siyah-beyaz QR kod: `data/report_figures/qr_pano.png` (300 dpi, en az 3 cm basılacak). Adres canlıya çıkmadan da üretilebilir.
      > **Not (27 Aralık):** `scripts/build_qr.py` → `data/report_figures/qr_pano.png` (300 dpi, 592 piksel = 5,0 cm, boş kenar dahil).
      > Kod bağımsız bir okuyucuyla (OpenCV) çözüldü ve pano adresini verdi. 3 cm'ye küçültülebilir; çevresindeki beyaz kenar kırpılmamalı.
      > Yeni geliştirme bağımlılığı: `segno`.
- [ ] **0.6 Otomatik günlük güncelleme: YAPMA.** Teslimden sonra (29 Aralık+) ele alınacak.

> **Öncelik 0 tamamlandı (27 Aralık).** 0.1–0.5 bitti; 0.6 bilinçli olarak yapılmadı (teslimden sonra).
> 0.2 kararı (Mert): `CLAUDE.md` 4. satırdaki kişisel bilgiler çıkarıldı, GitHub kullanıcı adı olduğu gibi kaldı.

## Öncelik 0b: Panoya sade dil (çeviri) katmanı (27 Aralık gecesi, baş analistten)

Amaç: Jüri panoyu öğrenciye sormadan anlayabilsin. **Mevcut sayıları, grafikleri ve sayfaları değiştirme; sadece ekle.**
Bütün metinler `data/pano/ceviri.json` dosyasında (baş analist yazdı). Metni elle panoya kopyalama; `scripts/build_site.py` bu dosyayı okusun.
Metinlerde bir hata ya da veriyle çelişki görürsen düzeltme, handoff'a yaz.

- [x] **0b.1 Sayıya kelime:** z değeri gösterilen her yerde (ana sayfa kartları, karne, şok günlüğü) yanına `z_etiketleri` eşiklerine göre
      etiket rozeti (Normal / Dikkat / Sıra dışı / Şok) ve kartlarda o eşiğin `cumle` alanı. Rozet renkleri CLAUDE.md paletine uygun, sönük tonlar.
- [x] **0b.2 Dokununca açılan sözlük:** `sozluk` terimleri her sayfada ilk geçtikleri yerde noktalı alt çizgiyle işaretlensin; dokununca/üzerine gelince
      küçük bir kutu açılsın: terim, `gunluk`, "Lise karşılığı: `lise`", "Örnek: `ornek`". Telefonda dokunmayla çalışmalı (yalnızca hover yetmez).
      Ayrıca yeni bir **Sözlük** sayfası: tüm terimler tek listede. Eşleştirme `anahtar` alanıyla; tek harfli anahtarlar (k, r, z) yalnızca
      tam kelime/sembol olarak eşleşsin, kelime içinde değil.
- [x] **0b.3 Grafik açıklamaları:** her grafik ve tablonun hemen üstünde "Bu grafik ne söylüyor?" başlıklı iki cümlelik kutu (`grafik_aciklamalari`;
      `sekil_canli` üç canlı grafik için ortak; `kalibrasyon_tablosu`, `sok_gunlugu`, `karne` ilgili tablolar için).
- [x] **0b.4 "60 saniyede proje":** ana sayfanın en üstüne, mevcut içerikten önce `altmis_saniye` (dört adım, yan yana kartlar; telefonda alt alta).
- [x] **0b.5 "Bir şokun hikâyesi":** Şok günlüğü sayfasının başına `sok_hikayesi` (adım adım dikey zaman çizgisi).
- [x] **0b.6 Kontrol:** telefon genişliğinde (390 px) ve masaüstünde her sayfanın ekran görüntüsünü al ve kendin bak; taşan, üst üste binen,
      açılmayan kutu olmasın. Testleri çalıştır, commit + push, yayını doğrula. En fazla 2,5 saat; bitmeyen maddeyi not düş.

> **Not (27 Aralık gecesi): 0b.1–0b.6 bitti**, https://mertmkkilic.github.io/quant/ . Metinler `data/pano/ceviri.json` dosyasından okunur
> (`quant/pano/plain.py`); dosyayı değiştirip push etmek yeterlidir. Eski sayı ve grafikler aynı; yalnızca ekleme yapıldı.
> - **Ek sütun:** ana sayfadaki "Mert ve Model" tablosunda z yoktu; `karne` metni z'den söz ettiği için "Modelden uzaklık (z)" sütunu eklendi.
> - **Sözlük:** önce uzun anahtar aranır, tek harfli anahtar yalnızca uzunu sayfada yoksa kullanılır (Yöntem sayfasında r getiridir, korelasyon
>   değil). Başlık, bağlantı, formül ve kapalı kutular işaretlenmez. "bandın" gibi ünsüzü değişen ekli biçimler `bant` anahtarıyla eşleşmez.
> - **Denetim:** 7 sayfa, 390 px ve 1280 px, gerçek Chrome: bütün kutular açılıp kapanıyor ve ekrana sığıyor (dokunma, fare, klavye). Geniş tablolar
>   telefonda kendi içinde yana kayar. Safari ve gerçek telefonda denenmedi.
>
> **Metinlerde bulunan sorunlar (düzeltilmedi, karar baş analistin):**
> 1. **Yanlış:** `sozluk` → "Parmak izi kuralı": "petrol yükselip hisse ve altın düşüyorsa 'arz şoku' der". Kodda böyle bir kural yok; bu örüntüye
>    "Fed şahin / faiz yükselişi" der (`quant/fingerprint/rules.py`). Petrol ve altın yükselip hisse düşerse "Jeopolitik risk" der.
> 2. **Yanıltıcı:** `altmis_saniye` 4. adım: "bant dürüst çıktı". Bu yalnızca ham bant için söylenebilir (±2σ: 96/96/99). Kullanılan kalibre bant Brent ve
>    Nasdaq'ta hedefin altında (±1σ 59/64, hedef 68; ±2σ 89/89, hedef 95). Geçmiş testi sayfası da bunu yazıyor.
> 3. **Yanlış (şu an görünmüyor):** `sekil_kontrat_gecisi.png`: 2 Kasım düşüşü "gerçek bir düşüş değil". Düzeltilmiş veride de −%6,57 düşüş var; sahte olan
>    yalnızca −%4,68'lik kısım. Raporda bu cümle kullanılmamalı.
> 4. **Eksik:** `sok_gunlugu`: "öğrenci etiketi". 10 vakanın yalnızca son 3'ünde öğrencinin kendi etiketi var; ilk 7'si "Doğrulanmış etiket".
> 5. **Küçük:** v1 "eğilimin her gün zayıfladığını varsayar"; canlı tahminlerde Brent'te φ = 1 (zayıflama yok), Nasdaq ve altında φ = 0 (trend yok).
>    COVID'de "yaklaşık üç katı": Brent 3,0, Nasdaq 3,4, altın 2,2. "Yarı yol" yalnızca ±1σ'da hedefe en yakın; ±2σ'da "kırpılmış" daha yakın.
>    `z_etiketleri`: kümülatif |z| ≥ 2,5 olursa kartta "Şok" yazar, oysa şok 1/5 günlük hareketle tanımlı (şu an böyle bir durum yok).
> 6. **Kullanılmayan metinler:** `sekil_kontrat_gecisi`, `sekil_korelasyon`, `sekil_olay_pencereleri` panoda olmadığı için gösterilmiyor. Kapsama, çeyrek sonu
>    hatası, hash, yöntem ve makine karnesi tablolarının kendi açıklama metni yok.

## Öncelik 0c: Bağımsız doğrulama (27 Aralık gecesi, baş analistten)

- [x] **0c.1 ceviri.json düzeltmeleri yayına:** Baş analist senin bulduğun 1–5 numaralı sorunları `data/pano/ceviri.json` içinde düzeltti
      (parmak izi örneği, 60 saniye 4. adım, kontrat geçişi metni, şok günlüğü etiket notu, v1 tanımı, COVID katları, yarı yol ifadesi).
      Yeni alan: `z_etiketleri.kullanim` — "Şok" etiketi yalnızca günlük (1/5 günlük) z için; kümülatif |z| ≥ 2 her zaman "Sıra dışı". Bunu uygula.
      Testler → commit → push → yayını kontrol et.
      > **Not (27 Aralık gecesi):** yayında. `z_etiketleri.kullanim` uygulandı: "Şok" yalnızca 1/5 günlük z'de; kümülatif |z| ≥ 2 hep "Sıra dışı".
      > - Şok günlüğü artık **eskiden yeniye** sıralı. Yeni metin "ilk yedi satır / son üç satır" diyor; eski sırada (yeniden eskiye) bu yanlış olurdu.
      > - **Yeni metinde kalan yanlış:** `sozluk` → "Parmak izi kuralı": "üçü birlikte düşüyorsa 'genel risk kaçışı' der". Kod bu örüntüye **"Belirsiz (birden
      >   fazla imza)"** der, çünkü "Fed şahin" kuralı Brent'e bakmaz (`"*"`) ve o da eşleşir (`quant/fingerprint/rules.py:39-40, 51-52, 102-103`).
      >   Doğru ikinci örnek: "petrol düşer, Nasdaq düşer, altın yükselirse 'resesyon / büyüme korkusu'". Aynı hata raporda da var (0c.2).
      > - **Küçük:** kalibrasyon örneğinde Brent için k = 2,96; "üç katından fazlaydı" yalnızca Nasdaq (3,39) için doğru.
- [x] **0c.2 Rapor doğrulaması (en önemli iş):** `docs/ozel/quant_tubitak_rapor_taslak1.pdf` dosyasını baştan sona oku ve her sayısal ve yöntemsel
      iddiayı kod (`quant/`, `scripts/`) ve veriyle (`data/`) karşılaştır. Rapor git dışında; dosyaya dokunma, düzeltme yapma.
      Bulduklarını handoff'a şu biçimde yaz: sayfa, rapordaki cümle (kısa), neden yanlış/yanıltıcı, doğrusu, kaynak dosya:satır.
      Önem sırasına koy: (1) yanlış, (2) yanıltıcı, (3) küçük. Özellikle kontrol et: yöntem tanımları (v0/v1 seçimi, σ, bant, şok, epizot, parmak izi,
      navigasyon formülleri ve sabitleri, Denetçi), geçmiş testi sayıları, canlı karne, kontrat düzeltmesi, korelasyon, olay pencereleri,
      Gazeteci maliyeti, iş-zaman çizelgesinin git geçmişiyle uyumu, hash'ler (Ek 1).
      > **Not (27 Aralık gecesi):** 16 sayfanın tamamı okundu; rapora dokunulmadı. Tablo 2, 4, 5, 6, 7 ve 8'deki bütün sayılar `data/` ile tutuyor.
      > Aşağıda 8 yanlış, 13 yanıltıcı, 12 küçük bulgu var. Teslimden önce en az **Y1–Y8 ile N1–N5** düzeltilmeli.
      > PDF denetim sırasında 21.46'da yenilendi; iki sürüm karşılaştırıldı, bulguların hepsi yeni sürümde de geçerli (tek yeni metin: Y8).
      >
      > **(1) YANLIŞ**
      >
      > - **Y1 · s. 9 · "iki model de üç enstrümanda iç bandın içinde kalmış … en büyük mutlak z değeri 0,88'dir."** Yalnızca 24 Aralık kapanışı için doğru.
      >   Dönem içinde iç bant aşıldı: Brent v1 11, 14, 15, 16 Aralık (en büyük |z| **1,56**, 15 Aralık); Brent v0 11, 14, 15 Aralık (1,27); Nasdaq v0
      >   1 Aralık (1,34); altın v0 3 ve 4 Aralık (1,05). Şekil 6'da da görünüyor. **Doğrusu:** "24 Aralık'ta iki model de üç enstrümanda iç banttadır; dönem
      >   boyunca dış bant hiç aşılmamış, en büyük kümülatif |z| 1,56 olmuştur (Brent, v1, 15 Aralık)." Tablo 7'deki sütun başlığı: "son gün v1 iç bantta".
      >   Kaynak: `data/journal/baslangic/tracking/*_baslangic.csv` ve `*_v1.csv`, `z_cum` sütunu.
      > - **Y2 · s. 15, Tablo 9 · öğrenci, ons altın: "0aa90113e852c157".** Son karakter yanlış. **Doğrusu: `0aa90113e852c153`.** Diğer 8 parmak izi doğru.
      >   Raporun doğrulanabilirlik iddiası bu tabloya dayanıyor. Kaynak: `data/forecasts/human/XAUUSD_2026-11-28_baslangic.json`, `forecast_hash`.
      > - **Y3 · s. 1 · "tarih, kaynak ve yön tutarlılığı otomatik kontrol edilir."** Tarih ve kaynak kontrolü var, **yön kontrolü kodda yok**. Denetçi de bunu eksik
      >   olarak yazmış ("Yön (işaret) tutarlılığı kontrolü yok"). **Doğrusu:** "tarih ve kaynak tutarlılığı". Kaynak: `quant/agents/validate.py:39-118`;
      >   `data/events/audit_replay_2026-08-31.json`, `systemic_issues`.
      > - **Y4 · s. 1, 2, 5 · "güven düzeyini yapay zekâ değil kod atar."** Yalnızca API ile taranan 3 gün için doğru (30 Kasım, 1 ve 10 Aralık). Geriye dönük denemenin
      >   (Tablo 6) kullandığı 81 olayın güvenini **ajan kendisi yazdı**; bu dosyalar `validate_daily`'den geçmedi. Kural sonradan uygulanınca 81 olayın 4'ünde
      >   sonuç farklı çıkıyor. **Doğrusu:** "Günlük taramada güven düzeyini kod atar; geriye dönük denemenin ilk arşivinde ajan aynı kurala göre atamıştır (81 olayın
      >   77'si kuralla uyumludur)." Kaynak: tek çağrı `scripts/gazeteci.py:95`; `quant/causal/build.py:101,168`; `data/events/stories_2026.json` (45),
      >   `events_2026-10_2026-11.json` (36).
      > - **Y5 · s. 5 · "üçünün birlikte düşmesi 'genel risk kaçışı' olarak sınıflandırılır."** Kod **"Belirsiz (birden fazla imza)"** döndürüyor: "Fed şahin" kuralı Brent'e
      >   bakmadığı için o da eşleşiyor (çalıştırılarak denendi). **Doğrusu (örnek değişsin):** "petrol ve Nasdaq-100 düşerken altının yükselmesi 'resesyon / büyüme
      >   korkusu'". Kaynak: `quant/fingerprint/rules.py:39-40, 51-52, 102-103`.
      > - **Y6 · s. 4 · "Birbirine en çok iki işlem günü uzaklıktaki şok günleri tek bir epizot".** Kod, **aralarında en çok iki sakin gün** olanları birleştiriyor; yani uzaklık
      >   en çok **üç** işlem günü. Kaynak: `quant/deviation/engine.py:121-126` (`<= gap + 1`), `quant/config.py:81`.
      > - **Y7 · s. 4, 5, 9, 10, 15 · "27 Kasım 2026'da dondurulan" tahminler.** 27 Kasım son **veri** günü; altı model tahmini de **28 Kasım'da** (cumartesi) üretilip
      >   kaydedildi (v0 18.07, v1 19.35–19.41 UTC; commit 21.16 ve 22.58, TSİ). Arada seans olmadığı için sonuç değişmez, ama hakem git'e bakarsa tarih tutmaz.
      >   **Doğrusu:** "27 Kasım kapanışıyla kurulup 28 Kasım 2026'da dondurulan". Kaynak: `data/forecasts/*.json`, `created_at_utc`; commit `7f791f2`, `09c2468`.
      > - **Y8 · s. 1 (21.46 sürümünde eklendi) · "bulunan hatalar (ör. bir sınıflandırma kuralının yanlış örneklenmesi) düzeltilmiştir."** Şu an doğru değil: örnek
      >   gösterilen parmak izi hatası hâlâ yanlış (Y5; panodaki sözlükte de öyle) ve bu listedeki bulgular henüz işlenmedi. Cümle ancak düzeltmeler bittikten sonra doğru olur.
      >
      > **(2) YANILTICI**
      >
      > - **N1 · s. 1, 10, 13 · "Canlı dönemdeki üç şok", "Canlı şokların etiketlenmesi", "canlı dönemde üç [şok]".** Rapor s. 9'da canlı dönemde **hiç şok yok** diyor; çelişki.
      >   Bu üç gün 31 Ağustos çapalı geriye dönük denemenin şoklarıdır. **Doğrusu:** "canlı döneme denk gelen, geriye dönük denemenin şok saydığı üç gün".
      >   Kaynak: `data/report_tables/tablo_sok_canli_replay.csv`; `data/labels/canli_2026-12.json`, `description`.
      > - **N2 · s. 1, 13 · "Olayların gecikmeli ve zincirleme etkisini hesaba katan navigasyon … doğru kök nedeni bulmuştur."** Algoritma bunu yapabiliyor, ama sonuçlar bunu
      >   göstermiyor: Tablo 6'daki 7 vakanın ilk iki rotasında (14 rota) **ara kanal hiç yok**; birinci rotalarda gecikme yalnızca 5 Kasım'da var (2 gün), diğer 6'sında 0.
      >   Başarı "gecikme ve zincir" sayesinde diye okunmamalı; sınırlılık olarak yazılmalı. Kaynak: `data/replay/2026-08-31/navigation.json`, `channel`, `lead_days`.
      > - **N3 · s. 10, 13 · Hürmüz zinciri: "navigasyon yaklaşımının öngördüğü zincirin canlı bir örneği", "canlı dönemde bulunan".** Zinciri **algoritma bulmadı**: Brent 1 Aralık
      >   şok değil (z = 1,41), navigasyon o hareket için çalışmadı. Bağlantı öğrencinin etiketinden ve analist denetiminden geliyor. **Doğrusu:** "elle kurulan, yaklaşımın
      >   fikrine uyan bir örnek". Kaynak: `data/labels/canli_2026-12.json`, `oncul_olay` (`sok_mu: false`); `quant/causal/build.py:133`.
      > - **N4 · s. 1, 5, 7 · Ortanca "sonuçlar görülmeden" seçildi.** Depo bunu **kanıtlamıyor**: ortanca kalibrasyonu ile geçmiş testinin sonuçları aynı commit'te
      >   (`4ac2550`, 23 Aralık); "ortanca kalıyor" kararı da alternatiflerin sonuçları görüldükten sonra yazılmış. Mert gerçekten önce seçtiyse "öğrencinin beyanına göre" ya da
      >   "alternatifler denenmeden önce" denmeli; seçmediyse cümle çıkmalı. **Mert'in cevabı gerekiyor.**
      > - **N5 · s. 1, 8, 13 · "0/7" ile "5/6" karşılaştırması.** İki yöntem **farklı cevap anahtarıyla** ölçülüyor (parmak izi: tek kategori; navigasyon: ilk iki rotada kök hikâye).
      >   Navigasyonun anahtarı, rotaları **görerek** inceleyen Denetçi'nin kararından türetildi; yani kör değil. 20 Kasım'daki iki vakada "doğru" sayılan 2. rotalar
      >   Denetçi'den ONAY değil ŞÜPHELİ aldı. Sınırlılıklara yazılmalı. Aynı ölçüte en yakın sayı birinci rota: 3/6. Kaynak:
      >   `data/labels/navigasyon_kokleri_2026-08-31.json`, `description`; `data/labels/replay_2026-08-31.json`; `audit_replay_2026-08-31.json`.
      > - **N6 · s. 11 · "Rusya–Ukrayna savaşında petrol ve altın birlikte yükselmiştir (r = +0,51)."** Pozitif r, aynı günlerde aynı yöne hareket demektir. Tablodaki
      >   dönemde (24 Şubat–30 Haziran 2022) Brent +%15,9, altın **−%6,2**. "COVID'de petrol ve hisseler birlikte düşmüş" de öyle: 20 Şubat–30 Haziran 2020'de Brent −%30,6,
      >   Nasdaq-100 **+%5,5**. **Doğrusu:** "günlük hareketleri aynı yönlü olmuştur". Tarihler de raporda yazmıyor. Kaynak: `quant/backtest/correlation.py:20-24`; fiyatlar `data/cache/`.
      > - **N7 · s. 4 · σ ve bant formülü iki model için de geçerliymiş gibi.** İma edilen oynaklık yalnızca **v1**'de. **v0**'ın σ'sı bir yıllık getirilerin düz standart sapması
      >   (Brent %3,63; v1'de %2,89) ve v0'da yalnızca ±2σ bandı dondurulmuş. Bu yüzden Tablo 7'deki z (v0) ile z (v1) farklı σ ile ölçülüyor. Tablo 4–5 ile Şekil 5–6'daki
      >   bantlar da yalnızca v1'in; yazılmalı. Kaynak: `quant/forecast/build.py:94,117`; `build_v1.py:143-147`; `quant/backtest/walkforward.py:114-135`.
      > - **N8 · s. 5 · Zamanla azalan güven "0,25·0,5^(gün/7)".** Bütün olay–fiyat bağlantılarına uygulanmıyor; yalnızca kaynağın nedeni **açıkça yazmadığı**, yakınlığa dayanan
      >   bağlantılara. Kaynaklı bağlantıda azalma yok. Sonuçları belirleyen sabitler de raporda yok: kaynak katmanı 0,90 / 0,80 / 0,40; olay–hikâye 0,90 / 0,70 / 0,40
      >   (ipucuysa 0,60); aynı gün çarpanı 0,90. Bunlar veriden hesaplanmadı, elle seçildi. Kaynak: `quant/causal/graph.py:39-42`; `build.py:20-23, 138-174`.
      > - **N9 · s. 1, 5 · "Gazeteci" ve "Denetçi" tek tip ajan gibi.** Tablo 6'yı besleyen haber arşivi API'deki Gazeteci'den değil, 29 Kasım'daki ajan denemesinden ("Gazeteci A/B")
      >   geliyor; API ile yalnızca 3 gün tarandı. **Denetçi'nin depoda kodu yok**; 29 Kasım'da bir kez çalıştırıldı, tekrar üretilemez. Kaynak: `data/events/costs.csv`;
      >   `generated_on` ve `audited_on` alanları; commit `7105ae2`.
      > - **N10 · s. 5 · Canlı tahminler "her gün izlenmiştir".** Her işlem günü **ölçüldü**, ama takip 2, 23 ve 27 Aralık'ta topluca çalıştırıldı. **Doğrusu:** "her işlem günü için
      >   ölçülmüştür". Tablo 3'te Aralık 2. ve 3. haftadaki X'ler için depoda kayıt yok (3–22 Aralık arası commit yok). Kaynak: `git log -- data/journal/baslangic`.
      > - **N11 · s. 9 · Brent'in 87,94'e inmesi "85'e doğru dip aşamasıyla uyumludur".** Öğrencinin senaryosunda **önce** 100–110 testi var; 27 Kasım'dan sonra en yüksek kapanış
      >   95,66. Yani ilk aşama gerçekleşmedi. Kaynak: `data/forecasts/human/BRENT_2026-11-28_baslangic.json`, `rationale`; takip CSV'si.
      > - **N12 · s. 11 · "Öğrenci de Gazeteci ajanı da düşüşü … enflasyon verisine bağlamıştır."** Bağımsız iki görüş gibi; öğrenci Gazeteci'nin sonucunu **önceden görmüştü**.
      >   Kaynak: `data/labels/canli_2026-12.json`, `kor_etiket: false`.
      > - **N13 · s. 1 · "Yazılım ajanının her adımı öğrencinin onayıyla yapılmış".** İzin ayarı test, commit ve push'un **sormadan** yapılmasına izin veriyor. **Doğrusu:** "iş listesi
      >   ve yöntem kararları öğrencinin onayıyla". Kaynak: `.claude/settings.json`; commit `c4f4b99`.
      >
      > **(3) KÜÇÜK**
      >
      > - **K1 · s. 16 · "altı sayfalık bir canlı pano".** Artık **yedi**; listeye "sözlük" eklenmeli. Kaynak: `quant/pano/site.py`.
      > - **K2 · s. 6 · k ortalaması 1'e yakın, demek ki piyasa oynaklığı "doğru ölçtü".** Ortalamayı kriz çeyrekleri yukarı çekiyor: k'nın ortancası 0,80 / 0,87 / 0,90 ve 28 çeyreğin
      >   yalnızca 7 / 7 / 10'unda k > 1. "Ortalamada yakın, tipik çeyrekte fazla" denmeli (girişteki Carr ve Wu cümlesiyle de uyumlu olur). Kaynak: `data/backtest/ceyrekler.csv`.
      > - **K3 · s. 5 · "Eylül–Kasım döneminde bulunan yedi şok".** Deneme o dönemde **sekiz** şok buldu; 30 Kasım, 23 Kasım'la örtüştüğü için sayılmadı. Yazılmalı. Kaynak: `episodes.json`.
      > - **K4 · s. 5, 7 · "28 çeyrek", "çeyrek sonu fiyatı".** Son çeyrek bitmedi: Brent ve altın 22 Aralık'a, Nasdaq 21 Aralık'a kadar. Kaynak: `ceyrekler.csv`, `horizon_end`.
      > - **K5 · s. 4 · "bir yıllık veriyle kurulmuş".** Eğim 252 günle; v1'in model seçimi 378 günle. Kaynak: `quant/forecast/build_v1.py:97`.
      > - **K6 · s. 4 · Geometrik dizi formülü.** φ = 1'de tanımsız (0/0); "φ = 1 ise r·h" eklenmeli. Üstel biçimde toplam, fiyata değil ln P'ye eklenir. Kaynak: `quant/mathlib/trend.py:68-72`;
      >   `build_v1.py:74-79`.
      > - **K7 · s. 3, Tablo 1 · z skoru satırı.** Kümülatif z'yi tanımlayıp 2,5 şok eşiğini ona bağlıyor; eşik yalnızca 1 ve 5 günlük z için. Panoda aynı hata 0c.1'de düzeltildi.
      > - **K8 · s. 5, 12 · Olay pencereleri.** Buradaki z, 3. bölümdekinden farklı: önceki günün oynaklık endeksiyle ölçülür, tahmin yolu çıkarılmaz. ±1,14 iki standart hatadır
      >   (2·√(10/31)); raporda "2" yazmıyor. 31 gün yalnızca orta/yüksek güvenli olaylar. Kaynak: `quant/causal/event_windows.py:33, 44-47, 98-100`.
      > - **K9 · s. 10 · 0'a karşı 3 şok.** 30 Kasım'ın 5 günlük penceresi 27 Kasım'dan önce başlıyor; canlı takip onu ölçemezdi (`z5_canli` boş). Canlı σ ile de z ≈ 1,67 olurdu, sonuç değişmiyor.
      > - **K10 · s. 8 · "haber ajansları … %7,6".** Bu değeri veren ajans tek: AP. Kaynak: `audit_replay_2026-08-31.json`.
      > - **K11 · s. 5–6, Tablo 3.** Gazeteci 23 Aralık'ta iki kez daha çalıştı, "Aralık 4. hafta" X'i eksik; Denetçi yalnızca Kasım'da. Literatür taramasının depoda kaydı yok, bu yüzden
      >   "tarihler kayıt tarihlerine dayanır" cümlesi o satır için geçerli değil. Kaynak: `costs.csv`; `git log`.
      > - **K12 · biçim.** s. 1'de tematik alanın yanında taslak notu duruyor ("listeden seçilip kesinleştirilecek"). Şekil 5–6'nın açıklamasında "Mert" yazıyor, s. 16'daki adreslerde
      >   kullanıcı adı var; yarışma kuralı raporda kimlik bilgisi yasaklıyorsa bunlar da sayılabilir. **Kuralı Mert kontrol etsin**, ben doğrulamadım.
      >
      > **Doğru çıkanlar:** kapsama, kalibrasyon ve hata sayıları; kontrat düzeltmesi (−10,94 → −6,57; −0,91 → +4,32); Tablo 6'daki güvenler ve kararlar; Tablo 7'nin son gün değerleri;
      > korelasyonlar ve yıldızlar; 2025'teki +0,64; +0,09 ve ±1,14; Gazeteci maliyeti (0,86–1,94 USD); σ, OVX/VXN/GVZ ve öğrencinin hedefleri.
      > **Kontrol edilemeyenler:** kaynakçadaki yayınların içeriği, dış haber sayıları (yalnızca `data/` içindeki kayıtla karşılaştırıldı), "öğrencinin kendi ifadeleriyle yeniden yazılmıştır" beyanı.
      >
      > **İkinci kontrol (27 Aralık gecesi, PDF 21.58 sürümü, 17 sayfa).** 33 maddenin **30'u düzeltilmiş**, 3'ü kısmen; ayrıca düzeltmelerle gelen 4 yeni bulgu var.
      > - **Düzeltilmiş:** Y1–Y8, N1–N6, N8–N13, K1–K10. (Y8 bu listedeki kalanlar da işlenince tam doğru olur. N4'ün eski cümlesi düzeldi, ama yerine gelen gerekçe yanlış: E1.)
      > - **Kısmen:**
      >   - **N7:** v0/v1 farkı, Tablo 4 ve Şekil 1 tamam; **Şekil 5–6'nın açıklamasında** bantların yalnızca v1'e ait olduğu hâlâ yazmıyor.
      >   - **K11:** Gazeteci ve Denetçi tamam; "Canlı takip ölçümleri (toplu çalıştırma: 2, 23, 27 Aralık)" satırında **Kasım 4. haftada da X** var. Satırın kendi tarihleriyle
      >     çelişiyor; ilk çalıştırma 2 Aralık (commit `d509d80`). O X silinmeli.
      >   - **K12:** s. 1'deki "(başvuru sistemindeki listeden seçilip kesinleştirilecek)" notu, Şekil 5–6'daki "Mert" ve s. 17'deki kullanıcı adı duruyor. İsim kuralı Mert'in kararı.
      > - **Yeni bulgular:**
      >   - **E1 · YANLIŞ · s. 5 · "İlk denemede ortalama kullanılmış; tek bir aşırı çeyrek (COVID) … (bir çeyrekte bant genişliği %16.000'i aştı) … ortanca seçilmiştir."**
      >     Patlamayı ortanca çözmez. Böyle bir genişlik yalnızca Brent 2020-Ç2'de, k **tek bir** önceki çeyrekten (2,96) alınınca çıkıyor; tek sayının ortalaması da ortancası da aynıdır:
      >     ikisi de **%15.588** veriyor. Sorunu çözen, **en az dört önceki çeyrek** kuralı: bu kuralla en geniş bant ortalamada %130, ortancada %99 (ikisi de Brent 2026-Ç2).
      >     Ayrıca "%16.000" ve ilk deneme depoda kayıtlı değil (yalnızca `tests/test_backtest.py:60`'ta sayısız bir not var) ve bugünkü veriyle eşik aşılmıyor.
      >     **Doğrusu:** "k yalnızca bir önceki çeyrekten hesaplandığında COVID çeyreği bandı aşırı genişlettiği için en az dört önceki çeyrek şartı konmuş; aşırı değerlere dayanıklı olduğu
      >     için de ortalama yerine ortanca seçilmiştir." Sayı istenirse "%15.000'in üzerinde". Kaynak: `quant/backtest/walkforward.py:88, 132`; `data/backtest/ceyrekler.csv`
      >     (exp(2·k·σ·√gün) − 1; σ_realized / sigma_used).
      >   - **E2 · YANILTICI · s. 5 · "81 olay … iki bağımsız ajan taramasıyla".** İki ajan aynı işi bağımsız yapmadı: A 2026 hikâyelerini (45 olay), B Ekim–Kasım olaylarını (36) topladı.
      >     5 olay kimliği iki dosyada da var, yani **81 kayıt, 76 farklı kimlik**. "81 kayıt" ve "işi bölüşen iki ajan" denmeli. "Sohbet arayüzünde" ve "aynı talimatlarla" ifadelerinin
      >     depoda kanıtı yok; Mert doğrulasın. (81'i "olay" diye ben de yazmıştım, Y4; düzeltiyorum.) Kaynak: `data/events/stories_2026.json`, `events_2026-10_2026-11.json`.
      >   - **E3 · KÜÇÜK · s. 12 · İran savaşında petrol "ters yönlü olmuştur (−0,29 ve −0,31)".** Bunlar zayıf korelasyon; "ters yönlü olma eğilimi göstermiştir" denmeli.
      >   - **E4 · KÜÇÜK · yazım · s. 6 "kalan yedi epizodunun" → "epizodun"; s. 5 "zamana yakınlığa" → "zaman yakınlığına".**

## Öncelik 1 (24 Aralık)

- [x] **Tahmin karnesi (canlı ara sonuç).** v0, v1 ve Mert'in tahminleri için bugünkü durum: son kapanış,
      tahmin edilen yol üzerindeki değer, yüzde sapma, kümülatif z, iç/dış bant içinde mi; Mert için hedefe
      ilerleme ve %90 aralıkta mı. Komut: `scripts/scorecard.py --label baslangic`.
      Çıktı: `data/report_tables/tablo_karne_canli.csv` + `data/report_figures/sekil_canli_<ENST>.png`
      (compare grafiğinin bugüne kadar gerçekleşenle güncellenmiş hali, 3 adet).
      > **Not (23 Aralık):** `scripts/scorecard.py --label baslangic` → `tablo_karne_canli.csv`, `sekil_canli_{BRENT,NAS100,XAUUSD}.png`.
      > v0 ve v1 üç enstrümanda da iç bantta (en büyük |z| 0.51, Nasdaq). Mert: Nasdaq hedefe %35.8, Brent −%6.3, Altın −%9.0;
      > fiyat şu an üç %90 aralığın da dışında (aralık 31 Mart 2027 için, bu henüz "yanlış" demek değil).
      > **Veri eksiği:** Yahoo, Nasdaq için 22 Aralık satırını vermiyor (QQQ ve VXN'de de yok); Nasdaq satırı 21 Aralık kapanışıdır.
      > Rapor basılmadan önce komut yeniden çalıştırılmalı.
- [x] **Geriye dönük denemeyi yeni kontrat düzeltmesiyle yeniden çalıştır** (replay + navigate) ve
      `data/labels/replay_2026-08-31.json` ile karşılaştıran otomatik karne tablosu üret:
      parmak izi doğru mu, navigasyon rota-1 doğru mu, doğru neden ilk 2 rotada mı.
      Çıktı: `data/report_tables/tablo_parmakizi_navigasyon.csv`. Epizod kimlikleri değişirse eşleştirmeyi tarih+enstrümanla yap.
      > **Not (23 Aralık):** `replay.py` + `navigate.py` yeniden çalıştı; yeni betik `scripts/replay_scorecard.py --anchor 2026-08-31`
      > → `tablo_parmakizi_navigasyon.csv` (vaka vaka) ve `tablo_parmakizi_navigasyon_ozet.csv`.
      > Parmak izi **0/7**, rota-1 kökü doğru **4/7**, doğru kök ilk 2 rotada **6/7**.
      > - **2 Kasım Brent artık şok değil** (düzeltilmiş −%6.57, z −2.40; eşik 2.5). Yerine 4 Kasım (−%8.67, z −3.20) çıktı. Etiket bu
      >   epizoda "yakın tarih" diye eşlendi; kök neden (İran) aynı ama tetikleyici farklı (Trump röportajı) ve Denetçi bu rotayı incelemedi.
      >   Bu vaka sayılmazsa: 0/6, 3/6, 5/6.
      > - Etiket dosyasındaki elle sayım "ilk iki rotada 5/7" diyor, otomatik kural 6/7 buluyor. Kural: rotanın kök hikâyesi, Denetçi'nin
      >   düzeltilmiş açıklamasındaki hikâye mi (`data/labels/navigasyon_kokleri_2026-08-31.json`). Mert onayladı (23 Aralık).
      > - Aralık'ta 3 yeni Nasdaq şoku var (30 Kasım, 10 ve 17 Aralık), **etiketsiz** ve orana katılmadı. Navigasyon güveni ≤ 0.10, çünkü
      >   olay arşivinde 1 Aralık'tan sonrası yok.
- [x] **Rapor şekilleri (geçmiş testi):** mevcut `data/backtest/*.png` grafiklerini 300 dpi ve numaralı adlarla
      `data/report_figures/` altına üret; ayrıca çeyrek bazında kalibre ve ham kapsamayı gösteren tablo:
      `data/report_tables/tablo_backtest_ozet.csv`.
      > **Not (23 Aralık):** `scripts/backtest.py` (hızlı tekrar: `--onbellek`) → `sekil_01_kapsama.png`, `sekil_02_oynaklik.png`,
      > `sekil_03_hata.png` ve `tablo_backtest_ozet.csv` (çeyrek satırları + enstrüman başına iki ortalama satırı).
      > - **DÜZELTME, rapora girmeden okunmalı:** eski karşılaştırmada ham kapsama 28, kalibre kapsama 24 çeyrekten geliyordu (ilk 4 çeyrekte,
      >   COVID dahil, kalibrasyon yok). Aynı 24 çeyrekte ±1σ: 66.3/71.8/78.0 → 58.8/63.7/69.8; ±2σ: 96.1/95.6/98.7 → 88.9/89.0/97.2.
      >   Bant daralması **%30–40 değil**: Brent %21.6, Nasdaq %21.6, Altın %13.0. Şekil 1 artık aynı 24 çeyreği gösteriyor.
      >   CLAUDE.md "Mevcut durum" bölümündeki %30–40 ifadesi eski.
      > - Yahoo Brent'in 10 yıllık isteğine sık sık boş dönüyor ve kod 2 yıllık veriye sessizce düşebiliyordu; artık eksik günler
      >   önbellekten tamamlanıyor ya da açıkça uyarılıyor (`quant/data/prices.py`).

- [x] **Kalibrasyon duyarlılık analizi.** Ortanca k ile kalibre bant fazla daralıyor: ±1σ kapsama
      59/64/70 (hedef 68), ±2σ 89/89/97 (hedef 95). İki alternatifi aynı yürüyen testte karşılaştır:
      (a) yarı yol k = (1 + ortanca)/2, (b) k'yı yalnızca ±2σ kapsamasını %95'e getirecek alt sınırla kırp.
      Sonucu tabloya yaz, seçimi YAPMA: karar Mert'in. Raporda "aynı veride seçim yapmanın aşırı uyum
      riski" sınırlılık olarak yazılacak. Çıktı: `data/report_tables/tablo_kalibrasyon_duyarlilik.csv`.
      > **Not (23 Aralık):** `scripts/backtest.py` (hesap: `quant/backtest/calibration.py`) → `tablo_kalibrasyon_duyarlilik.csv`. Dört yöntem aynı
      > 24 çeyrekte; k her çeyrekte yalnızca geçmişten. (b)'nin yorumu: k = max(ortanca, k95); k95 = geçmiş günlerin |z| 95. yüzdeliği / 2.
      >
      > | Üç enstrüman ortalaması | ±1σ (hedef 68.3) | ±2σ (hedef 95.4) | ±1σ genişliği |
      > |---|---|---|---|
      > | ham (k = 1) | 72.0 | 96.8 | %33.6 |
      > | ortanca (şu anki) | 64.1 | 91.7 | %27.0 |
      > | (a) yarı yol | 68.3 | 94.8 | %30.2 |
      > | (b) kırpılmış | 70.0 | 95.2 | %35.7 |
      >
      > - (a)'nın 68.3 ortalaması yanıltıcı: Brent 62.7, Nasdaq 67.8, Altın 74.4; hatalar birbirini götürüyor.
      > - (b) Brent'te bandı ham banttan da geniş yapıyor (%63.1'e karşı %52.8; k en fazla 2.64, COVID çeyreği yüzünden); Altında ortancayla aynı.
      > - **Karar (Mert, 23 Aralık): ortanca kalıyor**, alternatifler raporda duyarlılık analizi. Aynı veride seçim yapmak aşırı uyum riski taşır.

## Öncelik 1b (Baş analistten, 23 Aralık akşamı)

- [x] **Canlı takip ile geriye dönük deneme tutarsızlığı.** Canlı takip (27 Kasım tahminleri) 27 Kasım–22 Aralık arasında **0 şok**
      diyor; geriye dönük deneme (31 Ağustos) aynı dönemde **3 Nasdaq şoku** buluyor (30 Kasım, 10 ve 17 Aralık). Nedeni büyük olasılıkla
      iki çalışmanın σ kaynağının farklı olması (çapa tarihindeki ima edilen oynaklık). Neden bunu tek tabloyla göster:
      tarih, getiri, σ_canlı, σ_replay, z_canlı, z_replay. Kod değiştirme, sadece açıkla ve not düş. Raporda iki sayı yan yana duracak.
      > **Not (23 Aralık):** `scripts/shock_compare.py` (yalnızca okur; hesaplama kodu değişmedi) → `tablo_sok_canli_replay.csv`. İki neden var:
      > 1. **σ farkı (10 ve 17 Aralık):** günlük σ canlıda %2.10 (27 Kasım, VXN 33.3), replay'de %1.27 (31 Ağustos, VXN 20.2). Aynı −%3.25
      >    canlıda z −1.57, replay'de −2.67; aynı +%4.39 canlıda +2.05, replay'de +3.31.
      > 2. **Pencere farkı (30 Kasım):** replay'in şoku 5 günlük getiriden (z +2.59) geliyor; o günkü getiri yalnızca +%1.27. Canlı takip
      >    27 Kasım'da başladığı için o gün 5 günlük z henüz yok. Yani bu gün için tek açıklama σ değil.
      > Küçük ek fark: replay modeli günde %0.09 artış bekliyor, canlı model yatay.
- [x] **Gazeteci: 3 canlı Nasdaq şoku** (30 Kasım, 10 Aralık, 17 Aralık). `scripts/gazeteci.py --date ...` her gün için yaklaşık 0.86 USD,
      toplam ~2.6 USD. **Mert onay vermeden çalıştırma.** Sonra navigasyonu bu üç epizod için yeniden çalıştır.
      > **Not (23 Aralık):** 30 Kasım ve 10 Aralık tamam; 17 Aralık API kredisi bittiği için çalışmadı. **Karar (Mert): kredi yüklenmeyecek**,
      > 17 Aralık'ı Mert etiketleyecek. Şablon: `data/labels/canli_2026-12.json` (3 şok; Mert'in etiketleri
      > birebir, analist denetimi `analist_notu` alanında; 30 Kasım etiketi Brent 1 Aralık için `oncul_olay`).
      > - **Çift sayım:** 30 Kasım şoku 23 Kasım epizoduyla örtüşüyor (5 günlük +%8.14'ün +%6.86'sı 23 Kasım); bağımsız vaka sayılmamalı.
      > - **Maliyet tahminin iki katı:** 1.94 + 1.85 = 3.79 USD (gün başı 0.86 bekleniyordu; girdi 278 bin yerine ~790 bin token). Deftere göre
      >   bu ay 4.64 / 15 USD; yarıda kalan çağrının olası ücreti defterde yok.
      > - 10 Aralık (−%3.25): rota 1 Kasım TÜFE'si (0.55), rota 2 AI capex / Nscale (0.37).
      > - 30 Kasım: rota 1 siber güvenlik rallisi (0.62), ama yalnızca kademe 3 kaynaklara dayanıyor. Bu şok 5 günlük (+%8.1) ve büyük kısmı
      >   23 Kasım'ın +%6.9'u (Huang'ın dönüşü); tek günün haberi onu açıklayamaz. "Güçlü açıklama" etiketi bu vakada ihtiyatla okunmalı.
      > - **Hata düzeltildi (`quant/causal/build.py`):** "İlgisiz.", "Haberde yok" gibi metinler hareket kanıtı sayılıyordu (OPEC+ → Nasdaq 0.51).
      >   Etiketli 7 vakanın sonucu değişmedi: 0/7, 4/7, 6/7. Üç yeni şok hâlâ etiketsiz.
- [x] `.gitignore` dosyasına `*.docx` ve `*.pdf` ekle (TÜBİTAK şablonu ve rapor taslakları public repoya girmesin).
      > **Not (23 Aralık):** eklendi.
- [x] CLAUDE.md "Mevcut durum" bölümündeki eski "%30–40 daralma" ifadesini senin düzelttiğin aynı-24-çeyrek sayılarıyla değiştir.
      > **Not (23 Aralık):** değiştirildi: %22/%22/%13 (kaynak `data/backtest/ozet.csv`).

## Öncelik 2 (25 Aralık)

- [x] **60 günlük kayan korelasyon** (lise: iki değişkenli istatistik, Pearson): Brent–Nasdaq, Brent–Altın,
      Nasdaq–Altın, 2020–2026, düzeltilmiş getirilerle. `quant/mathlib/stats.py` içine elle `pearson()` + test.
      Şekil: `sekil_korelasyon.png`. Bulgu: korelasyonun kriz dönemlerinde değişip değişmediği.
      > **Not (23 Aralık):** `scripts/correlation.py` (`--onbellek` ile hızlı) → `sekil_korelasyon.png`, `tablo_korelasyon.csv`,
      > `tablo_korelasyon_gunluk.csv`. **Evet, krizlerde değişiyor, ama yönü krizin türüne bağlı** (kriz dışı → kriz, r):
      > - COVID: Brent–Nasdaq 0.07 → 0.42 (talep çöküşü, birlikte düşüş).
      > - Rusya–Ukrayna: Brent–Altın 0.04 → 0.51; Nasdaq–Altın 0.15 → −0.21.
      > - İran savaşı: Brent–Nasdaq → −0.29, Brent–Altın → −0.31, Nasdaq–Altın → 0.39. Petrol diğer ikisinden ayrışıyor.
      > - 9 karşılaştırmanın 6'sı 2 standart hatayı aşıyor. **Sınırlılıklar:** korelasyon kriz dışında da çok oynuyor (2025'te Brent–Nasdaq +0.64,
      >   Nasdaq–Altın −0.58), yani her değişim kriz demek değil; dönem bitişlerini (30 Haziran) ben seçtim, İran savaşının etkisi sonrasında da
      >   sürüyor; kapanış saatleri farklı olduğu için r'ler sıfıra doğru küçülebilir.
- [x] **Olay pencereleri (olay merkezli analiz):** `data/events/` arşivindeki yüksek/orta güvenli olaylar için,
      ilgili enstrümanda olay öncesi (−10…−1 gün), olay günü (0) ve sonrası (+1…+5) günlük şok z'lerinin
      toplamı. Olay kategorisine göre ortalama (bilanço, merkez bankası, jeopolitik, siyaset, makro veri).
      Soru: "Piyasa olayı önceden mi fiyatlıyor?" Çıktı: `tablo_olay_pencereleri.csv` + `sekil_olay_pencereleri.png`.
      > **Not (23 Aralık):** `scripts/event_windows.py` (`--onbellek` ile hızlı) → `tablo_olay_pencereleri.csv`, `..._detay.csv`,
      > `sekil_olay_pencereleri.png`. 31 farklı gün, 67 ölçüm. **Bulgu: önceden fiyatlama kanıtı yok.** Olay günüyle aynı yöndeki 10 günlük
      > birikim ortalama +0.09 (şans aralığı ±1.14); sonrası +0.10 (±0.80). Hiçbir kategori şans aralığını aşmıyor.
      > - Bu "piyasa önceden fiyatlamaz" demek değil: örneklem küçük (bilanço 3, siyaset 2 gün), yalnızca büyük bir etki görülebilirdi.
      > - Olay günü |z| 0.82, sıradan gün 0.72. Jeopolitik 0.99; merkez bankası 0.61, yani sıradan günden bile sakin.
      > - Yöntem: z = getiri / bir önceki günün oynaklık endeksinden σ. İlgili enstrüman kategoriye göre sabit (ör. bilanço → Nasdaq), sonuca
      >   bakılmadı. z'ler olay gününün yönüyle çarpıldı ki iyi ve kötü haberler birbirini götürmesin; yönsüz toplamlar da tabloda.
      > - Sınırlılık: Kasım'da pencereler üst üste biniyor; arşiv zaten dikkat çeken olaylardan oluşuyor; `sirket`, `emtia_arz` ve `piyasa`
      >   kategorileri istenen beş kategori dışında kaldığı için yok; Yahoo 7 Nisan altın kapanışını 6 Nisan'la aynı veriyor (z = 0).
- [x] **Kontrat geçişi örnek şekli:** Brent ham ve düzeltilmiş seri, 20 Ekim – 10 Aralık 2026, 2 Kasım ve
      1 Aralık işaretli; altında ham/ikizden/sıçrama değerleri. `sekil_kontrat_gecisi.png`.
      > **Not (23 Aralık):** `scripts/roll_figure.py` → `sekil_kontrat_gecisi.png`, `tablo_kontrat_gecisi.csv`. 2 Kasım: ham −%10.94, ikizden
      > −%6.57, sıçrama −%4.68; 1 Aralık: −%0.91, +%4.32, −%5.01. İki seri 20 Ekim'de eşit; 10 Aralık'ta ham 90.18, düzeltilmiş 99.59.
      > Düzeltilmiş seviye kote edilen bir fiyat değildir, yalnızca getirileri doğru göstermek içindir.

## Öncelik 3 (zaman kalırsa; 26 Aralık sabahı Mert'le karar)

- [ ] **İleri seviye ek: GARCH(1,1)** oynaklık tahmini, aynı yürüyen testte kapsama karşılaştırması
      (lise modeli vs üniversite modeli). Yalnızca tek tablo + tek şekil.
- [ ] Gazeteci akıllı mod (|z| ≥ 1.5 ya da takvimde büyük olay → tam tarama; değilse hafif).

## Notlar
- Her işten sonra: `uv run pytest -q` → commit → push.
- Bir sonuç beklenmedik görünürse (ör. %682 bant genişliği) durma, nedenini bul, düzelt ve buraya not düş.
