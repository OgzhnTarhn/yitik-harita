# 7. Mülakat soruları ve kısa cevapları

Cevapları ezberleme; her birinde adı geçen dosyayı aç ve kendi cümlenle anlat. Ölçülen sayılar burada yazmaz, çünkü değişebilir;
güncel sayılar [README](../../README.md) içindeki sonuç tablosundadır.

## Problem ve kapsam

**1. Bu proje bir cümlede ne yapıyor?**
Uydu konumu yokken kamerasıyla haritadan yer bulan bir drone'un, harita eskidiğinde ne kadar ve ne zaman *emin biçimde* yanıldığını
ölçüyor; ilk uçuşun görüntüsüyle haritayı onarıp ikinci uçuşa yarayıp yaramadığını sınıyor.

**2. Yeni olan ne, yeni olmayan ne?**
Drone görüntüsünü uydu haritasıyla eşlemek, eski haritanın başarıyı düşürdüğü ve "bilmiyorum" diyebilen sistemler yeni değil;
kaynakları `docs/arastirma/01-yakin-calismalar.md` içinde. Benim taradığım kaynaklarda bulamadığım parça, onarımın farklı tarihli
ikinci uçuşa etkisini yarar ve zarar olarak ayrı ayrı ölçmek. "Bulamadım" demek "yok" demek değildir.

**3. Gerçek uçuş yaptın mı?**
Hayır. Kareler, gerçek drone uçuşlarından üretilmiş harita mozaiklerinden benzetilmiş kamerayla kesiliyor. Görüntü içeriği gerçek,
hareket ve kamera bozulması benzetim. Paralaks, yuvarlanan perde (rolling shutter) ve gerçek IMU gürültüsü eksik.
Ayrıca açık bir veri setindeki gerçek uçak karelerinde bir kez denendi: 199 karenin 190'ı 25 m içinde bulundu (ADR 0015). Harita orada
güncel hava fotoğrafıydı ve uçak 300 m'deydi, bu yüzden eski uydu haritasıyla alçak uçuş hakkında bir şey söylemez.
Hareketi iki kareden ölçmeyi de aynı karelerde denedim: yalnız hareketle gidince hedeften çok sapıyor, haritayla birleşince toparlıyor (ADR 0016).

**4. Mozaikten kare kesmek sonucu neden iyimser yapabilir?**
Mozaikte perspektif farkları düzeltilmiştir; yüksek yapıların yana yatması görünmez. Haritaya daha çok benzeyen, yani daha kolay
bir görüntü elde edilir. Bu yüzden ham kare ile mozaik karesi arasındaki farkın ayrıca ölçülmesi gerekir.

## Geometri

**5. Neden homografi değil de dört bilinmeyenli bir çözüm?**
IMU, pitch ve roll'ü zaten veriyor. Geriye doğu, kuzey, yükseklik ve yön kalıyor. Bu denklemler doğrusal ve iki nokta yetiyor. Doğru
eşleşme oranı onda bir iken iki noktalı RANSAC yaklaşık 460, dört noktalı homografi yaklaşık 46 000 deneme ister
(`src/yitik/konum.py`).

**6. IMU eğimi 1 derece yanlışsa ne olur?**
100 m yükseklikte konum yaklaşık `100·tan(1°) ≈ 1,7 m` kayar. Yatay kayma ile küçük eğim aşağı bakan kamerada neredeyse aynı
görüntüyü verdiği için bunu görüntüden düzeltmek zordur; hata olarak kabul edilir.

**7. Yer düz değilse?**
Yerden `z` yüksekteki nokta `x·z/(h−z)` kadar kayar. Şehirde birkaç metre, dağda çok daha fazla. Yükseklik modeli (DEM) eklemek bir
sonraki doğru adımdır.

## Eşleştirme

**8. SIFT neden yetmiyor?**
SIFT gradyan yönlerini anlatır; mevsim, sensör ve gölge değişince aynı yerin gradyanı değişir. Öğrenilmiş eşleştirici bu
değişimleri eğitimde görmüştür. Yine de SIFT ölçümde kalmalı: ucuz bir alt sınırdır ve kazancın büyüklüğünü gösterir.

**9. Çok eşleşme veren eşleştirici daha mı iyidir?**
Hayır. Yoğun eşleştiriciler, eşi olmayan görüntüde de eş uydurabilir. Önemli olan doğru yerde çok, yanlış yerde az eşleşme
vermesidir. Bu yüzden başarıyla birlikte yanlış güven de ölçülür.

**10. DINOv2 ile aday bulma başarısızsa sistem ne yapar?**
Doğru parça ilk beş adayda yoksa eşleştirme düzelemez. Kare cevapsız kalır ya da yanlış yerde zayıf bir eşleşme verir; ikisi de
hata sınırını büyütmelidir.

## Güven ve istatistik

**11. Konformal yöntem neyi garanti eder, neyi etmez?**
Kalibrasyon ve test verisi değiştirilebilirse, sınırın aşılma oranı ortalamada α'yı geçmez. Tek bir kare ya da tek bir bölge için söz
vermez. Farklı bir dağılımda, örneğin deprem sonrası haritada, garanti düşer; orada yalnız ölçüm vardır.

**12. Neden kareleri değil bölgeleri ayırdın?**
Aynı bölgenin kareleri birbirine benzer. Rastgele ayırınca aynı sokak hem eğitimde hem testte olur ve sonuç iyi görünür. Ayrıca
altmış kare altmış bağımsız kanıt değildir; güven aralığı bölge gruplarını yeniden örnekleyerek kurulur.

**13. "Yanlış güven oranı" neden bütün karelere bölünüyor?**
Yalnız kabul edilenlere bölünürse, çok az cevap veren sistem ile çok cevap veren sistem karşılaştırılamaz. İki oran da yazılır; ana
ölçü bütün karelere bölünendir ve kullanılabilirlikle birlikte okunur.

**14. Öğrenilmiş güven modeli neden otomatik olarak seçilmiyor?**
Eşleşme sayısı tek başına güçlü ve basit bir güven ölçüsüdür. Kural ölçümden önce yazıldı: öğrenilmiş model ancak farkının %95
aralığı sıfırı içermiyorsa kullanılır (`docs/adr/0001-kabul-olcutleri.md`).

**15. Kapı tutmayınca ne yaptın?**
Ölçütü gevşetmedim. Nedenini ölçtüm, bir düzeltme turu yaptım, yine tutmadıysa sonucu olumsuz diye yazdım. Örnek: filtrenin
kendini kurtarması (Faz 9) iki denemede de gereksiz duruş yaptı, ayar açılmadı ve sonuç olumsuz diye yazıldı. Referans kayması kapısı (Faz 2)
ise ilk yöntemle tutmadı; ölçüt değişmeden ikinci bir yöntemle tuttu ve daha sıkı sayı da yanında veriliyor.

**Ek: Bir iyileştirmen neden sisteme girmedi?**
Yerleşimli arama görülmemiş 21 yerde başarıyı 4,1 puan artırdı; ölçümden önce yazdığım şart 5 puandı. Eşiği sonuca bakıp indirmedim. Neden bu kadar az arttığını da ölçtüm: doğru yer artık aday
listesinde, ama kolay yerlerde eski arama da yetiyordu, zor yerlerde bir sonraki adım (eşleştirme) tutmuyor. Yani sıradaki iş arama değil, eşleştirme (ADR 0023).

## Filtre ve onarım

**16. Kalman yerine neden parçacık filtresi?**
Harita eşleştirme birden fazla olası yer verebilir. Kalman tek tepe tutar ve iki yerin ortasını söyler; orada kimse yoktur. Parçacık
filtresi iki tepeyi birlikte taşır.

**17. Yanlış ölçüm filtreyi neden bozmuyor?**
Ölçüm modelinde "adayların hepsi yanlış" payı var. Yanlış ölçüm, uzaktaki parçacıkların ağırlığını sıfırlayamaz. Ama art arda gelen
ve aynı yanlış yeri gösteren ölçümler yine de filtreyi çekebilir; en tehlikeli durum budur.

**18. Onarım haritayı bozarsa?**
Üç kapı var: hata sınırı, odometriyle tutarlılık, değişmemiş çevreyle uyum. Eski harita silinmez; her yamanın kaynağı, tarihi ve
güveni durur, operatör geri alabilir. Kapıların işe yarayıp yaramadığı, bilerek yanlış konumlu kareler verilerek sınanır.

## Mühendislik

**19. Python varken neden C++?**
Araştırma Python'da hızlı ilerler; uçuş yazılımı ise öngörülebilir bellek ve gecikme ister. Aynı hesap iki dilde olunca ayrışma
tehlikesi doğar, bu yüzden Python'un ürettiği altın veri C++ testinde ve CI'da karşılaştırılır.

**20. Jetson'da kaç kare/saniye çalışır?**
Ölçmedim, o yüzden sayı vermiyorum. Dizüstünde ölçülen gecikme, bellek ve işlem yükü raporda var; gömülü cihazda ölçmek yapılacak
işlerin başında.
