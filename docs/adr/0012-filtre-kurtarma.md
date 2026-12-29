# ADR 0012: Uçuş filtresi kendini kurtarsın

Tarih: 30 Aralık 2026. Ölçütler ve ölçüm biçimi, yeni uçuşlar ölçülmeden yazıldı ve commit edildi.

## Sorun

Filtre bütün parçacıklarını yanlış yere toplayınca oradan çıkamıyor. Keşif ölçümünde emin ama yanlış karelerin çoğu birkaç uçuştan
geldi (`docs/rapor/yol-haritasi.md`). Kodda bir kurtarma yolu hazır ama kapalı: her ölçümden sonra parçacıkların küçük bir payı, güven
paketinin verdiği olasılıklarla o karenin adaylarına dağıtılıyor.

## Denenecek değişiklik

`rastgele_oran` varsayılanı Python ve C++'ta 0'dan 0,02'ye çıkar. Başka ayar değişmez. 0,02 keşif verisinde seçildi; bu yüzden
kabul ölçümü o veride yapılmaz.

## Ölçüm

- **Yeni uçuşlar:** aynı bölgelerde, daha önce üretilmemiş tohumlarla üçer yörünge (uçuş no 3, 4, 5). Eski harita, ALIKED + LightGlue.
  Güven paketi, uçuşun grubu dışarıda bırakılarak eskisi gibi eğitilir. Türkiye verisi kullanılmaz.
- **Eşli karşılaştırma:** her uçuş iki ayarla da, aynı üç filtre tohumuyla koşulur. İlk 10 kare önceki gibi sayılmaz.
- **Birleştirme:** önce coğrafi grup içinde, sonra gruplar arasında ortalama. Kontrol (değişmemiş) ve değişmiş yerler ayrı verilir.
- **Emin:** iki standart sapma 25 m'yi geçmiyor. **Emin ama yanlış:** emin ve hata 25 m'den büyük; bütün karelere bölünür.
- **Kapalı döngü:** Faz 6'daki altı çiftin eski ve onarılmış haritalı 60 uçuşu, yeni ayarlı motorla yeniden koşulur.

## Kapı (hepsi tutmalı)

| # | Ölçüt | Sınır |
|---|---|---|
| 1 | Emin ama yanlış kare, iki rolde ayrı ayrı | en çok %1 |
| 2 | 25 m içindeki karenin şimdiki ayara göre düşüşü, iki rolde ayrı ayrı | en çok 4 puan |
| 3 | Emin olunan kare, iki rolde ayrı ayrı | en az %70 |
| 4 | C++ filtresi Python'un altın verisini geçer; ikisi de yanlış yere toplanmışken kurtulma testini geçer | geçer |
| 5 | Kapalı döngüde hedefe varan uçuş, iki haritanın her birinde | 30 uçuşta en az 29, yanlış varış 0 |

3 ve 5 yol haritasında yoktu, ölçümden önce eklendi. Kurtarma filtrenin bildirdiği belirsizliği büyütüyor; araç belirsizlik 50 m'yi
geçince durduğu için gereksiz duruşa yol açabilir.

## Sonucu okuma kuralı

- Kapı tutmazsa nedeni ölçülür, **bir** düzeltme turu yapılır ve o tur yine yeni tohumlarla (uçuş no 6, 7, 8) sınanır. O da tutmazsa
  varsayılan 0'da kalır ve olumsuz sonuç yazılır.
- Şimdiki ayar da yeni uçuşlarda 1. ölçütü geçerse, ölçüm "kurtarma işe yaradı" demeye yetmez; bu açıkça yazılır.

## Sınırı

Yörüngeler yeni, yerler aynı. Sonuç yeni bir yere genellenmez. Uçuş ölçümünde arama, filtrenin konumuna değil önceden üretilmiş
gürültülü konuma ortalanıyor; filtrenin aramayı yönlendirdiği durum yalnız kapalı döngüde sınanıyor.
