# 1. Kamera ve konum çözümü

Kod: `src/yitik/kamera.py`, `src/yitik/konum.py`, C++ karşılığı `motor/src/geometri.cpp`.

## Soru

Elimizde bir fotoğraf ve bir uydu haritası var. Fotoğraftaki bazı noktaların haritadaki yerini biliyoruz. Drone nerede?

## İğne deliği kamera

Odak uzaklığı görüş açısından çıkar: `f = genişlik / (2·tan(açı/2))`, birimi piksel. Bir piksel `(u, v)`, kameradan çıkan bir
ışındır: `d = ((u−cx)/f, (v−cy)/f, 1)`.

Drone eğikse ışını önce yatay çerçeveye döndürürüz: `d' = Rx(pitch)·Ry(roll)·d`. Yer düz kabul edilirse ışın yere şu noktada
değer:

    r = d'x / d'z      (kameranın sağına)
    g = −d'y / d'z     (kameranın önüne)

Bunlar **bir metre yükseklikteki** değerlerdir. Gerçek uzaklık için yükseklikle çarpılır.

## Dört bilinmeyen, doğrusal denklem

Pitch ve roll yerçekiminden (IMU) iyi ölçülür. Geriye dört bilinmeyen kalır: doğu `E`, kuzey `N`, yükseklik `h`, yön `ψ`.
`a = h·cosψ` ve `b = h·sinψ` dersek:

    E_nokta = E + a·r + b·g
    N_nokta = N + a·g − b·r

Bu denklemler bilinmeyenlere göre **doğrusaldır**. Yani başlangıç tahmini ve yineleme gerekmez; en küçük kareler tek adımda
çözer. Sonra `h = √(a²+b²)`, `ψ = atan2(b, a)`.

İki nokta dört denklem verir, dört bilinmeyene yeter. Bu, RANSAC için önemlidir.

## RANSAC: yanlış eşleşmelerle baş etme

Eşleşmelerin bir bölümü yanlıştır ve en küçük kareler tek bir büyük hatadan bile bozulur. RANSAC şöyle çalışır:

1. Rastgele iki eşleşme seç, konumu çöz.
2. Bu konuma göre 3 m içinde kalan eşleşmeleri say (iç nokta).
3. 2000 kez yinele, en çok iç nokta vereni al, yalnız iç noktalarla yeniden çöz.

Neden az nokta seçmek önemli? Doğru eşleşme oranı `w` ise, `s` noktanın hepsinin doğru olma olasılığı `w^s`. En az bir temiz
seçim için gereken deneme sayısı `log(1−0,99) / log(1−w^s)`. `w = 0,1` iken iki noktayla yaklaşık 460 deneme, dört noktayla
(genel homografi) yaklaşık 46 000 deneme gerekir.

Ek kapı: çözülen yükseklik barometreden %25'ten, yön pusuladan 30 dereceden çok ayrılırsa çözüm atılır.

## Düz yer varsayımı ne kadar hata verir?

Görüntünün kenarındaki bir nokta kameradan yatayda `x` uzakta, yerden `z` yüksekteyse, düz yer kabulüyle yeri `x·z/(h−z)` kadar
kayar. 100 m yükseklikte, 40 m yandaki 6 m'lik bir çatı 2,6 m kayar. Bu yüzden iç nokta eşiği 3 m ve yöntem dağlık arazide
kötüleşir.

## Kendini sına

1. Neden pitch ve roll bilinmeyen olarak çözülmüyor? (Küçük bir eğim ile küçük bir yatay kayma aşağı bakan kamerada neredeyse aynı
   görüntüyü verir; ikisini birlikte çözmek kararsızdır.)
2. Bütün noktalar görüntünün bir köşesindeyse ne olur? (Konum varyansı `σ²·(1/n + ‖ort‖²/Σ‖p−ort‖²)`; noktalar dar bir yerdeyse
   ikinci terim büyür.)
