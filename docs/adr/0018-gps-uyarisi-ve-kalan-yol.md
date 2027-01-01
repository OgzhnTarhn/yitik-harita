# ADR 0018: GPS ile harita uyuşmuyor uyarısı ve haritasız kalan yol

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

Kaybolan GPS görülür, yanlış GPS görülmez: yanlış konum normal biçimde gelmeye devam eder. Sistem konumu kameradan ayrıca bulduğu için ikisini
karşılaştırabilir. Öte yandan harita işe yaramaz olunca operatörün sorusu "devam mı, dönüş mü?" olur; ekranda buna bir sayı yok.

## Karar

**GPS denetimi.** GPS konumu ile filtrenin tahmini karşılaştırılır. GPS filtreye **hiç girmez**; girerse filtre yanlış GPS'i izler ve fark kaybolur.

- Beklenen fark = √(filtrenin belirsizliği² + (4 m)²). 4 m, GPS'in kendi hatası ile haritanın yere oturma hatasının payıdır.
- Uyarı: fark iki kare üst üste beklenenin 2,7 katını ya da tek karede 3,2 katını aşarsa.
- Uyarı sınırı 20 metreyi aşınca denetim **zayıf** sayılır ve ekran bunu söyler: konumun kendisi bu kadar belirsizken küçük bir GPS kayması görülemez.
- Ekran "GPS yanlış" demez, "GPS ile harita uyuşmuyor" der. Hangisinin yanlış olduğu buradan bilinemez.

**Kalan yol.** Filtrenin parçacıkları bulunduğu yönde harita olmadan ilerletilir; hata çemberinin 50 metreye vardığı yol "haritasız gidilebilecek yol"dur.
Çember büyümesini ileri uzatmak denenmişti ve tehlikeli biçimde iyimserdi (`GELISTIRME.md` ön hesabı: 698 m yerine 1.035-3.118 m).

## Ölçüm

**Uçuşlar.** Kural eski geliştirme uçuşlarında (77 uçuş, 16 yer) seçildi. Ölçüm, daha önce bu iş için hiç bakılmamış iki uçuş kümesinde yapılır
(`_yeni`, `_yeni2`; aynı yerler, yeni rotalar). Yanında C++ motorunun kapalı döngüde uçtuğu 60 kayıt da aynı kuralla ölçülür (ikisi ön hesapta
görülmüştü).
Araç doğru GPS ile kalkar (5 m hata); kayma uçuşun ortasında başlar.

**GPS hatası.** Yavaş değişen 1,5 m, kareden kareye 1 m ve uçuş boyunca sabit 2,33 m (haritanın yere oturma hatası) eklenir; hepsi eksen başınadır.
Kayma rastgele bir yönde saniyede 0,5, 1 ve 2 metre büyür. Radyo sinyali üretilmez; yalnız konum sayısına fark eklenir.

**Kalan yol.** Uçuşun rastgele bir yerinde harita kesilir, araç düz devam eder. Gerçekte gidilebilen yol, konum hatasının 50 metreyi aştığı yerdir.

## Ölçüt

| | Ölçüt |
|---|---|
| GPS, yakalama | Denetim etkinken kayma 25 metreye varmadan uyarı: üç hızın ortalamasında en az %90 |
| GPS, yanlış alarm | Temiz uçuşların en çok %5'i |
| GPS, kapsam | Kaymaların en az %70'inde denetim etkin |
| Kalan yol | Uçuşların en az %80'inde söylenen yol gerçekte gidilebilenden uzun değil |

Oranlar önce yer içinde, sonra yerler arasında ortalanır. GPS için üç ölçüt birlikte tutmalıdır; tutmazsa uyarı ekrana konmaz. Kalan yol tutmazsa yalnız
"son güvenilir nokta" gösterilir.

**Plandaki öneriden fark.** Planda "bütün denemelerin %90'ı" öneriliyordu. Geliştirme uçuşlarında bu %83'te kaldı: haritanın zayıf olduğu yerlerde
çember zaten 20 metreyi aşıyor ve hiçbir eşik küçük kaymayı gösteremiyor. Bu yüzden denetimin etkin olmadığını söylemesi kuralın parçası yapıldı. Bütün
denemelerdeki oran da sonuçla birlikte yazılır.

## Ertelenen

"Bu bölgede harita işe yaramıyor" uyarısı burada ölçülemiyor: 800 metrelik uçuşlarda, doğru yerden başlayınca 77 uçuşun hiçbirinde hata 50 metreyi
geçmedi; yani uyarının haber vereceği kötü uçuş yok. 3 kilometrelik uçuşlarla (Faz 18) birlikte ölçülecek.

## Sınırları

- Yanlış GPS yalnız yavaş ve düz bir kayma olarak benzetildi. Ani sıçrama daha kolay yakalanır; aracın hareketine uydurulan bir kayma daha zor olabilir.
- Kalkışta GPS yanlışsa filtre de yanlış yerden başlar; bu durum sınanmıyor.
- Kalan yol hesabı hareket ölçümünün hatasını bildiğini varsayar. Daha kötü iki hareket ölçümüyle de denenip yanında yazılır.
