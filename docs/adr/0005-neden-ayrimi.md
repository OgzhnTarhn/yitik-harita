# ADR 0005: Hatanın nedeni nasıl etiketlenir ve ölçülür

Tarih: 2026-12-28. Durum: kabul edildi. Bu metin, neden ayrımı ölçülmeden önce yazıldı.

## Soru

Sistem konumu bulamayınca ya da yanılınca nedeni söyleyebiliyor mu? Aday nedenler: harita değişmiş, yer dokusuz, görüntü
bozuk, yanlış eşleşme.

## Etiket

Nedeni kimse elle işaretlemedi. Onun yerine aynı kare, tek bir koşul değiştirilerek yeniden denendi. "Başarısız", konum
bulunamadı ya da hata 25 m'yi aştı demektir. Sıra önemlidir, ilk tutan kural geçerlidir:

| Etiket | Kural |
|---|---|
| Görüntü bozuk | Bozulmuş kare eski haritada başarısız, aynı karenin temiz hâli başarılı |
| Dokusuz | Temiz kare, drone'un kendi mozaiğinde bile başarısız |
| Harita değişmiş | Temiz kare eski haritada başarısız, olay sonrası uydu haritasında başarılı |
| Yanlış eşleşme | Temiz kare iki uydu haritasında da başarısız, drone'un kendi mozaiğinde başarılı |

Olay sonrası uydu haritası olmayan bölgeler etikete girmez, çünkü "değişmiş" ile "yanlış eşleşme" ayrılamaz.

**Etiketin kusuru:** iki uydu haritasındaki başarı farkı değişimden değil, çekim açısından ya da rastlantıdan da doğabilir.
Bunun ölçüsü olarak ters durum da sayılır: eski haritada başarılı, olay sonrası haritada başarısız kare oranı. Bu oran
"değişmiş" oranına yakınsa etiket değişimi göstermiyor demektir ve sonuç böyle yazılır.

## Yöntem ve ölçü

- Girdi yalnız uçuşta bilinen sayılardır: eşleşme geometrisi, karenin ve bulunan harita parçasının görünüşü. Etiket kuralında
  kullanılan öteki harita sonuçları girdi değildir.
- Çok sınıflı lojistik regresyon, bölge grupları ve sınıflar eşit ağırlıkta. Her grup, o grup görülmeden eğitilen modelle ölçülür.
- Karşılaştırma tabanı: (1) hep en sık sınıfı söylemek, (2) iki eşikli elle kural: kare netliği düşükse "görüntü bozuk",
  düz hücre oranı yüksekse "dokusuz", kalanlar "harita değişmiş".
- Ana sayı sınıf ortalamalı F1; aralığı bölge grupları yeniden örneklenerek bulunur. Karışıklık tablosu tam verilir.

## Karar kuralı

Neden ayrımı ikincil hedeftir, geçme kapısı yoktur. Arayüz modeli yalnız şu koşulda kullanır: sınıf ortalamalı F1 iki tabandan
da yüksek ve farkın %95 aralığı sıfırın üstünde. Tutmazsa arayüz tek neden söylemez, yalnız ölçülen belirtileri gösterir.
Bir sınıfta 20'den az örnek varsa o sınıf modele girmez ve bu yazılır.
