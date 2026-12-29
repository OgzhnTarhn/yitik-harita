# 0011 Türkiye testi nasıl ölçülecek

Tarih: 29 Aralık 2026. Ölçümden önce yazıldı.

## Ne ölçülecek

Sekiz mozaik, dört grup (Antakya çevresi 5, Kahramanmaraş, İslahiye, Osmaniye). Elde yalnız deprem **öncesi** haritalar var; Maxar'ın
deprem sonrası görüntüsü indirilmedi. Bu yüzden test yalnız şunu sorar: donmuş sistem, depremden önceki haritayla nasıl davranıyor?
Onarım ve güncel harita karşılaştırması Türkiye'de ölçülmez.

- Eşleştirici ALIKED + LightGlue, ayarlar geliştirmedeki gibi. Güven paketi 16 geliştirme grubunun hepsiyle eğitilir; Türkiye verisi
  eğitime, ayara ya da eşik seçimine girmez.
- Tek kare: bölge başına aynı sayıda kare, 25 m başarı, kabul (hata sınırı ≤ 25 m), yanlış güven, koşullu yanlış güven.
- Uçuş: 800 m, beş yöntem; ilk 200 m yakınsama payıdır (Faz 3 ile aynı).
- Referansı ölçülemeyen harita ana tabloya girmez, ayrıca 50 m sınırıyla verilir (ADR 0002).
- Osmaniye 31 km² olduğu için kutusunun ortasındaki en çok 2×2 km kullanılır. Yer, görüntüye bakmadan seçildi.

## Beklenti

ADR 0001'deki gibi: eski haritada kullanılabilirlik düşer, yanlış güven afet yaşamamış geliştirme gruplarındakinden yüksek olur
(oradaki değerler: kullanılabilirlik 0,524, yanlış güven 0,003).

## Kurallar

- Kod etiketlenir, sonra bir kez ölçülür. `scripts/sakli_turkiye.py` etiketsiz ya da değiştirilmiş kodla ve sonuç dosyası varken çalışmaz.
- Yarıda kalan koşu, bitmiş bölgeyi yeniden ölçmeden sürer.
- Sonuç ne olursa olsun yazılır; sonrasında yöntem ya da eşik değiştirilmez.
- Dört grup olduğu için raporda aralık kullanılmaz, grup değerleri tek tek yazılır.
