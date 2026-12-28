# 4. "Ne kadar yanılabilirim?" sorusuna sayı vermek

Kod: `src/yitik/guven.py`, `src/yitik/istatistik.py`, `scripts/faz4_sinir.py`.

## Üç ölçü birlikte

- **Başarı:** hata 25 m'den az.
- **Kullanılabilirlik:** sistem "güvenilir" dedi.
- **Yanlış güven:** "güvenilir" dedi ama hata 25 m'den çok. En tehlikeli durum budur.

Yalnız birini iyileştirmek kolaydır: hiç konuşmayan sistemin yanlış güveni sıfırdır. Bu yüzden üçü yan yana verilir.

## Koruma sınırı (PL)

Havacılıktan gelen fikir: sistem her karede "hatam şu kadar metreyi aşmaz" der. Bu sayı görevin izin verdiği sınırdan (25 m)
küçükse ölçüm kullanılır. Burada `PL = λ × ölçek(kare)`. Ölçek, iç nokta sayısı gibi bilgilerden tahmin edilen beklenen hatadır.

## λ nasıl bulunur: konformal yöntem

Kalibrasyon karelerinde `s = hata / ölçek` puanı hesaplanır. `n` puan küçükten büyüğe dizilir ve `⌈(n+1)(1−α)⌉`'inci değer λ
seçilir. Yeni kare kalibrasyondakilerle **değiştirilebilir** ise (sıraları rastgele karışsa fark edilmeyecekse) hatanın PL'yi aşma
olasılığı en çok α olur. Dağılımın biçimi hakkında varsayım yoktur; tek varsayım değiştirilebilirliktir.

## Varsayım burada bozulur

Aynı bölgenin kareleri birbirine benzer, yeni bir bölge ise farklıdır. Kareler değiştirilebilir değildir. Daha doğru birim
**bölgedir**. Konformal risk kontrolü (CRC) bunu yapar: `K` bölgenin her birinde sınırı aşma oranı `R_k(λ)` hesaplanır ve

    (Σ R_k(λ) + 1) / (K + 1) ≤ α

koşulunu sağlayan en küçük λ seçilir. "+1", görülmemiş yeni bölgenin en kötü durumda her karede yanılabileceğini sayar. Bölge
sayısı azsa bu ceza büyüktür: α = 0,20 için en az 4 bölge şarttır, yoksa sınır sonsuz olur.

Garanti **bölgelerin ortalamasınadır**; tek bir bölgede oran α'yı aşabilir. Bu yüzden en kötü grup ayrıca ölçülür. Depremden sonraki
Türkiye haritası gibi farklı bir dağılımda garanti yoktur; yalnız ölçüm vardır.

## Bir bölgeyi dışarıda bırakmak

Her ölçümde bir coğrafi grup tümüyle dışarıda bırakılır, model ve λ kalan gruplardan kurulur. Kareleri rastgele bölmek, aynı
sokağın hem eğitimde hem testte olmasına yol açar ve sonucu iyi gösterir.

## Kendini sına

1. Ortalama aşım %20'nin altında çıktı diye sistem güvenli midir? (Hayır; CRC'de bu aritmetik gereği tutar. En kötü grup ve
   kullanılabilirlik de bakılmalıdır.)
2. Güven aralıkları neden kareleri değil grupları yeniden örnekler? (Aynı bölgedeki 60 kare 60 bağımsız gözlem değildir.)
