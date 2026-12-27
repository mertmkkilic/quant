# Quant

**Lise matematiğiyle küresel piyasa tahmini ve sapma analizi.**

Quant; Brent petrol, Nasdaq-100 ve ons altın için lise matematiğiyle kurulan basit modellerle fiyat tahminleri çizer ve bu tahminleri sonradan değiştirilemeyecek biçimde dondurur.
Fiyat tahminden belirgin biçimde saptığında sapmayı ölçer, haber kaynaklarından olası nedenleri çıkarır ve bu nedenleri doğrulanmış etiketlerle karşılaştırır.
Amaç fiyatı bilmek değil, tahminin neden tutmadığını ölçülebilir ve denetlenebilir biçimde açıklamaktır.

Canlı pano: <https://mertmkkilic.github.io/quant/>

## Hipotez

> Lise matematiğiyle kurulan basit fiyat modellerinden sapmalar rastgele değildir.
> Bu sapmalar belirli küresel olay kategorileriyle (faiz kararları, jeopolitik olaylar,
> arz şokları vb.) açıklanabilir ve ölçülebilir.

## Ana bulgular

<!-- veri:bulgular -->
| Bulgu | Sonuç |
| --- | --- |
| Geçmiş testi, Brent Petrol (24 çeyrek) | ±1σ kapsama: ham %66,3, kalibre %58,8 (hedef %68,3); ±2σ: ham %96,1, kalibre %88,9 (hedef %95,4); kalibre bant %21,6 daha dar |
| Geçmiş testi, Nasdaq-100 (24 çeyrek) | ±1σ kapsama: ham %71,8, kalibre %63,7 (hedef %68,3); ±2σ: ham %95,6, kalibre %89,0 (hedef %95,4); kalibre bant %21,6 daha dar |
| Geçmiş testi, Altın (ons) (24 çeyrek) | ±1σ kapsama: ham %78,0, kalibre %69,8 (hedef %68,3); ±2σ: ham %98,7, kalibre %97,2 (hedef %95,4); kalibre bant %13,0 daha dar |
| Parmak izi: nedeni kuralla tahmin | 0/7 doğru |
| Navigasyon: doğru kök neden ilk iki rotada | Denetçi'nin incelediği vakalarda 5/6; tüm etiketli vakalarda 6/7 |
| Navigasyon: doğru kök neden birinci rotada | Denetçi'nin incelediği vakalarda 3/6; tüm etiketli vakalarda 4/7 |
<!-- /veri:bulgular -->

Kapsama, fiyatın bant içinde kaldığı günlerin yüzdesidir. Kalibre bant daha dardır, ama Brent ve Nasdaq'ta hedefin altında
kalır: daralmanın bir bedeli vardır. Neden bulma sonuçları az sayıda vakaya dayanır; kesin bir başarı oranı olarak okunmamalıdır.

### Canlı karne

27 Kasım 2026 kapanışında dondurulan, 31 Mart 2027'ye uzanan tahminlerin bugünkü durumu:

<!-- veri:karne -->
| Enstrüman | Son kapanış | v0 z | v1 z | v1 bandı | Mert: hedefe ilerleme | Şok |
| --- | --- | --- | --- | --- | --- | --- |
| Brent Petrol | 87,94 (24 Aralık 2026) | −0,73 | −0,88 | iç bant içinde | −%30,5 | 0 |
| Nasdaq-100 | 28.003,51 (24 Aralık 2026) | +0,49 | +0,51 | iç bant içinde | +%39,0 | 0 |
| Altın (ons) | 3.651,50 (24 Aralık 2026) | +0,24 | +0,04 | iç bant içinde | +%3,3 | 0 |
<!-- /veri:karne -->

z, fiyatın tahmin yolundan kaç standart sapma uzakta olduğudur. "Hedefe ilerleme", başlangıç fiyatından Mert'in hedefine
giden yolun ne kadarının alındığını gösterir; eksi değer fiyatın ters yöne gittiği anlamına gelir. Bu bir ara sonuçtur.

![Geçmiş testinde ham ve kalibre bant kapsaması](data/report_figures/sekil_01_kapsama.png)

![Üç enstrüman arasındaki 60 günlük kayan korelasyon](data/report_figures/sekil_korelasyon.png)

![Nasdaq-100 için dondurulmuş tahminler ve gerçekleşen fiyat](data/report_figures/sekil_canli_NAS100.png)

## Nasıl çalıştırılır

[uv](https://docs.astral.sh/uv/) ve Python 3.12 veya 3.13 gerekir.

```bash
uv sync
uv run pytest -q                                          # testler
uv run python scripts/scorecard.py --label baslangic      # canlı karne ve şekiller
uv run python scripts/track.py --label baslangic          # sapma ve şok takibi
uv run python scripts/backtest.py                         # 2020–2026 geçmiş testi
uv run python scripts/build_readme.py                     # bu sayfadaki tablolar
```

Tüm çıktılar `data/` altına yazılır. Bu sayfadaki tablolar da oradan üretilir.

## Matematik

| Bileşen | Yöntem | Lise karşılığı |
|---|---|---|
| Doğrusal trend | En küçük kareler doğrusu | Doğru denklemi, eğim |
| Üstel trend | ln P üzerine doğru | Logaritma, üstel fonksiyon |
| Sönümlü trend | Eğim her gün φ ile çarpılır | Geometrik dizi toplamı |
| Tahmin bandı | ±σ√h ile genişleyen koni | Standart sapma, karekök |
| Bant kalibrasyonu | Geçmiş oranların ortancası | Ortanca |
| Korelasyon | Pearson katsayısı | İki değişkenli veri |
| En güvenilir neden yolu | −ln(güven) toplamını küçültmek | Logaritma, olasılıkta çarpma |

Temel hesaplar `quant/mathlib/` altında elle yazılmıştır ve `tests/` içinde numpy/scipy sonuçlarıyla karşılaştırılır.

## Dondurulmuş tahminler ve "GitHub noter"

Her tahmin kaydedilirken içeriğinden SHA-256 özeti (hash) hesaplanır. Tahminde tek bir rakam değişirse hash de değişir.
Dosya ve hash 28 Kasım 2026'da bu depoya gönderildi. GitHub burada noter gibi çalışır: tahmin herkese açık bir geçmişte durur
ve sonradan yapılan bir değişiklik bu geçmişte görünür.

Bu yöntem tahminin **değişmediğini** gösterir, doğru olduğunu göstermez. Commit tarihini gönderen bilgisayar yazar; asıl
zaman kanıtı GitHub'ın kendi sunucu kaydıdır (deponun [Activity](https://github.com/mertmkkilic/quant/activity) sayfası).

<!-- veri:hash -->
| Enstrüman | Tahminci | Dosya | SHA-256 |
| --- | --- | --- | --- |
| Brent Petrol | v0 | [`BRENT_2026-11-27_baslangic.json`](data/forecasts/BRENT_2026-11-27_baslangic.json) | `565a6d06a2ad3d9e3c579b70804070093e3d98f6b349eeeb4bd90eb45964a5a9` |
| Brent Petrol | v1 | [`BRENT_2026-11-27_baslangic_v1.json`](data/forecasts/BRENT_2026-11-27_baslangic_v1.json) | `f88405771c1b53184a3ef017caad01042db134cdc5e5854d9194434bb503e62c` |
| Nasdaq-100 | v0 | [`NAS100_2026-11-27_baslangic.json`](data/forecasts/NAS100_2026-11-27_baslangic.json) | `4287273f2971e69c635eab2f4980a3109b1bd6616c51396ce2f8c963af209443` |
| Nasdaq-100 | v1 | [`NAS100_2026-11-27_baslangic_v1.json`](data/forecasts/NAS100_2026-11-27_baslangic_v1.json) | `1886b6873873602ef41c62586c84e92344da51559f2d5eea4af0c7f2284b2dd7` |
| Altın (ons) | v0 | [`XAUUSD_2026-11-27_baslangic.json`](data/forecasts/XAUUSD_2026-11-27_baslangic.json) | `b35010fdb0288c48fea0eed157bf413112af3c35052dfdf72a8bb43f708e1683` |
| Altın (ons) | v1 | [`XAUUSD_2026-11-27_baslangic_v1.json`](data/forecasts/XAUUSD_2026-11-27_baslangic_v1.json) | `513d9fe484d1ff0dcfaafdc4183afaa55b0f17ec7a23d2acbde2411b54432834` |
| Brent Petrol | Mert | [`BRENT_2026-11-28_baslangic.json`](data/forecasts/human/BRENT_2026-11-28_baslangic.json) | `417395ba02face0b525c618b6c4803b7286a3851f54993af8b1dffb77aa01e13` |
| Nasdaq-100 | Mert | [`NAS100_2026-11-28_baslangic.json`](data/forecasts/human/NAS100_2026-11-28_baslangic.json) | `df988f0b8cf9744a1687c264fdb352f9d2621c9c83f2a89aeee480beec0aa02a` |
| Altın (ons) | Mert | [`XAUUSD_2026-11-28_baslangic.json`](data/forecasts/human/XAUUSD_2026-11-28_baslangic.json) | `0aa90113e852c1533ac1db7b4f18f4437861aec8c315f636a238c9dbc2b14223` |
<!-- /veri:hash -->

Hash'leri kendiniz doğrulamak için:

```bash
uv run python -c "from quant.pano.data import frozen_forecasts; print(len(frozen_forecasts()), 'tahminin hash değeri tutuyor')"
```

## Yapay zekâ kullanımı

- **Mert:** fikir, hipotez, kararlar, uzman etiketleri ve kendi fiyat tahminleri.
- **Yazılım ajanı (Claude Code):** kod, testler, veri çekme, tablolar ve şekiller.
- **Baş analist (Claude):** çıktıların yorumu ve etiketlerin denetimi. Notları Mert'in metninden ayrı tutulur, etiketleri değiştirmez.
- **Gazeteci (Claude API):** haber taraması. Güven düzeyini yapay zekâ değil, kaynak türüne bakan kod belirler (`quant/agents/validate.py`).

Yol haritası: [ROADMAP.md](ROADMAP.md). Bu proje bir araştırma çalışmasıdır, yatırım tavsiyesi değildir.
