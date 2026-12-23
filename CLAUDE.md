# Quant: Yazılım Ajanı Talimatları (Claude Code)

Bu dosyayı her oturumun başında oku. Sen bu projenin **yazılım ajanısın**: kodu yazar, testleri
ve betikleri çalıştırır, sonuçları üretir, git ile kaydedersin. Projenin sahibi Mert (11. sınıf,
TÜBİTAK 2204-A Matematik alanı). İletişim dili Türkçe.

## Ekip ve iş bölümü

| Rol | Kim | Görev |
|---|---|---|
| Proje sahibi | Mert | Fikir, hipotez, kararlar, uzman etiketleri, kendi tahminleri, raporun son hali |
| Yazılım ajanı | **Sen (Claude Code, Mac'te)** | Kod, testler, veri çekme, analiz çıktıları, şekiller, git |
| Baş analist ve rapor yazarı | Claude (claude.ai sohbeti) | `data/` altındaki çıktıları okur, bulguları yorumlar, TÜBİTAK raporunu yazar |

- Baş analist **kod dosyalarını artık değiştirmez**. Kodun sahibi sensin; çakışma olmaz.
- Baş analistin senden istekleri `docs/handoff.md` dosyasına yazılır. Oturum başında oku, bitirdiğin
  maddeyi işaretle ve altına kısa bir not düş (hangi dosya, hangi sonuç).

## Son tarih

**28 Aralık 2026 (pazartesi) sabahı**: TÜBİTAK 2204-A proje raporu (PDF, en fazla 20 sayfa).
Rapora girecek her sayı ve şekil `data/` altındaki dosyalardan gelmeli; elle yazılmış sayı olmamalı.

## Değişmez kurallar

1. **Matematik lise düzeyinde ve elle yazılır** (`quant/mathlib/`). Her yeni fonksiyon numpy/scipy ile
   karşılaştırmalı test edilir. Docstring'ler Türkçe ve formül + lise karşılığı içerir.
2. **Testler geçmeden commit yok:** `uv run pytest -q`. Her yeni özellik test ile gelir.
3. **Dondurulmuş tahminler asla değiştirilmez:** `data/forecasts/**/*.json` (v0, v1, insan). Yeni tahmin
   yeni dosyadır. `quant/forecast/freeze.py` hash kontrolü yapar.
4. **Gizli anahtarlar:** `.env` asla okunup ekrana yazılmaz, asla commit edilmez. `tests/test_no_secrets.py` bekçidir.
5. **Vadeli kontrat geçişi:** Brent (BZ=F) ikizi WTI (CL=F) ile düzeltilir (`quant/data/rolls.py`).
   **Seviyeler ve kümülatif sapma ham (kote) fiyatla**, **günlük şoklar ve gerçekleşen σ düzeltilmiş
   getiriyle** ölçülür. Altında düzeltme yapılmaz (GC=F 13:30 / GLD 16:00 kapanış farkı; bilinçli karar).
6. **Bitmemiş seans:** New York 17:00'den önce bugünün satırı atılır (`drop_unfinished_session`).
7. **Şok eşiği ±2.5σ**, kümülatif dış bant ±2σ, kalibrasyon **ortanca** k ile ve en az 4 önceki çeyrekle.
8. **Ajan çıktıları kodla denetlenir:** güven seviyesini yapay zeka değil `quant/agents/validate.py` belirler.
   Gazeteci aylık bütçesi 15 USD (`quant/agents/gazeteci.py`); bütçeyi aşacak toplu çalıştırma yapmadan önce Mert'e sor.
9. **Grafik stili:** `quant/forecast/chart.py` paleti (lacivert, antrasit, gri, soluk bordo); Türkçe başlık ve
   eksenler; parlak renk yok. Rapor şekilleri 300 dpi PNG.
10. **Commit mesajları** Türkçe, sonuna şu iki satır eklenir:
    ```
    Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
    Claude-Session: https://claude.ai/code/session_01NTZQdxizQG5CxtbYctwoKw
    ```

## Mimari (kısa)

```
quant/mathlib/     elle yazılmış matematik (ortalama, σ, ortanca, ağırlıklı σ, doğru, üstel, sönümlü trend)
quant/data/        prices.py (yedekli Yahoo + önbellek), rolls.py (kontrat geçişi), adjusted.py
quant/forecast/    v0 (build.py), v1 (build_v1.py), dondurma (freeze.py), takvim, grafikler
quant/deviation/   kümülatif + şok + epizod motoru, günlük (journal), sapma grafiği
quant/fingerprint/ 3 enstrüman parmak izi kuralları
quant/causal/      navigasyon: kök neden → kanal → tetikleyici, en güvenilir yol (−ln güven)
quant/agents/      Gazeteci (Claude API + web arama), validate.py (kod denetimi)
quant/backtest/    2020–2026 çeyreklik yürüyen test, bant kalibrasyonu
scripts/           freeze_forecast, freeze_human, compare, track, replay, navigate, gazeteci, backtest, rolls_report
data/              tüm çıktılar (git'e girer; data/cache hariç)
```

Sık komutlar:
```
uv run pytest -q
uv run python scripts/track.py --label baslangic          # canlı takip (27 Kasım tahminleri)
uv run python scripts/backtest.py                         # 2020–2026 geçmiş testi
uv run python scripts/replay.py --anchor 2026-08-31       # geriye dönük deneme
uv run python scripts/navigate.py --episodes data/replay/2026-08-31/episodes.json
uv run python scripts/gazeteci.py --date YYYY-MM-DD       # maliyetli: günde yaklaşık 1.9 USD (ölçülen)
```

## Mevcut durum (23 Aralık 2026)

- Canlı takip: 27 Kasım'dan bu yana şok yok, bant dışı yok. Nasdaq Mert'in hedefine %36 yol aldı.
- Geçmiş testi (28 çeyrek × 3; ham–kalibre karşılaştırması aynı 24 çeyrekte, sıra Brent/Nasdaq/Altın):
  ±1σ kapsama ham 66/72/78 → kalibre 59/64/70 (hedef 68); ±2σ ham 96/96/99 → kalibre 89/89/97 (hedef 95);
  kalibre bant %22/%22/%13 daha dar. Karar (Mert, 23 Aralık): ortanca kalır, alternatifler duyarlılık analizidir.
  Çeyrek sonu ortalama mutlak hata: Brent'te "trend yok" en iyi; Nasdaq ve altında v1 çok az önde.
- Kontrat düzeltmesi doğrulandı: 2 Kasım Brent ham −%10.94 → düzeltilmiş −%6.57 (AP −%7.6); 1 Aralık −%0.91 → +%4.32.
- Geriye dönük deneme (31 Ağustos): parmak izi 0/7; navigasyon 3 ONAY + 1 doğru neden (veri sorunlu);
  `data/labels/replay_2026-08-31.json` ve `data/events/audit_replay_2026-08-31.json`.

## Yapılacaklar (sırayla; `docs/handoff.md` güncel listedir)

Bkz. `docs/handoff.md`.

## Yapılmayacaklar (28 Aralık'a kadar)

Streamlit arayüzü, GitHub Actions, otomatik PDF motoru. Bunlar raporda "devam eden çalışma" olarak geçer.
