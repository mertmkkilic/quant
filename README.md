# Quant

**Lise matematiğiyle küresel piyasa tahmini ve sapma analizi.**
*Global market forecasting and deviation analysis with high-school mathematics.*

Quant; Brent petrol, Nasdaq-100 ve ons altın için basit matematiksel modellerle
çeyreklik fiyat tahminleri çizer, bu tahminleri **dondurur** ve piyasa tahminden
saptığında sapmanın nedenini analiz edip kaydeder.

Amaç fiyatı doğru tahmin etmek değil, **tahminin neden tutmadığını açıklamak**
ve küresel piyasaları yöneten faktörleri ölçülebilir şekilde öğrenmektir.

## Hipotez

> Lise matematiğiyle kurulan basit fiyat modellerinden sapmalar rastgele değildir.
> Bu sapmalar belirli küresel olay kategorileriyle (faiz kararları, jeopolitik olaylar,
> arz şokları vb.) açıklanabilir ve ölçülebilir.

## Kurulum

```bash
uv sync
uv run pytest
```

## Tahmin dondurma

```bash
uv run python scripts/freeze_forecast.py --label baslangic --end 2027-03-31
```

Dondurulan her tahmin `data/forecasts/` altına JSON ve PNG olarak yazılır, SHA-256
parmak izi taşır ve git'e commit edilir. Böylece tahminin sonradan değiştirilmediği
herkes tarafından doğrulanabilir.

## Matematik

| Bileşen | Yöntem | Lise karşılığı |
|---|---|---|
| Doğrusal trend | En küçük kareler doğrusu | Doğru denklemi, eğim |
| Üstel trend | ln P üzerine doğru | Logaritma, üstel fonksiyon |
| Model seçimi | Son 63 günde en düşük ortalama mutlak hata | Ortalama, mutlak değer |
| Tahmin bandı | ±2σ√h genişleyen koni | Standart sapma, karekök |

Tüm matematik `quant/mathlib/` altında elle yazılmıştır ve `tests/` içinde
numpy/scipy sonuçlarıyla karşılaştırılarak doğrulanır.

Yol haritası: [ROADMAP.md](ROADMAP.md)
