# 4. Pres Yatırım Kararı: Fason mu, Yeni Pres mi, Önce Verimlilik mi? (Python)

**İş sorusu:** Kapasitesi dolan soğuk dövme hattı için yeni pres alınmalı mı? Alınacaksa ne zaman?

**Etkileşimli sürüm:** [aliberk.cv/yatirim-karari.html](https://aliberk.cv/yatirim-karari.html): yatırım komitesi notu; büyüme, pres fiyatı ve sermaye maliyeti değiştikçe not baştan hesaplanır.

> Kırak Metal kurgusal bir imalat şirketi; veriler eğitim için üretildi, pres fiyatı ve verimlilik maliyeti varsayım. Model yapay zekâ desteğiyle kuruldu; soruyu, seçenekleri ve kararı ben belirledim.

## Sonuç

Soğuk dövme hattı 2026'yı kapasitesinin %98'iyle kapatıyor; talep (makine saati) 2024–2026 arasında yılda %12 büyüdü. 2027–2034, vergi sonrası toplam maliyetin bugünkü değeri:

| Yol | Pres | Yıllık %12 büyümede | %8 büyümede | Büyüme yoksa |
| --- | --- | --- | --- | --- |
| A Hiç alma (fason, sonra kaçan satış) | yok | 16,68 M₺ | 9,62 M₺ | 0,83 M₺ |
| B Şimdi al | 2027 | 15,38 M₺ | 9,31 M₺ | 5,83 M₺ |
| C En iyi yılda al | 2028 / 2029 | 15,02 M₺ | 8,59 M₺ | A ile aynı |
| **D Önce verimlilik, pres gerekirse en iyi yılda** | **2029** / 2030 / yok | **14,08 M₺** | **7,86 M₺** | **0,52 M₺** |

**Öneri:** Şimdi değil. Önce P2 presinde SMED ve OEE %75 → %78 (450 bin ₺, [Üretim Kokpiti](https://github.com/aliberkkirak/kirak-uretim-kokpiti)'ndeki İE-26-118), pres 2029'da. Bu yol şimdi almaktan 1,3 milyon ₺ ucuz.

**Kararı ne değiştirir:**
- Şimdi almak ancak yıllık büyüme %7,3'ü geçerse hiç almamaktan ucuz.
- Verimlilik çalışmasından sonra pres ancak büyüme %5,1'i geçince gerekli.
- %12 büyümede şimdi almak, pres 8,5 M₺'nin altındaysa hiç almamaktan ucuz.
- Model kaçan satışı yalnız katkı payıyla ölçüyor; giden müşterinin sonraki siparişleri hesapta yok. Bu, kararı presten yana çevirebilecek en büyük eksik.

## Varsayımlar

- Talep: soğuk dövme ürünlerinin satış adedi × çevrim süresi (`veri/`); 2026 Ocak–Ekim, 2025'in yıl sonu oranıyla tamamlandı.
- Kapasite: pres başına 2 vardiya × 250 gün × 480 dk × (1 − %7 planlı duruş) × OEE %75 = 2.790 saat/yıl.
- Yük %92'yi aşınca fazlası fasona gider (saat başı 400 ₺ ek maliyet); eşik ve prim [Üretim Planlama](https://github.com/aliberkkirak/kirak-uretim-planlama) projesindeki doğrusal programdan ayarlandı. Fasoncu en çok 2.080 saat/yıl alır; fazlası kaçan satış (saat başı katkı payı 771 ₺).
- Pres 7 M₺, bakım %3/yıl, vergi amortismanı 10 yıl, ekonomik ömür 15 yıl (2034 sonunda piyasa değeriyle satılmış sayılır), vergi %25, enflasyon %25, WACC %33,9.

## Çalıştırma

```
pip install -r requirements.txt
python yatirim.py
```

`ciktilar/yatirim.json` varsayımları ve kontrol değerlerini, `hic_alma.csv` "hiç alma" yolunun yıl yıl kapasite tablosunu içerir. Sitedeki JavaScript modeli aynı hesabı yapar; kontrol değerleriyle birebir tutuyor.
