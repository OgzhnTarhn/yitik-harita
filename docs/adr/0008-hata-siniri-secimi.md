# ADR 0008: Hata sınırı yöntemi

Tarih: 28 Aralık 2026. Kaynak: `results/faz4_sinir.json` (16 grup, 1616 kare, eski harita, her grup dışarıda bırakılarak).

## Ölçülen

| Yöntem | Ortalama aşım | En kötü grup | Afetsiz bölgede kullanılabilirlik | Yanlış güven | Ölçüt |
|---|---|---|---|---|---|
| Sabit yarıçap | 0,149 | 0,483 | 0,591 | 0,039 | Tutmadı |
| Kare düzeyinde konformal | 0,155 | 0,481 | 0,529 | 0,004 | Tutmadı |
| Bölge riski, iç nokta sayısı | 0,150 | 0,422 | 0,529 | 0,004 | Tutmadı |
| Bölge riski, doğrusal ölçek | 0,147 | 0,386 | 0,524 | 0,006 | **Tuttu** |

Ölçüt (ADR 0001): ortalama aşım ≤ 0,20, en kötü grup ≤ 0,40, kullanılabilirlik ≥ 0,50.

## Karar

Doğrusal ölçekli bölge riski kullanılır, çünkü ölçütü geçen tek yöntem odur.

Danışılan bağımsız model (Gemini) iç nokta sayısına dayanan yöntemi önerdi: daha sade, afet bölgesinde yanlış güveni daha düşük
(0,003'e karşı 0,008). Bu öneri alınmadı. Ölçütü geçemeyen bir yönteme sonucu gördükten sonra dönmek ölçütü gevşetmek olurdu.
İkinci danışman (Antigravity Claude) kotası dolduğu için dinlenemedi.

## Bu sonucun taşımadığı anlam

- **Üstünlük kanıtı değildir.** 0,386 ile 0,422 arasındaki fark tek bir grubun örnekleme gürültüsü içinde; dört yöntemden en iyisi
  seçildi. Rapora "ölçütü geçen tek yöntem, kıl payı" diye yazılır.
- **Aşım bütün karelerde sayılır.** Yalnız cevap verilen karelerde ortalama aşım 0,249'dur, yani cevap varken "%80 tutar" denemez.
- **En kötü grup (ke-ruai) küçük hatalarda aşıyor.** Orada medyan sınır 2,7 m; referansın kendi belirsizliği de 2-3 m. 25 m
  kararını etkileyen yanlış güven aynı grupta 0,003.
- Ardışık kareler bağımsız değildir; bu ölçüm tek kareler içindir, uçuş ayrıca ölçülür.

## Öğrenilmiş güven puanı

Yazılı kural sağlandı: AURC farkı -0,0017, %95 aralık [-0,0036, -0,0003]. Puan parçacık filtresinde ölçüm ağırlığı olarak kalır.
Fark iç nokta sayısının yüzde birinden küçüktür; pratikte ikisi eşdeğerdir ve öyle yazılır.
