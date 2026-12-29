# 0010 Motor sonucu: bellek tuttu, hız ve eşlik tutmadı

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

## Neden

- **Süre:** Kare başına beş harita parçasının özelliği ve eşlemesi sırayla hesaplanıyor. Harita özellikleri uçuşta değişmediği için
  önceden hesaplanabilir. Bellek havuzunun kapatılması da ekran kartında süreyi artırmış olabilir; ayrıca ölçülmedi.
- **Eşlik:** İki sürümün rastgele örneklemesi farklı. Kolay karelerde aynı çözüme varıyorlar, zor karelerde ayrılabiliyorlar. Kabul
  kararı karelerin %96,9<!--=faz6_motor.json#ekran-karti/kabul_ayni_orani*100-->'unda aynı. 25 m içinde bulunan kare Python'da %78,1<!--=faz6_motor.json#ekran-karti/basari_python*100-->, C++'ta %78,8<!--=faz6_motor.json#ekran-karti/basari_motor*100-->.
- **Bir kare ayrıca önemli:** Jamaika'da motor 317 m yanıldı ve cevabını kabul etti; Python aynı karede cevabı reddetmişti. Hata
  sınırı Python çıktısıyla ayarlandığı için motorun yanlış güveni ayrı ölçülmüş sayılmaz.

## Karar

Kapı tutmadı. Tek düzeltme turu bellek için kullanıldı (KARARLAR 20), ölçüt gevşetilmedi. Motor demoda ve kapalı döngüde bu hâliyle
kullanılıyor: kare aralığı 2 saniye olduğu için yetişiyor. Gömülü cihazda ölçüm yapılmadı, hız iddiası yok.

Sonraki iş: harita özelliklerini hazırlık aşamasında hesaplamak ve ölçümü yeni bir ölçütle tekrarlamak.
