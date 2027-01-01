# ADR 0020: Pusula hatası ve arazi eğimi

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

Pusula birkaç derece sapabilir. Harita varken bu fark edilmez; harita bitince yol hesabı yanlış yöne gider. Planda "haritayla eşleşen karelerden pusulayı
düzelt" işi vardı. İkinci soru arazi: sistem yeri düz sayıyor; bunun gerçek karelerdeki bedeli bilinmiyor.

## Geliştirme uçuşlarında görülen (kanıt değil)

77 uçuşta, pusulada sabit 5° hatayla denendi; harita kesildikten sonra 500 m düz gidildi.

- **Filtre bu hatayı zaten düzeltiyor.** Parçacıkların her birinde ayrı bir yön hatası var; konum ölçümleri yanlış yöndekileri eliyor. Harita kesildiğinde
  5°'den yaklaşık 2° kalıyor. Kimse bunun için ayrı bir düzeltme yazmamıştı ve ölçülmemişti.
- Görüntüden çözülen yönü (0,7° hatalı) filtreye ayrıca vermek 500 metrede eklenen sapmayı yalnız 18,8 metreden 15,2 metreye indirdi. Hata yokken
  yararı yok. Kalan sapmanın çoğu hızın %2'lik ölçek hatasından geliyor; yön onu düzeltmez.

## Karar

**Pusula.** Var olan filtre ölçülür. Yönü ayrıca vermek, yalnız aşağıdaki ek koşulu tutarsa ürüne girer; C++ motoruna da yazılması gerektiği için küçük bir
kazanç yetmez.

**Arazi.** 199 gerçek VPAIR karesinin altındaki eğim, açık Copernicus GLO-30 yükseklik modelinden okunur (30 m aralık). Yükseklik düzeltmesi yalnız hata
eğimle belirgin büyüyorsa yazılır.

## Ölçüm

**Pusula.** Ayar seçiminde kullanılmamış 152 uçuş (`_yeni`, `_yeni2`). Sabit hata 0°, 5° ve uçuşun kendi rastgele hatası (std 4°). Harita rastgele bir karede
kesilir (en az 10 kare sonra), araç 500 m düz gider; uçuş başına üç tekrar. Üç yol karşılaştırılır:

| Yol | Ne yapar |
|---|---|
| Düzeltmesiz | Harita kesildiği andaki konuma yol hesabını olduğu gibi ekler |
| Bugünkü filtre | Yön hatasını yalnız konumlardan öğrenir |
| Yön de ölçülür | Görüntüden çözülen yönle pusulanın farkı da filtreye girer (ön yön std 4°, ölçüm std 3°) |

**Arazi.** Karenin gördüğü 160 m'lik alana düzlem oturtulur, eğimi yüzde olarak alınır. Kareler eğime göre üç eşit parçaya ayrılır.

## Ölçüt

| | Ölçüt |
|---|---|
| Filtre pusulayı düzeltiyor | 5° hatada, 500 metrede eklenen sapma düzeltmesiz yolun en çok yarısı |
| Yönü ayrıca ölçmek ürüne girer | 5° hatada bugünkü filtreye göre en az %25 az sapma **ve** hata yokken en çok %5 kötüleşme |
| Arazi düzeltmesi yazılır | En eğimli üçte birin ortanca hatası en düz üçte birin en az 1,5 katı |

Sapma önce yer içinde ortanca, sonra yerler arasında ortalamadır.

## Sınırları

- Hareket ve pusula hatası üretilmiştir; gerçek pusulanın hatası sabit kalmaz, motor akımıyla ve yönle değişir.
- VPAIR uçağı 300 m yüksekte. Eğimin etkisi yükseklik azaldıkça büyür; 100 m için sonuç buradan okunamaz, yalnız hesapla tahmin edilir.

## Sonuç (1 Ocak 2027)

Ölçüm bir kez yapıldı: 152<!--=faz20_pusula.json#pusula/ucus--> uçuş, 16<!--=faz20_pusula.json#pusula/yer--> yer. Harita kesildikten sonraki 500 metrede eklenen sapma:

| Pusulanın sabit hatası | Düzeltmesiz | Bugünkü filtre | Yön de ölçülür |
|---|---|---|---|
| 0° | 17,1<!--=faz20_pusula.json#pusula/sabit/0.0/duzeltmesiz/ek_sapma--> m | 13,1<!--=faz20_pusula.json#pusula/sabit/0.0/bugunku/ek_sapma--> m | 12,7<!--=faz20_pusula.json#pusula/sabit/0.0/yon_de/ek_sapma--> m |
| 5° | 44,8<!--=faz20_pusula.json#pusula/sabit/5.0/duzeltmesiz/ek_sapma--> m | 16,6<!--=faz20_pusula.json#pusula/sabit/5.0/bugunku/ek_sapma--> m | 13,9<!--=faz20_pusula.json#pusula/sabit/5.0/yon_de/ek_sapma--> m |
| Uçuşun kendi hatası (std 4°) | 28,9<!--=faz20_pusula.json#pusula/sabit/ucusun/duzeltmesiz/ek_sapma--> m | 14,5<!--=faz20_pusula.json#pusula/sabit/ucusun/bugunku/ek_sapma--> m | 13,4<!--=faz20_pusula.json#pusula/sabit/ucusun/yon_de/ek_sapma--> m |

- **Filtre pusulayı düzeltiyor: ölçüt tuttu.** 5° hatada eklenen sapma, düzeltmesiz yolun %37,0<!--=faz20_pusula.json#pusula/oran/filtre_duzeltmesiz*100-->'si (sınır %50).
- **Yönü ayrıca ölçmek ürüne girmedi.** Bugünkü filtrenin %83,5<!--=faz20_pusula.json#pusula/oran/yon_bugunku*100-->'ine iniyor; şart en çok %75'ti. Kod Python filtresinde seçenek olarak
  kaldı, C++ motoruna yazılmadı.
- **Arazi düzeltmesi yazılmadı.** En düz kareler (eğim en çok %1,8<!--=faz20_arazi.json#ucte/0/egim_yuzde/1-->) 4,9<!--=faz20_arazi.json#ucte/0/medyan_hata_m--> m, en eğimli kareler (%3,8<!--=faz20_arazi.json#ucte/2/egim_yuzde/0--> ile %10,1<!--=faz20_arazi.json#ucte/2/egim_yuzde/1-->) 5,0<!--=faz20_arazi.json#ucte/2/medyan_hata_m--> m ortanca hatalı;
  oran 1,0<!--=faz20_arazi.json#oran-->, sınır 1,5'ti. Sıra ilişkisi de yok (0,0<!--=faz20_arazi.json#spearman-->).

**Eğim neden etkisiz?** Nokta eşlemesi karenin iki yanında da yapılıyor; düz bir yamaçta bir yandaki kayma öbür yandakini büyük ölçüde götürüyor. Hesaba göre %10
eğimde kalan, 300 metrede yaklaşık 0,7 m, 100 metrede yaklaşık 2 m. Bu sonuç en çok %10,1<!--=faz20_arazi.json#egim_en_cok--> eğime kadar geçerli; dik vadi ve yüksek bina denenmedi.
