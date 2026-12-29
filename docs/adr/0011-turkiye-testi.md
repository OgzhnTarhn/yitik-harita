# 0011 Türkiye testi nasıl ölçülecek

Tarih: 29 Aralık 2026. Ölçümden önce yazıldı.

## Ne ölçülecek

Yedi mozaik, dört grup (Antakya çevresi 4, Kahramanmaraş, İslahiye, Osmaniye). Elde yalnız deprem **öncesi** haritalar var; Maxar'ın
deprem sonrası görüntüsü indirilmedi. Bu yüzden test yalnız şunu sorar: donmuş sistem, depremden önceki haritayla nasıl davranıyor?
Onarım ve güncel harita karşılaştırması Türkiye'de ölçülmez.

- Eşleştirici ALIKED + LightGlue, ayarlar geliştirmedeki gibi. Güven paketi ana tablodaki 16 geliştirme grubunun hepsiyle eğitilir; Türkiye verisi
  eğitime, ayara ya da eşik seçimine girmez.
- Tek kare: bölge başına aynı sayıda kare, 25 m başarı, kabul (hata sınırı ≤ 25 m), yanlış güven, koşullu yanlış güven.
- Uçuş: 800 m, beş yöntem; ilk 200 m yakınsama payıdır (Faz 3 ile aynı).
- Referansı ölçülemeyen harita ana tabloya girmez, ayrıca 50 m sınırıyla verilir (ADR 0002).
- Kenarı 2 km'yi aşan mozaiğin kutusunun ortasındaki 2×2 km kullanılır; bu yalnız Osmaniye'yi (31 km²) etkiler. Yer, görüntüye
  bakmadan seçildi.

- Sekizinci mozaik (narlica) hizalama aşamasında elendi: uydu görüntüsü mozaiğin %76'sını kaplıyor, geliştirme bölgelerinde
  uygulanan kural en az %90 istiyor. Karar konum bulma çalıştırılmadan, geliştirmedeki kuralla verildi.

## Beklenti

ADR 0001'deki gibi: eski haritada kullanılabilirlik düşer, yanlış güven afet yaşamamış geliştirme gruplarındakinden yüksek olur
(oradaki değerler: kullanılabilirlik 0,524, yanlış güven 0,003).

## Kurallar

- Kod etiketlenir, sonra bir kez ölçülür. `scripts/sakli_turkiye.py` etiketsiz ya da değiştirilmiş kodla ve sonuç dosyası varken çalışmaz.
- Yarıda kalan koşu, bitmiş bölgeyi yeniden ölçmeden sürer.
- Sonuç ne olursa olsun yazılır; sonrasında yöntem ya da eşik değiştirilmez.
- Dört grup olduğu için raporda aralık kullanılmaz, grup değerleri tek tek yazılır.

## Bağımsız inceleme (Gemini), ölçümden önce

On bulgunun hepsi işlendi. Önemlileri: betik artık bütün bölgeler hazır değilse, eğitim verisi 16 grup değilse ya da saklı veri içeriyorsa
başlamıyor; erişim günlüğü yarıda kalan koşunun sürmesini engellemiyor; uçuş sonucu da grup grup yazılıyor; kabul sayısı oranın yanında
duruyor (birkaç karelik paydadan çıkan yüzde yanıltmasın diye); ara sonuçlar etikete göre ayrı klasörde.
