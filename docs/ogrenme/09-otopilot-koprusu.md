# 9. Konumu otopilota vermek

Kod: `src/yitik/kopru.py`, `scripts/otopilot.py`. Karar ve hata ayıklama notları: ADR 0024.

## Neden köprü gerekiyor?

Motor bir karenin çekildiği **andaki** konumu verir, ama cevabı yarım saniye sonra gelir. 10 m/s hızla giden araç bu arada 5 m ilerlemiştir. Otopilot ise saniyede birkaç kez,
**şu anki** konumu ister. Köprü ikisini birleştirir:

    şimdiki konum = karenin konumu + o kareden bu yana ölçülen yol

Aradaki yol, sık gelen küçük karelerden optik akışla ölçülür. Motor yeni cevap verince kök değişir, yol yeniden o andan sayılır.

## İki süzgeç üst üste

Parçacık filtresi haritadan konum bulur. Otopilotun kendi süzgeci (EKF) bunu ivmeölçer, jiroskop, pusula ve barometreyle birleştirir. EKF gelen her ölçümü önce sınar:

    ret oranı = (ölçüm − beklenen)² / (izin² · (kendi varyansı + ölçümün varyansı))

Oran 1'i geçerse ölçüm kullanılmaz. Ret sürerse otopilot konumuna güvenmez ve inişe geçer (EKF failsafe). Yani ölçümün **hatası kadar, bildirilen belirsizliği de** önemlidir:
doğru ama fazla iddialı bir ölçüm reddedilir.

Deneme uçuşunda tam bu oldu. Uydu kesildikten iki saniye sonra araç inişe geçti. Konumun ret oranı 0,01, hızınki 2,2 idi. Otopilot hızın belirsizliğini gönderilen iletiden değil kendi
ayarından okuyordu ve orada 0,1 m/s yazıyordu. Görüntüden ölçülen hız o kadar iyi değil. Ayar, ölçülen hataya yakın bir değere getirilince araç yolu tamamladı.

## Eğim ve zaman

Kamera gövdeye sabitse araç yatınca başka yere bakar. 100 m yükseklikte 1 derece, yerde 1,7 m demektir. Eğim kareden 50 ms sonra okunursa araç o sırada dönüyor olabilir ve fark,
hareket sanılır. 0,2 saniyelik aralıkta 1 m'lik hata hızda 5 m/s eder. Çözüm basit: kare, eğim ve zaman damgası aynı anda alınır. Gerçek araçta bunu kameranın tetik sinyali sağlar.

## Eksenler

Üç ayrı düzen var, karışırsa araç yanlış yöne gider:

| Kim | Eksenler |
|---|---|
| Harita (UTM) | doğu, kuzey; kuzeyi gerçek kuzeyden biraz sapar (yakınsama açısı) |
| Otopilotun yerel düzlemi | kuzey, doğu, aşağı; başlangıç noktasına göre |
| Gövde | ileri, sağ, aşağı |

Yatış işareti de farklıdır: otopilotta sağ kanat aşağı artıdır, bizim kamera modelinde tersi. İşareti akıl yürüterek değil, otopilotun dönüş matrisiyle karşılaştıran bir testle
doğrulamak gerekir (`tests/test_otopilot.py`).

## Sorulabilecekler

- **Neden konum GPS iletisi gibi gönderilmiyor?** Otopilot ona uydu alıcısı gibi davranırdı; belirsizliği, gecikmesi ve konum sıçraması ayrı ayrı bildirilemezdi.
- **Konum birden 40 m düzelirse?** İletideki sıfırlama sayacı artar; EKF bunu hareket değil düzeltme sayar.
- **Gerçek araçta ne eksik?** Kamera gecikmesinin ölçülmesi, titreşim, gerçek rüzgâr ve emniyet pilotu. Bu, benzetimde çalışan bir köprüdür.
