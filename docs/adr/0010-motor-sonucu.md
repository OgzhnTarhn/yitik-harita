# 0010 Motor sonucu: bellek tuttu, hız ve eşlik tutmadı

Bu ilk ölçümdür. Motor değiştikten sonraki ikinci ölçüm: [ADR 0014](0014-motor-ikinci-olcum.md).

Tarih: 29 Aralık 2026. Ölçütler ADR 0001'de, ölçümden önce yazıldı.

## Ölçüm

Dört bölge, bölge başına 40 kare. Her kare için aynı girdi Python'a ve C++ motoruna verildi. RTX 4060 (dizüstü), ONNX Runtime 1.32,
Docker içinde. İlk üç kare ısınma sayıldı.

| Ölçüt | Sınır | Ölçülen | Sonuç |
|---|---|---|---|
| Süre, p95 | 500 ms | 829<!--=faz6_motor.json#ekran-karti/sure_p95_ms--> ms (ortanca 739<!--=faz6_motor.json#ekran-karti/sure_p50_ms--> ms) | Tutmadı |
| İşlem belleği | 2 GB | 1791<!--=faz6_motor.json#ekran-karti/bellek_mb--> MB | Tuttu |
| Python ile fark, ortanca | 0,5 m | 0,16<!--=faz6_motor.json#ekran-karti/medyan_fark_m--> m | Tuttu |
| 2 m'den çok ayrılan kare | %5 | %7,1<!--=faz6_motor.json#ekran-karti/fark_2m_ustu_orani*100--> | Tutmadı |

İşlemcide (4 çekirdek, aynı kareler) kare başına ortanca 40322<!--=faz6_motor.json#islemci/sure_p50_ms--> ms (yaklaşık 40 saniye) sürüyor, bellek 2051<!--=faz6_motor.json#islemci/bellek_mb--> MB; ikisi de tutmadı. Python ile
farkın ortancası 0,17<!--=faz6_motor.json#islemci/medyan_fark_m--> m, 2 m'den çok ayrılan kare %8,7<!--=faz6_motor.json#islemci/fark_2m_ustu_orani*100-->.

## Neden

- **Süre:** Kare başına beş harita parçasının özelliği ve eşlemesi sırayla hesaplanıyor. Harita özellikleri uçuşta değişmediği için
  önceden hesaplanabilir. Bellek havuzunun kapatılması da ekran kartında süreyi artırmış olabilir; ayrıca ölçülmedi.
- **Eşlik:** İki sürümün rastgele örneklemesi farklı. Kolay karelerde aynı çözüme varıyorlar, zor karelerde ayrılabiliyorlar. Kabul
  kararı karelerin %96,9<!--=faz6_motor.json#ekran-karti/kabul_ayni_orani*100-->'unda aynı. 25 m içinde bulunan kare Python'da %78,1<!--=faz6_motor.json#ekran-karti/basari_python*100-->, C++'ta %78,8<!--=faz6_motor.json#ekran-karti/basari_motor*100-->.
- **Bir kare ayrıca önemli:** Jamaika'da motor 317 m yanıldı ve cevabını kabul etti; Python aynı karede cevabı reddetmişti. Hata
  sınırı Python çıktısıyla ayarlandığı için motorun yanlış güveni ayrı ölçülmüş sayılmaz.

## Karar

Kapı tutmadı. Tek düzeltme turu bellek için kullanıldı (KARARLAR 20), ölçüt gevşetilmedi. Motor demoda ve kapalı döngüde bu hâliyle
kullanılıyor: kare aralığı 2 saniye olduğu için ekran kartıyla yetişiyor. İşlemciyle yetişmiyor; demo bu yüzden kayıtlı uçuşlarla
da açılıyor, canlı uçuş için ekran kartı gerekiyor. Gömülü cihazda ölçüm yapılmadı, hız iddiası yok.

Sonraki iş: harita özelliklerini hazırlık aşamasında hesaplamak ve ölçümü yeni bir ölçütle tekrarlamak.

## Kapalı döngü

Ölçü KARARLAR 19'da önceden yazıldı; eşiği olan bir kapı değildi. Altı çift, dört grup, çift başına beş uçuş.

| | Vardı | Vardığını sandı, varmadı | Rotadan uzaklık (ortanca) |
|---|---|---|---|
| Yalnız hareket tahmini | %67,5<!--=faz6_kapali.json#haritalar/odometri/vardi/deger*100--> | %25,0<!--=faz6_kapali.json#haritalar/odometri/yanlis_vardi/deger*100--> | 6,3<!--=faz6_kapali.json#haritalar/odometri/yol_uzakligi_m/deger--> m |
| Eski harita | %100<!--=faz6_kapali.json#haritalar/eski/vardi/deger*100--> | %0<!--=faz6_kapali.json#haritalar/eski/yanlis_vardi/deger*100--> | 3,2<!--=faz6_kapali.json#haritalar/eski/yol_uzakligi_m/deger--> m |
| Onarılmış harita | %100<!--=faz6_kapali.json#haritalar/onarilmis/vardi/deger*100--> | %0<!--=faz6_kapali.json#haritalar/onarilmis/yanlis_vardi/deger*100--> | 3,0<!--=faz6_kapali.json#haritalar/onarilmis/yol_uzakligi_m/deger--> m |

Eski ve onarılmış harita bütün uçuşları tamamladı, yani bu deney onarımın yararını **göstermiyor**. Faz 5'teki tek kare kazancı uçuşta
görünmüyor, çünkü filtre için arada bir gelen doğru kare yetiyor. Sıfır yanlış varış, 30 uçuş ve dört yerle "olmaz" demek değildir.
Asheville uçuşları kısa (~200 m) olduğu için orada yalnız hareket tahmini de yetti. Koşu sırasında ekran kartı sürücüsü bir kez hata
verdi; sunucu yeniden açıldı ve yarım kalan uçuş aynı tohumla baştan koşuldu (KARARLAR 22).
