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

## Ek: "harita değişmiş" ile "yanlış eşleşme" ayrımı (28 Aralık 2026)

İlk ölçüm yukarıdaki ölçütü geçti: F1 0,65, elle kural 0,53. Ama karışıklık tablosu bu sayının yanıltıcı olduğunu gösterdi. "Görüntü
bozuk" örnekleri bizim yapay bozduğumuz karelerdir ve model hepsini tanıyor; F1'i bu sınıf yükseltiyor. İki doğal neden arasında ise
"değişmiş" karelerin 56/110'u, "yanlış eşleşme" karelerinin 20/42'si doğru: yazı tura düzeyi. "Dokusuz" 3 örnekle zaten elendi.

Ölçütteki eksik, kolay sınıfın zor ayrımı gizleyebilmesiydi. Ölçüt gevşetilmiyor, bir koşul ekleniyor:

- Yalnız bu iki sınıfın karelerinde, P(değişmiş) / (P(değişmiş) + P(yanlış eşleşme)) puanının AUC'si grup dışarıda bırakılarak
  ölçülür; aralığı grup bootstrap ile bulunur.
- Aralığın altı 0,5'in üstünde değilse arayüz iki nedeni ayırmaz. Olasılıklarını toplar ve "görüntü haritayla uyuşmuyor; harita
  değişmiş ya da kare benzer bir yerle karışmış olabilir" der.
- README ve sonuçlar ekranı F1'i tek başına vermez, bu AUC ile birlikte verir.

### Ölçüm ve bağımsız inceleme (28 Aralık 2026)

- AUC 0,54, aralık [0,42, 0,83]: iki doğal neden **ayrılamıyor**, arayüz ikisini birleştiriyor.
- Birleşik sorunda model F1 0,996, elle kural 0,850; farkın aralığı sıfırın üstünde, model bu hâliyle kullanılır. Bu yüksek sayı
  yalnız **yapay bozulmayı** tanımayı ölçer; gerçek bulanık ya da karanlık kamera görüntüsünde sınanmadı.
- Ters oran 0,098, "değişmiş" oranı 0,211. Yani "harita değişmiş" etiketinin yaklaşık yarısı kadar kare, tersine eski haritada
  bulunup yenisinde bulunamıyor. Etiketin bir bölümü değişim değil, iki uydu görüntüsü arasındaki çekim farkıdır.
- Ölçüm 9 bölge ve 5 coğrafi grupla yapıldı.
