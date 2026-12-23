# Mert'in girdileri (birebir, düzeltilmeden)

Bu dosya projenin öğrenci katkısının birincil kaydıdır. Metinler Mert'in yazdığı haliyle durur; yapay zekâ
yorumları ayrı başlık altındadır ve Mert'in metnini değiştirmez.

1. ve 2. bölümler (proje adı, motivasyon) kişisel olduğu için bu herkese açık depoda yer almaz.

## 3. Canlı dönem şok etiketleri (Mert, 23 Aralık 2026)

| Şok | Mert'in nedeni | Mert'in güveni | Mert'in kaynağı | Kör mü? |
|---|---|---|---|---|
| NAS100 30 Kasım (5 günlük, +%8.14, z +2.59) | ABD Merkez Kuvvetler Komutanlığı, Hürmüz'de mayın döşemeye çalıştığı belirtilen İran'a ait insansız deniz aracını vurduğunu duyurdu; ABD–İran gerilimi yeniden gündeme geldi | orta/yüksek | https://zha.com.tr/haber/30-kasim-2026da-turkiyede-ve-dunyada-neler-oldu | Hayır (Gazeteci sonucu görülmüştü) |
| NAS100 10 Aralık (−%3.25, z −2.67) | Enflasyon ve işsizlik verilerinin açıklanması | yüksek | https://www.forexfactory.com/calendar?day=dec10.2026 | Hayır (Gazeteci sonucu görülmüştü) |
| NAS100 17 Aralık (+%4.39, z +3.31) | ECB yılın son toplantısında faizi 25 baz puan artırdı; ayrıca Trump'ın Epstein belgeleri yasasını vetosu ve Kongre'nin vetoyu aşması. "Piyasaları çok etkiler mi bilmiyorum" | düşük/orta (Mert kendisi emin değil) | https://www.forexfactory.com/calendar?day=dec17.2026 ; https://zha.com.tr/haber/17-aralik-2026da-turkiyede-ve-dunyada-neler-oldu-gunun-one-cikan-gelismeleri | **Evet** |

## 4. Baş analist denetimi (yapay zekâ; Mert'in etiketlerini değiştirmez)

Denetim ölçütleri: (1) yön uyumu, (2) sürpriz var mı (beklenti ve gerçekleşen), (3) zamanlama.

**30 Kasım: etiket doğru, ama başka bir enstrüman için.**
- Yön uyumsuz: ABD–İran gerilimi Nasdaq'ı düşürmesi beklenen bir haber; Nasdaq'ın 5 günlük hareketi yukarı (+%8.14)
  ve büyük kısmı 23 Kasım'daki Huang dönüşünden (+%6.9) geliyor (çift sayım riski).
- Ancak olay, **Brent'in 1 Aralık hareketinin öncülü**: 30 Kasım'da CENTCOM mayın döşeyen aracı vurdu; 1 Aralık'ta İran,
  Hürmüz'den çıkan üç tankerin mayına çarptığını açıkladı ve Brent vadeli +%4.81 kapandı (Gazeteci, `data/events/daily/2026-12-01.json`,
  `EVT-20261201-hurmuz-tanker-mayin`). Kontrat düzeltmeli Brent 1 Aralık +%4.32.
- Bu, navigasyon fikrinin canlı örneği: kök STORY-iran-war → kanal (Hürmüz'de mayın, 30 Kasım) → tetikleyici (tankerler mayına çarptı, 1 Aralık) → Brent.
- Öneri: Mert'in etiketi Brent 1 Aralık için **"kanal/öncül olay"** olarak kaydedilsin; Nasdaq 30 Kasım "23 Kasım epizodunun uzantısı" olarak kalsın.

**10 Aralık: veri açıklandı ama sürpriz yok.**
- ForexFactory: Çekirdek TÜFE aylık %0.2 (beklenti %0.2), yıllık %2.9 (beklenti %2.9); TÜFE aylık −%0.1 (beklenti −%0.1), yıllık %3.7 (beklenti %3.7);
  işsizlik başvuruları 193 bin (beklenti 192 bin). Dört enflasyon verisinin hepsi beklentiyle **aynı**.
- Piyasa veriye değil sürprize tepki verir; beklentiyle aynı veri −%3.25'lik bir günü tek başına açıklamaz. Gazeteci de ilk açıklamaya
  bu veriyi koymuştu (güven 0.55); **insan ve yapay zekâ aynı hatayı yapmış olabilir**.
- Küçük düzeltme: TÜFE'yi Fed değil ABD Çalışma İstatistikleri Bürosu (BLS) açıklar.
- Durum: **açıklanamadı / belirsiz**. Aday: Gazeteci'nin ikinci açıklaması (yapay zekâ harcama endişesi, 0.37).
  Yenilenen navigasyonun sonucu: rota 1 enflasyon verisi (0.55), rota 2 yapay zekâ harcama endişesi (0.37).

**17 Aralık: Mert'in adayları yön ve sürpriz testinden geçmiyor; daha güçlü bir aday var.**
- ECB: ana refinansman faizi %2.90 (beklenti %2.90) → sürpriz yok; ayrıca faiz artışı hisseleri yükseltmez, düşürür.
- Epstein vetosu: siyasi, Nasdaq'ı +%4.39 taşıyacak bir piyasa kanalı yok.
- Daha güçlü aday: **iki gün üst üste beklentinin çok altında gelen ABD verisi**.
  - 16 Aralık: Öncü imalat PMI 52.2 (beklenti 54.0), öncü hizmet PMI 51.7 (beklenti 54.5), sanayi üretimi −%0.1 (beklenti +%0.1).
  - 17 Aralık: Philadelphia Fed endeksi 2.3 (beklenti 12.3), konut başlangıçları 1.19M (beklenti 1.26M), inşaat izinleri 1.19M (beklenti 1.31M).
  - Mekanizma: zayıf veri → Fed'in faiz artırma olasılığı düşer → teknoloji hisseleri (faize en duyarlı grup) yükselir ("kötü haber iyi haberdir").
  - Fed'in o hafta toplantısı yok (16 Aralık takviminde FOMC kararı bulunmuyor).
- Bu bir **aday**, kanıtlanmış neden değil: aynı gün başka bir teknoloji haberi olup olmadığı kontrol edilmedi (Gazeteci kredisi bitti).

**Raporda kullanılacak sonuç:** Kör etiketlenen tek vakada (17 Aralık) insan uzmanın ilk adayları yön ve sürpriz testini geçemedi;
iki vakada (10 Aralık, 17 Aralık) beklentiyle aynı gelen verinin hareketi açıklamadığı görüldü;
bu, piyasanın sürprize tepki verdiği fikriyle uyumludur ama kanıtlamaz. Bu, projenin şok tanımıyla (beklenen ve gerçekleşen farkı)
tutarlı bir bulgudur.
