# 3. Parçacık filtresi: hareket ile haritayı birleştirmek

Kod: `src/yitik/filtre.py`, C++ karşılığı `motor/src/filtre.cpp`.

## Neden filtre?

- Görsel odometri (kareden kareye hareket) her an vardır ama hatası birikir: ölçek %2 yanlışsa 1 km'de 20 m kayar.
- Harita eşleştirme birikmez ama bazen hiç cevap vermez, bazen **çok yanlış** cevap verir.

Kalman filtresi tek tepeli (Gauss) bir inanç tutar. "Ya buradayım ya da 200 m ötedeki benzer sokakta" diyemez. Parçacık filtresi
diyebilir.

## Fikir

1500 olası konum (parçacık) tutulur. Her parçacığın kendi konumu, kendi ölçek hatası ve kendi yön hatası vardır.

1. **İlerlet.** Her parçacık odometri hareketini kendi ölçeği ve yönüyle uygular, üstüne biraz gürültü eklenir.
2. **Tart.** Haritadan `m` aday konum gelir; her birinin doğru olma olasılığı `p_i`. Parçacığın ağırlığı şununla çarpılır:

       Σ p_i · Gauss(uzaklık_i; σ) + (1 − Σ p_i) · u

   Son terim "adayların hepsi yanlış" olasılığıdır; `u` 600×600 m'ye yayılmış düz yoğunluktur. Bu terim olmasa tek bir yanlış
   ölçüm bütün parçacıkları öldürürdü.
3. **Yeniden örnekle.** Etkin örnek sayısı `1/Σw²`, 1500'ün yarısının altına inerse ağır parçacıklar çoğaltılır, hafifler silinir.

Ölçek ve yön hatası ayrıca ölçülmez. Doğru ölçeğe sahip parçacıklar harita ölçümlerine daha iyi uyduğu için yaşar; filtre bu
hataları dolaylı öğrenir.

## Hareket ne kadar belirsiz?

Filtre her adımda parçacıkları biraz dağıtır. Dağıtma az olursa parçacıklar birbirine yapışır; araç gerçekte başka yere gitmişse doğru harita ölçümü
uzakta kalır ve "aykırı" sayılır. Filtre yanlış yerden emin olur. ADR 0016'da olan buydu: görüntü 6 saniye kesilince hareket yalnız tahmin edildi, ama
filtre onu yine yarım metre hatalı sandı.

Çare, hareketi ölçen kodun kendi hatasını da söylemesi (`src/yitik/hareket.py`, `std_m`) ve filtrenin o kadar dağıtmasıdır. Bedeli, kesintiden sonra daha
sık "emin değilim" demesidir. Rüzgârı hiç görmeyen bir hareket kaynağı ise hatasını söyleyemez; orada bu çare işe yaramaz.

## Belirsizlik

Ağırlıklı kovaryansın en büyük özdeğerinin karekökü, en kötü yöndeki standart sapmadır. Kapalı döngüde bu sayı 50 m'yi geçince
araç görevi durdurur.

## Kendini sına

1. Olasılıkların toplamı neden 0,98 ile sınırlanıyor? (Filtreye her zaman "hepsi yanlış olabilir" payı bırakmak için.)
2. Parçacık sayısını 1500'den 15 000'e çıkarmak neyi düzeltir, neyi düzeltmez? (Örnekleme gürültüsünü azaltır; kötü olasılık
   tahminini düzeltmez.)
3. Hareketin belirsizliği olduğundan küçük bildirilirse ne olur, büyük bildirilirse ne olur? (Küçükse filtre yanlış yerden emin olur;
   büyükse gereksiz yere kararsız kalır.)
