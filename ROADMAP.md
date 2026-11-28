# Yol Haritası

Son teslim: **31 Mart 2027**

- [x] **Faz 0 · Kurulum** (20–28 Kasım): ortam, repo, temel veri, ilk canlı tahmin (v0) donduruldu
- [ ] **Faz 1 · Veri ve matematik** (24 Kasım – 7 Aralık)
  - [x] Model v1: sönümlü trend, "trend yok" rakibi, 4 noktalı sınav, piyasa beklentisi oynaklığı, ±1σ/±2σ bant
  - [x] İnsan tahmini dondurma ve karşılaştırma grafiği
  - [x] Gizli anahtar koruma testi
  - [x] Yedekli veri çekme ve yerel önbellek
  - [ ] SQLite veri katmanı
  - [ ] Sinüs döngüsü (mevsimsellik)
- [ ] **Faz 2 · Sapma motoru** (8–21 Aralık): kümülatif sapma + anlık şok (1/5 günlük z-skoru), epizodlar, parmak izi, ara duraklar; arayüz iskeleti ve 4 grafik
- [ ] **Faz 3 · Olay katmanı** (22 Aralık – 4 Ocak): ekonomik takvim, Sürpriz Ölçer
  - [ ] 2 Ocak: Q1 2027 tahmini dondurulur
- [ ] **Faz 4 · Yapay zeka yorumcu** (5–25 Ocak): kural + yapay zeka katmanı, kaynak gösterme, çelişki tespiti
- [ ] **Faz 5 · Geçmiş testi** (26 Ocak – 15 Şubat): 2015–2026 çeyreklik test, bant kalibrasyonu (opsiyon oynaklık primi), bulgular
- [ ] **Faz 6 · Arayüz ve rapor** (16 Şubat – 1 Mart): final arayüz, PDF rapor motoru
- [ ] **Faz 7 · Sağlamlaştırma** (2–15 Mart): GitHub Actions, günlük fiyat arşivi, dokümantasyon, metodoloji belgesi
- [ ] **Tampon** (16–31 Mart)

## Dondurulmuş tahminler (27 Kasım 2026 kapanışından, ufuk 31 Mart 2027)

| | Son kapanış | v0 (naif) | v1 | Mert (%90 aralık) |
|---|---|---|---|---|
| Brent | 95.44 | 110.95 · üstel | 107.53 · doğrusal | 120 (111–123) |
| Nasdaq-100 | 26,726 | 28,512 · doğrusal | 26,726 · trend yok | 30,000 (28,600–31,400) |
| Altın | 3,640 | 3,380 · doğrusal | 3,640 · trend yok | 4,000 (3,900–4,150) |
