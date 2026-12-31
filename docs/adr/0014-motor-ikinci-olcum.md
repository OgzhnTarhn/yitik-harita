# ADR 0014: Motorun ikinci ölçümü

Tarih: 30 Aralık 2026. Yeni motor ölçülmeden önce yazıldı. ADR 0010'daki ilk ölçümde hız ve Python'la eşlik tutmamıştı. Kullanıcı tutmayan
hedeflerin yeniden denenmesini istedi. İlk sonuç silinmiyor.

## Ne değişti

1. **Harita özellikleri uçuştan önce hesaplanıyor.** Diskte duruyor, uçuşta yalnız gereken beş parça okunuyor. Harita değişirse parmak izi
   tutmuyor ve motor özellikleri eskisi gibi uçuşta hesaplıyor.
2. **Görüntü hazırlama düzeltildi.** Motor OpenCV 4.6 ile, Python OpenCV 5 ile çalışıyor. Eski sürüm kareyi döndürürken koordinatı 1/32
   piksele yuvarlıyor. Motorun artık kendi örnekleyicisi var; Python çıktısıyla en çok 1 gri düzey ayrıldığı testle denetleniyor.
3. **Eşleştirici ekran kartında yarım hassasiyetle çalışıyor.** İlk iki değişiklikten sonra br-canoas-25'te süreye bakıldı: harita özellikleri
   10 ms'ye inmiş, ama beş adayın eşlemesi 713 ms tutuyordu ve kare hâlâ 500 ms'yi aşıyordu. Koşu orada kesildi; yeni bölgelerin
   Python'la eşliğine **bakılmadı**. LightGlue katmanları 16 bite çevrildi, son eşleme adımı 32 bitte kaldı. Deneme çiftinde iki sürüm
   aynı 1113 eşleşmeyi verdi. Deneme yalnız eski bölgelerden gm-ebo ve jm-crawford-a'da yapıldı.

## Python'la fark neden çıkıyordu

Eski dört bölgede (160 kare) bakıldı, `results/motor_eslik_teshis.json`. Kayıtlı Python koşusu LightGlue'yu kütüphanenin varsayılan
ayarıyla, yani erken durma ve nokta budamayla çalıştırıyor. ONNX'e çevrilen model bunları yapmıyor. ADR 0010 farkı yalnız rastgele
örneklemeye bağlamıştı; o açıklama eksikti.

| Karşılaştırma | 2 m'den çok ayrılan | Ortanca fark | Yalnız biri cevap verdi |
|---|---|---|---|
| Budamalı Python ile eski motor | %7,1<!--=motor_eslik_teshis.json#ciftler/budamali_0-motor/fark_2m_ustu_orani*100--> | 0,16<!--=motor_eslik_teshis.json#ciftler/budamali_0-motor/medyan_fark_m--> m | 13<!--=motor_eslik_teshis.json#ciftler/budamali_0-motor/biri_cevapli--> |
| Budamasız Python ile eski motor | %5,9<!--=motor_eslik_teshis.json#ciftler/budamasiz_0-motor/fark_2m_ustu_orani*100--> | 0,05<!--=motor_eslik_teshis.json#ciftler/budamasiz_0-motor/medyan_fark_m--> m | 3<!--=motor_eslik_teshis.json#ciftler/budamasiz_0-motor/biri_cevapli--> |
| Budamasız Python, iki ayrı rastgele tohum | %1,5<!--=motor_eslik_teshis.json#ciftler/budamasiz_0-budamasiz_1/fark_2m_ustu_orani*100--> | 0,00<!--=motor_eslik_teshis.json#ciftler/budamasiz_0-budamasiz_1/medyan_fark_m--> m | 1<!--=motor_eslik_teshis.json#ciftler/budamasiz_0-budamasiz_1/biri_cevapli--> |

## Ölçüt

- Sınırlar ADR 0001'deki gibi: süre p95 en çok 500 ms, işlem belleği en çok 2 GB, Python'la ortanca fark en çok 0,5 m, 2 m'den çok ayrılan
  kare en çok %5.
- **Yer:** eski dört bölge ile motorda hiç bakılmamış dört bölge (br-canoas-25, br-cruzeiro-b, fl-winkler, ke-dandora-2026), 40'ar
  kare. Kural: eski dördün gruplarında olmayan, alfabetik ilk iki değişmiş ve ilk iki değişmemiş grubun ilk uygun bölgesi. Kapı
  yalnız yeni dört bölgede de, sekiz bölgenin tamamında da tutmalı.
- **Eşlik, aynı ayardaki Python'a göre ölçülür** (budamasız). Bu, ilk ölçümdekinden farklı bir karşılaştırmadır. Budamalı Python'a göre
  sayı da yanına yazılır.
- **Süre** kare geldikten konum çıkana kadardır. Harita hazırlığının süresi ve dosya boyutu ayrıca yazılır. İlk üç kare ısınmadır.
- **Ekran kartı başka işle de meşgul:** ölçüm sırasında bilgisayarda bir oyun açık. Başka yük motoru yalnız yavaşlatır, bu yüzden sınırın
  içinde çıkan süre geçerlidir. Sınırın dışında çıkarsa oyun kapalıyken **bir kez** daha ölçülür ve iki sayı da yazılır.
- Tutmazsa sonuç olduğu gibi yazılır.

## Sonuç (31 Aralık 2026): kapı tuttu

Tek koşu, oyun kapalı, `results/faz6_motor_2.json`.

| Ölçü | Sınır | Yeni dört bölge | Sekiz bölge |
|---|---|---|---|
| Süre p95 | 500 ms | 361<!--=faz6_motor_2.json#yeni_dort/sure_p95_ms--> ms | 366<!--=faz6_motor_2.json#sekiz/sure_p95_ms--> ms |
| İşlem belleği | 2048 MB | 2014<!--=faz6_motor_2.json#yeni_dort/bellek_mb--> MB | 2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB |
| Python'la fark ortancası | 0,5 m | 0,02<!--=faz6_motor_2.json#yeni_dort/medyan_fark_m--> m | 0,02<!--=faz6_motor_2.json#sekiz/medyan_fark_m--> m |
| 2 m'den çok ayrılan kare | %5 | %2,5<!--=faz6_motor_2.json#yeni_dort/fark_2m_ustu_orani*100--> | %3,1<!--=faz6_motor_2.json#sekiz/fark_2m_ustu_orani*100--> |
| Yalnız biri cevap verdi | - | 3<!--=faz6_motor_2.json#yeni_dort/biri_cevapli--> kare | 4<!--=faz6_motor_2.json#sekiz/biri_cevapli--> kare |
| Budamalı Python'a göre 2 m'den çok ayrılan | ölçüt değil | %8,3<!--=faz6_motor_2.json#yeni_dort/budamali_pythona_gore/fark_2m_ustu_orani*100--> | %7,2<!--=faz6_motor_2.json#sekiz/budamali_pythona_gore/fark_2m_ustu_orani*100--> |
| Budamalı Python'a göre yalnız biri cevap verdi | ölçüt değil | 13<!--=faz6_motor_2.json#yeni_dort/budamali_pythona_gore/biri_cevapli--> kare | 26<!--=faz6_motor_2.json#sekiz/budamali_pythona_gore/biri_cevapli--> kare |

2 m oranları yalnız ikisinin de cevap verdiği kareler içindir (yeni dörtte 118<!--=faz6_motor_2.json#yeni_dort/ikisi_de_cevapli-->, sekizde 255<!--=faz6_motor_2.json#sekiz/ikisi_de_cevapli--> kare).

- **Bellek kıl payı.** 2048 MB sınırı ilk ölçümden önce konmuştu; en yüksek değer onun yalnız 15 MB altında.
- **Tek tek bakınca üç bölge %5'i aşıyor:** br-cruzeiro-b %8,3<!--=faz6_motor_2.json#bolge_bazinda/br-cruzeiro-b/fark_2m_ustu_orani*100-->, jm-crawford-a %10,7<!--=faz6_motor_2.json#bolge_bazinda/jm-crawford-a/fark_2m_ustu_orani*100-->, us-asheville-cap %6,7<!--=faz6_motor_2.json#bolge_bazinda/us-asheville-cap/fark_2m_ustu_orani*100-->. Budamalı Python'a göre beş bölge aşıyor. Ölçüt toplam üzerindeydi; bölge başına kare az.
- **Motorun güveni:** 227<!--=faz6_motor_2.json#sekiz/guven/motor/kabul--> karede cevabını kabul etti, 1<!--=faz6_motor_2.json#sekiz/guven/motor/yanlis-->'i yanlıştı (37<!--=faz6_motor_2.json#sekiz/guven/motor/en_buyuk_yanlis_m--> m). Aynı kareler, aynı ayardaki Python'da 231<!--=faz6_motor_2.json#sekiz/guven/python/kabul--> kabul ve 2<!--=faz6_motor_2.json#sekiz/guven/python/yanlis--> yanlış.
- **Hazırlık:** bölge başına 56<!--=faz6_motor_2.json#hazirlik/fl-winkler/sure_s--> ile 205<!--=faz6_motor_2.json#hazirlik/us-asheville-cap/sure_s--> saniye, 320<!--=faz6_motor_2.json#hazirlik/fl-winkler/boyut_mb--> ile 1337<!--=faz6_motor_2.json#hazirlik/us-asheville-cap/boyut_mb--> MB arası dosya.
- Süre kablosuz görüntü aktarımını ve kare çözmeyi kapsamaz; gömülü cihazda ölçülmedi.
