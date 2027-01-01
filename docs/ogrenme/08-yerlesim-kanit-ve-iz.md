# 8. Yerleşim, bütün yerlerin kanıtı ve iz

Kod: `src/yitik/yerlesim.py`, `src/yitik/kanit.py`, `src/yitik/genis_gorus.py`, `src/yitik/donus.py`. Kararlar: ADR 0023 ve ADR 0026.

## Ne var, nerede var?

DINOv2 bir kareyi 16 × 16 hücreye böler ve her hücreye 384 sayılık bir tanım verir. Eski arama bu hücreleri tek bir tanıma topluyordu. Toplayınca "çatı, yol, ağaç var"
bilgisi kalır, "çatı solda, yol sağda" bilgisi gider. Bir mahallenin her yerinde çatı, yol ve ağaç vardır; ayıran şey dizilişleridir.

Yerleşimli arama hücreleri toplamaz. Kareyi bir şablon gibi haritanın hücreleri üstünde kaydırır ve her yerde şunu hesaplar:

    skor(y) = ortalama_h  kare(h) · harita(y + h)

Tanımların boyu 1 olduğu için çarpım, iki hücrenin arasındaki açının kosinüsüdür. Görüntüsü olmayan hücre ortalamaya girmez. Bu hesap tam olarak bir evrişimdir
(derin öğrenme kütüphanelerindeki `conv2d`); ekran kartı bunu hızlı yapar.

**Neden pusula gerekiyor?** Kare önce kuzeye çevrilir. Yön 90 derece yanlışsa hücreler başka yere düşer. 10 derecelik hatada karenin ucundaki hücre yaklaşık 11 m, yani bir buçuk hücre
kayar; ortadakiler daha az.

## Skordan kanıta

Skorun kendisi olasılık değildir; aynı sayı bir haritada yüksek, başka birinde sıradan olabilir. Anlamlı olan, bir yerin **çevresine göre** ne kadar öne çıktığıdır:

    z(y) = (skor(y) − çevrenin ortalaması) / çevrenin yayılımı
    kanıt(y) = a · log( t + (1 − t) · exp(2,5 · z − 4,5) )

- `t` (taban, 0,1) cezayı sınırlar. Benzerlik yanılırsa doğru yerdeki parçacıklar ölmez, yalnız hafifler.
- `a` (ağırlık, 0,25) ard arda karelerin aynı yeri görmesini hesaba katar. Aynı kanıtı dört kez saymak, filtreyi haksız yere emin yapardı.

Parçacığın ağırlığı bulunduğu yerin kanıtıyla çarpılır. Artık "en iyi 5 yer hangisi" diye sormak gerekmez: kare hiçbir yerle nokta nokta eşleşmese bile filtre "şu sokaklara
daha çok benziyor" bilgisini kullanır. Yeterince kare geçince yanlış sokaklar elenir, çünkü araç giderken onların komşuları da tutmak zorundadır.

## Dört kare yan yana

Alçaktan bakan kamera az yer görür; iki sokak birbirine karışır. Son dört kare, arada gidilen yol kadar kaydırılıp üst üste konunca tek karenin gördüğünden geniş bir
parça çıkar. Kareler birbirine eşlenmez, çünkü hareket zaten ölçülmüştür. Hareket ölçülemediyse eskiler atılır: yanlış yere konmuş kare, olmayan bir sokak çizer.

## İz: haritasız dönüş

Giderken her kare, o anda sanılan yere "bırakılır". Yer yanlış olabilir; önemli olan iki şey doğrudur: izin başı evdir ve ard arda bırakılan karelerin **birbirine göre** yeri
iyidir. Dönüşte kamera izdeki bir kareyi tanırsa araç kendi konumunu o kareye göre düzeltir.

Bu yüzden iki hata ayrılır:

- **İze göre hata** küçük kalır, çünkü her tanıma onu sıfırlar.
- **Gerçek yere göre hata** yolun ortasında onlarca metre olabilir, eve yaklaştıkça küçülür. İz evde başladığı için eve varan, izin başına varmış olur.

## Ölçünce ne çıktı?

Görülmemiş 21 yerde doğru yerin ilk 5 adaya girme oranı %71'den %94,5'e çıktı, ama bulunan kare yalnız 4,1 puan arttı. Hedef 5 puandı, bu yüzden sistem eski aramada kaldı (ADR 0023).
Buradan iki ders çıkıyor:

- **Ara ölçü sonuç değildir.** Aday listesi çok iyileşti; ama kolay yerlerde eski liste de yetiyordu, zor yerlerde ise bir sonraki adım (nokta eşleştirme) tutmuyor.
- **Eşik önce yazılır.** 4,1'i görüp eşiği 4'e çekmek kolaydı. O zaman ölçüt, sonuca göre çizilmiş bir hedef olurdu.

## Kendini sına

1. Skor her yerde 0,1 artsa kanıt değişir mi? (Hayır; ortalama çıkarılıyor.)
2. Taban 0 olsaydı ne olurdu? (Tek yanıltıcı kare, doğru yerdeki bütün parçacıkları silebilirdi.)
3. İz gidişte 40 m sapmışken araç eve nasıl 6 m hatayla varır? (Ev, izin ilk karesidir; oradaki hata sıfırdır. Sapma izin uzak ucundadır.)
4. Dönüş saatler sonra olsaydı ne değişirdi? (Gölgeler yer değiştirir, eşleşme azalır. Bu ölçülmedi.)
