# Yol Haritası

Son teslim: **31 Mart 2027**

- [x] **Faz 0 · Kurulum** (20–28 Kasım): ortam, repo, temel veri, ilk canlı tahmin (v0) donduruldu
- [ ] **Faz 1 · Veri ve matematik** (24 Kasım – 7 Aralık)
  - [x] Model v1: sönümlü trend, "trend yok" rakibi, 4 noktalı sınav, piyasa beklentisi oynaklığı, ±1σ/±2σ bant
  - [x] İnsan tahmini dondurma ve karşılaştırma grafiği
  - [x] Gizli anahtar koruma testi
  - [x] Yedekli veri çekme ve yerel önbellek
  - [x] ~~SQLite~~ → git-dostu CSV/JSON depolama (her değişiklik commit geçmişinde görünür)
  - [ ] Vadeli kontrat geçiş (roll) düzeltmesi: BZ=F/GC=F geçiş günlerinde sahte sıçramalar (2 Kasım Brent vakası)
  - [ ] Sinüs döngüsü (mevsimsellik)
- [ ] **Faz 2 · Sapma motoru**
  - [x] Kümülatif sapma + anlık şok (1/5 günlük z), epizodlar, yön değişince bölme, parmak izi
  - [x] Geriye dönük deneme (31 Ağustos 2026) ve ilk etiketli vaka seti
  - [ ] Arayüz iskeleti ve 4 grafik
- [ ] **Faz 3+4 · Ajan katmanı** (Aralık – Ocak)
  - [x] Navigasyon motoru: kök neden → kanal → tetikleyici, en güvenilir yol (−ln güven)
  - [x] Deneme: Gazeteci A (hikâyeler), Gazeteci B (günlük olaylar), Denetçi → parmak izi 0/7, navigasyon 3 ONAY + 1 doğru neden
  - [ ] Gazeteci şeması: olay → olay bağlantıları (çok halkalı kanallar), aynı olayın tekilleştirilmesi
  - [ ] Navigasyonda yön kontrolü (olumsuz haber yükselişi açıklayamaz), seans içi zamanlama, şirket vs sektör ayrımı
  - [ ] Parmak izine tahvil faizi ve dolar endeksi; "zorunlu satış / marjin çağrısı" örüntüsü
  - [ ] Kaynak tarihi = olay tarihi kontrolü; endeks/kontrat uyumsuzluğu kaydı (Composite vs NDX, spot vs vadeli)
  - [ ] Olay merkezli analiz: olay öncesi / günü / sonrası fiyat tepkisi
  - [ ] Claude API ile günlük otomatik Gazeteci, Baş Analist, Denetçi (API anahtarı gerekli)
  - [ ] 2 Ocak: Q1 2027 tahmini dondurulur
- [ ] **Faz 5 · Geçmiş testi** (26 Ocak – 15 Şubat): 2015–2026 çeyreklik test, bant kalibrasyonu (opsiyon oynaklık primi), bulgular
  - [ ] **İleri seviye ek (Mert'e bu aşamada HATIRLAT):** GARCH oynaklık modeli ve Kalman filtresi, lise modelleriyle aynı geçmiş testinde. Soru: "Üniversite matematiği lise matematiğinden ne kadar daha iyi tahmin ediyor?"
  - [ ] Eksik lise matematiği: bant kalibrasyonu (kapsama oranı), tahmin karnesi (v0 / v1 / insan), 60 günlük korelasyon, olay pencereleri, sinüs döngüsü, türev ile trend kırılması, Sürpriz Ölçer
- [ ] **Faz 6 · Arayüz ve rapor** (16 Şubat – 1 Mart): final arayüz, PDF rapor motoru
- [ ] **Faz 7 · Sağlamlaştırma** (2–15 Mart): GitHub Actions, günlük fiyat arşivi, dokümantasyon, metodoloji belgesi
- [ ] **Tampon** (16–31 Mart)

## Dondurulmuş tahminler (27 Kasım 2026 kapanışından, ufuk 31 Mart 2027)

| | Son kapanış | v0 (naif) | v1 | Mert (%90 aralık) |
|---|---|---|---|---|
| Brent | 95.44 | 110.95 · üstel | 107.53 · doğrusal | 120 (111–123) |
| Nasdaq-100 | 26,726 | 28,512 · doğrusal | 26,726 · trend yok | 30,000 (28,600–31,400) |
| Altın | 3,640 | 3,380 · doğrusal | 3,640 · trend yok | 4,000 (3,900–4,150) |
