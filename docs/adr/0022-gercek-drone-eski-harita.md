# ADR 0022: Gerçek drone karesi, gerçek afet, eski harita

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

Projenin en büyük eksiği buydu: gerçek kamera karesi yalnız VPAIR'de, 300 m yükseklikte ve güncel haritayla denendi (ADR 0015). Alçak uçan gerçek bir drone'un
karesi, afetten önceki haritada hiç denenmedi. Planda bunun için UAV-VisLoc vardı; lisansı yazılmamış ve uydu karoları Google Earth'ten. Onun yerine lisansı açık
bir veri bulundu.

## Veri

**Kareler:** [RescueNet](https://springernature.figshare.com/collections/6647354) (Rahnemoonfar ve ark. 2023), CC0. Michael Kasırgası (10 Ekim 2018, 5. derece) Mexico Beach'i yıktıktan
üç ve dört gün sonra çekilmiş 4.494 drone karesi. Hasar etiketleme için yayımlanmış; biz etiketleri kullanmıyoruz. Dosyalarda konum (GPS), yerden yükseklik
(çoğu 60 m), kameranın yönü ve eğimi (dik aşağı) yazılı.

Karelerin zamanından uçuşlar geri kuruldu: aynı aracın ard arda kareleri arasında yaklaşık 18 m var. En az 150 karelik kesintisiz **9 uçuş**, 1.843 kare.

| Küme | Uçuş | Kullanım |
|---|---|---|
| Keşif | 13 Ekim 13.43 (161 kare) ve 16.42 (224 kare) | Koordinat ve yön denetimi; bir düzeltme gerekirse ayar yalnız burada seçilir |
| Ölçüm | Öteki yedi uçuş, 1.458 kare; ikisi 14 Ekim'de | Bir kez ölçülür |

**Haritalar**, hepsi kamuya açık, hepsi aynı yer:

| Ad | Tarih | Piksel | Kaynak |
|---|---|---|---|
| önce 2017 | Ekim-Kasım 2017, kasırgadan bir yıl önce | 1,0 m | ABD Tarım Bakanlığı, NAIP |
| önce 2015 | 2015, üç yıl önce; yalnız batı yarısı | 0,15 m | NOAA/USACE kıyı çekimi |
| sonra 2018 | 11 Ekim 2018, kasırgadan bir gün sonra | 0,3 m | NOAA acil durum çekimi |
| sonra 2018, kaba | aynısı, 1,0 m piksele indirilmiş | 1,0 m | Kayıp afetten mi, haritanın kabalığından mı diye |

## Nasıl ölçülür

Sistem **olduğu gibi** kullanılır: ALIKED, 5 aday, 300 m arama, aynı eşikler, 19 geliştirme grubuyla eğitilmiş güven modeli. Kare 640 piksele küçültülür; kameranın odağı
dosyadan okunur ve benzetimdeki kamerayla neredeyse aynıdır. Dosyadaki yön ve yüksekliğin üstüne benzetimdeki ölçüm gürültüsü eklenir (pusula ±10°, yükseklik ±%5,
eğim 0,7°); başlangıç tahmini en çok 200 m uzaktır.

1. **Tek kare:** 25 m içinde bulunan, kabul edilen ve güvenip yanıldığı kare; her harita için.
2. **Uçuş:** hareket, ard arda iki gerçek karenin eşleşmesinden ölçülür (ADR 0016'daki yöntem ve kilitli ayar); filtre haritayla birlikte yürür. İlk 10 kareden sonra 25 m
   içinde kalan ve emin olup yanıldığı kare; karşılaştırma için yalnız hareket.

Doğru konum drone'un GPS'idir (birkaç metre hatalı). Haritaların kendi kayması keşif uçuşlarında ölçülür, sabit kayma olarak düzeltilir.

**Beklenen zorluk.** Drone 60 m'de; kare yalnız 80 × 60 m'lik yer görüyor. Sistem 100 m yükseklik ve 160 m'lik görüş için ayarlandı. Alanın beşte birini dolduran bir
kareyle arama ve eşleştirme zorlaşır.

## Bir düzeltme hakkı

Tek kare zayıf çıkarsa tek bir aday denenir: **geniş görüş.** Son kareler, aralarındaki ölçülmüş hareketle yan yana dizilir ve sistemin beklediği 160 m'lik görüş
doldurulur; yalnız geçmiş kareler kullanılır. Kaç kare dizileceği keşif uçuşlarında seçilir. Ölçüm uçuşlarında iki yol da bir kez çalıştırılır ve ikisi de yazılır.

## Ölçüt

| | Ölçüt |
|---|---|
| Uçuş, kasırga öncesi harita (2017) | İlk 10 kareden sonra karelerin en az %80'i 25 m içinde, emin olup yanıldığı kare en çok %5 |
| Tek kare, güven | Her haritada güvenip yanıldığı kare bütün karelerin en çok %3'ü |
| Geniş görüş benimsenir | 2017 haritasında tek kare başarısını en az 10 puan artırır, yanlış güveni 1 puandan çok artırmaz |

**Beklenti (olduğu gibi, tek kare).** 2017 haritasında %10-25, 2018 haritasında %35-60. Uçuşta 2017 haritasıyla %60-85. Ölçütün tutmayabileceğini biliyorum.

Oranlar önce uçuş içinde, sonra uçuşlar arasında ortalanır. Aralık 25 karelik ardışık dilimlerle hesaplanır.

## Sınırları

- Tek kasaba, tek afet, düz kıyı. Kareler komşu; 1.458 bağımsız kanıt değildir.
- Uçuşlar tarama uçuşudur: sokak sokak gidip gelir. Uzun düz yolculuk değildir.
- Haritaların ikisi uydu değil uçak çekimi. Uydudan çekilmiş, eğik ve puslu bir harita daha zor olabilir.
- Pusula ve yükseklik hatası gerçek değerin üstüne eklenen yapay gürültüdür; drone'un kendi yön hatası da içindedir ama ayrıca bilinmiyor.

## Ek, 1 Ocak 2027: kullanılan düzeltme

Ölçüm uçuşları koşulmadan önce yazıldı; yalnız iki keşif uçuşuna bakıldı.

- **İlk aday yetmedi.** 2017 haritasında tek kare başarısı olduğu gibi %1'in altında, sekiz kareyi eşleyip dizen geniş görüşle %7, on iki kareyle %9. Sorun yalnız görüşün
  darlığı değil, aramanın doğru yeri aday listesine koyamaması.
- **Düzeltme hakkı ADR 0023'teki sisteme kullanılıyor:** yerleşimli arama, dört karelik görüş, bütün yerlerin kanıtı ve daha sağlam hareket. Ayarları keşif uçuşları ve
  geliştirme yerlerinde seçilip kilitlendi. "Geniş görüş benimsenir" satırı bu sistem için okunur.
- Yedi ölçüm uçuşunda iki yol da bir kez çalıştırılır: **olduğu gibi** ve **yeni sistem**. Ölçütlerin sayıları aynı kalır.
- Keşif uçuşlarının biri yeni sistemle de %80'in altında (%52) kaldı. Ölçütün tutup tutmayacağı belli değil.
