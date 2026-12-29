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
