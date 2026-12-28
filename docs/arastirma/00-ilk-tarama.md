# İlk tarama (28 Aralık 2026)

Kapsamı belirlemek için yapılan hızlı tarama. Faz 0'da genişletilecek ve doğrulanacak.
Kanıt düzeyi: **T** tam metinden bölümler okundu, **Ö** yalnız özet, **D** depo açıklaması, **Ü** üretici ya da basın
bilgisi, **V** veri kaynağından doğrudan sorgulandı, **İ** ikincil kaynak.

## Yapılmış çalışmalar

| Çalışma | Ne yapıyor | Bizim için anlamı | Kanıt |
|---|---|---|---|
| [GeoAnchor / Knowing When You Do Not Know](https://arxiv.org/abs/2612.00042), [kod](https://github.com/YusufGUNEL/GeoAnchor) | Uydu haritası eşleme, görsel odometri, parçacık filtresi. 10 gerçek uçuşun 7'sinde 8,4-24,8 m medyan hata, 3'ünde başarısız. Başarısızlığın nedeni kamera ile haritanın benzememesi | Temel yöntem ve "bilmiyorum" fikri yapılmış. RoMa ilgisiz görüntüde emin cevap verdiği için sonucu bozmuş. Kendi sınırları: tek ülke ve tek veri seti, gömülü cihazda denenmemiş, dik bakış varsayımı | T, D |
| [Localization Is Sufficient for GPS-Denied Aerial Navigation](https://arxiv.org/abs/2611.37888) | Harita eskimesini SwissView ve xBD ile deniyor: hedefe ulaşma 0,91 ve 0,60. SLAM+A 0,51'den 0,08'e düşüyor | En yakın rakip. İki tarafta da uydu görüntüsü. Ölçüt hedefe ulaşma | T (bölümler) |
| [koksalan/gnss-denied-nav](https://github.com/koksalan/gnss-denied-nav) | DINOv2, LightGlue, ArduPilot SITL; öğrenilmiş güven modeli kurallardan iyi çıkmamış | Kapalı döngü örneği, MIT lisanslı. Olumsuz sonucu dikkate al | D |
| [UASTHN](https://arxiv.org/abs/2502.01035), [RotSTHN](https://arxiv.org/abs/2612.23820), [STHN](https://arxiv.org/abs/2405.20470) | Termal-uydu homografi, belirsizlik, yön hatasına dayanıklılık | Gece tarafı kalabalık, ana konu yapma | Ö |
| [NGPS](https://arxiv.org/abs/2607.18936) | Uydu eşleme ve çok hızlı sensör füzyonu | 2,94 m RMSE bildirimi ikincil kaynaktan, doğrulanmalı | İ |
| [Visual Measurement Integrity Monitoring](https://arxiv.org/abs/1909.08537) | RAIM fikrini görsel konumlamaya uyarlıyor | Hata sınırı için başlangıç noktası | Ö |
| [SASGeo](https://arxiv.org/abs/2607.07737) | Harita yaşına dayanıklı anlamsal eşleme, sentetik deneme | Harita yaşı bilinen bir sorun; gerçek veriyle sınanmamış | İ |
| [Real-time Geo-localization](https://arxiv.org/abs/2108.03344) | Eksik binalı eski haritayla da çalıştığını bildiriyor | Karşı kanıt olarak oku | İ |
| [Localization and Change Detection (ICCP 2024)](https://users.utcluj.ro/~vivianc/papers/ICCP_2024.pdf) | Konum ve değişim tespitini birlikte ele alıyor | Boşluğu daraltabilir, mutlaka tam oku | İ |

arXiv özetlerinde "afet", "harita güncelleme", "yıkım" sözcüklerini drone konumlamayla birleştiren dört dar sorgu sonuç
vermedi. Bu, konunun yapılmadığını kanıtlamaz.

## Ürünler (Ü)

- [STM KERKES](https://www.stm.com.tr/en/kerkes-project): yüklü haritayla karşılaştırma; 2022'de teslim, TOGAN'a entegre.
- [Titra SEYYAH](https://www.haberler.com/guncel/milli-seyyah-gorsel-seyrusefer-sistemi-tanitildi-18868093-haberi/): görsel seyrüsefer sistemi.
- Baykar K2 ve Sivrisinek: görsel seyrüsefer gösterimi.

Bağımsız doğruluk verisi bulunamadı. Harita eskimesinden söz eden ürün bilgisine de rastlanmadı.

## Veri kontrolü (V)

OpenAerialMap'te 6 Şubat - 31 Aralık 2023 arasında deprem bölgesinde 16 drone mozaiği bulundu. Merkez noktası Maxar Open
Data deprem öncesi görüntüsüyle örtüşenler:

| Drone mozaiği | Yaklaşık kapsayan kutu | Deprem öncesi görüntü |
|---|---|---|
| Defne, Elektrik Mah. | 456 x 495 m | 2021-09-27, 2022-12-22 |
| Turunçlu, Akdeniz ve Armutlu Mah. | 706 x 305 m | 2021-09-27, 2022-12-22 |
| Narlıca Ortaokulu | 240 x 384 m | 2021-09-27, 2022-12-22 |
| Narlıca | 334 x 524 m | 2021-09-27, 2022-12-22 |
| Hatay, Uçuş 1 | 1171 x 1080 m | 2021-09-27, 2022-12-22 |
| Kahramanmaraş, 12 Şubat Stadyumu | 573 x 566 m | 2022-07-26 |
| İslahiye | 1430 x 1706 m | 2022-12-27 |
| Osmaniye Merkez | 6929 x 7008 m | 2021-09-27, 2022-12-27 |

Örtüşmeyenler: Mansurlu, Gökçedere, Elbistan, Nurdağı ve Şekeroba uçuşları. Yalnız merkez noktasına bakıldı; gerçek
örtüşme alanı, bulut, görüntü kalitesi ve yıkım oranı ölçülmedi. Bazı bölgeler birbirine komşu olduğu için bağımsız sayılmamalı.

- Maxar kataloğu: [opengeos/maxar-open-data](https://github.com/opengeos/maxar-open-data), CC BY-NC 4.0.
- [CRASAR-U-DROIDs](https://huggingface.co/datasets/CRASAR/CRASAR-U-DROIDs): kartta CC-BY 4.0, girişe açık, yaklaşık 221 GB.
- [Boson-nighttime](https://huggingface.co/datasets/xjh19972/boson-nighttime): iletişim bilgisi paylaşma onayı istiyor, kullanılmayacak.

## Sonuç

Genel konum bulma problemi kalabalık. Harita gerçeği göstermediğinde yanlış güvenin ölçülmesi, nedeninin ayrılması ve
haritanın güvenle onarılması, gerçek drone verisiyle çalışılabilecek daha dar bir boşluk gibi görünüyor.
