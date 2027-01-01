# Yitik Harita

GPS kesildiğinde bir drone yerini uydu haritasına bakarak bulabilir. Bu proje, harita eskiyse ne olduğunu ölçüyor ve sistemin yanıldığında bunu söylemesini sağlıyor.

![Kayıt oynatma ekranı: solda konumun hata sınırı ve kamera karesiyle haritadaki aynı yer, sağda uydu haritasında uçuş yolu](docs/gorsel/kayit.png)

Görüntü: OpenAerialMap (CC BY 4.0) ve Maxar Open Data (CC BY-NC 4.0). Canoas, Brezilya. [English](README.en.md)

| | |
|---|---|
| **%65,0<!--=faz8_turkiye.json#tek_kare/eski/tum/basari/deger*100-->** | Türkiye'de (2023 depremi, 4 yer) drone mozaiklerinden kesilen karelerden, depremden önceki haritayla bulunanlar; 377<!--=faz8_turkiye.json#tek_kare/eski/tum/kare--> karede 1 kez yanlış yere güvendi. Bu veri bir kez, en sonda ölçüldü |
| **%100<!--=faz6_kapali.json#haritalar/eski/vardi/deger*100-->** | Benzetimde eski haritayla hedefine varan uçuş (30<!--=faz6_kapali.json#haritalar/eski/ucus--> uçuş, 200-1200 m). Aynı yollarda harita kullanmadan: %67,5<!--=faz6_kapali.json#haritalar/odometri/vardi/deger*100--> |
| **%94,6<!--=faz24_donus.json#olcum/temiz/iz/evde*100-->** | Gerçek drone kareleri bilgisayarda oynatılınca, harita ve GPS olmadan eve varan dönüş (45<!--=faz24_donus.json#olcum/temiz/donus--> dönüş, yol ortancası 916<!--=faz24_donus.json#olcum/temiz/yol_ortanca_m--> m) |

"Bulundu", konumun gerçeğinden en çok 25 m uzak çıkması demektir. Ölçütler ölçümden önce yazıldı; tutmayanlar da aşağıdaki tabloda.

## Neyin gerçek, neyin benzetim

| | |
|---|---|
| **Gerçek** | Uydu haritaları, afetten sonraki drone mozaikleri; hazır veri setlerinden bir uçak ve dokuz drone uçuşunun kareleri |
| **Benzetim** | Ana sonuçlardaki kamera (kareler mozaikten kesildi), pusula ve yükseklik hataları, aracı sistemin yönettiği uçuşlar |
| **Yapılmadı** | Kendi uçuşumuz, sahada deneme, gömülü cihazda ölçüm |

## Ne bulundu

- **Eski haritanın zararı yerden yere çok değişiyor.** Jamaika'da bir yerde tek karede bulunan kare %78,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-bn40*100-->'ten %8,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-bn40*100-->'e düştü, Florida'da neredeyse fark çıkmadı.
- **Ayrı bir deneyde kayıp haritanın yaşından değil, afetten geldi.** Ağır hasarlı yerler bilerek seçildi; afetin payı dört yerin üçünde görüldü (ortalama 12,2<!--=faz14_afet_yas.json#afet_ortalama*100--> puan), 2-4 yıllık yaşın payı dört şehrin hiçbirinde.
- **Harita değiştikçe sistem susuyor.** Tek karede güvenip yanıldığı kare, bütün karelerin %1'inden az.
- **Onarılan harita benzetimdeki ikinci uçuşta daha çok kare buldurdu.** Başarı %62,6<!--=faz5_onarim.json#onarim/eski/basari/deger*100-->'dan %83,0<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari/deger*100-->'a çıktı. Hiçbir şeyin değişmediği yerler daha çok kazandığı için bunun değişimi onarmaktan geldiği gösterilemedi.
- **Harita 1 km boyunca yokken uçuş dağılmadı.** 3 km'lik benzetim uçuşlarında geliştirme yerlerinin 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus-->'inde, yeni bölgelerin 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus-->'ünde yol doğru bitti. Yeni bölgelerden birinde (Haiti) ise 500 m'lik boşluk bile uçuşu bozdu.
- **Uçuş filtresi yanlış yerden kendini kurtaramıyor.** Benzetimdeki iki deneme de aracı gereksiz yere durdurdu, özellik kapalı.

Bütün tablolar, aralıklar ve yer yer sonuçlar: **[ayrıntılı sonuçlar](docs/rapor/sonuclar.md)**.

## Hedefler

Hepsi ölçümden önce yazıldı ([karar kayıtları](docs/adr)).

| Konu | Hedef | Sonuç | |
|---|---|---|---|
| Harita ile mozaiği hizalama | Haritaya bilerek eklenen kayma, haritaların en az %90'ında geri bulunmalı | İkinci yöntemle %93,1<!--=faz2_hizalama_ortak.json#kapi/gecen_oran*100-->; bağımsız iki yarının uyuşması da istenince %84,5<!--=faz2_hizalama_ortak.json#kapi/gecen_ve_yarilari_uyusan_oran*100-->. İlk yöntem %84,6<!--=faz2_referans.json#kapi/dort_kaymada_da_gecen_oran_olculebilen*100--> ile tutmamıştı | Tuttu |
| Eşleştirme | Değişmemiş yerlerde en iyi eşleştiriciyle karelerin en az %70'i 25 m içinde | RoMa ile %73,5<!--=faz3_tek_kare.json#kapi/basari_25/deger*100-->; sistemin kullandığı daha hızlı ALIKED ile %55,9<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100--> | Tuttu |
| Hata sınırı | Gerçek konum hatası, sistemin verdiği sınırı karelerin en çok %20'sinde (en kötü yerde %40'ında) aşmalı; afet yaşamamış yerlerde karelerin en az %50'si cevaplanmalı | %14,6<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/25/asim*100-->, en kötü yer %38,6<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/25/en_kotu_asim*100-->, cevap %52,4<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/kontrol/25/kullanilabilirlik*100--> | Tuttu |
| Onarım | Başarı artmalı, yanlış güven en çok 2 puan artmalı, bozulan kare en çok %5 | Başarı 20,4<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari_artisi/deger*100--> puan arttı, bozulan kare %1,2<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/zarar/deger*100--> | Tuttu |
| Motor hızı (ekran kartı) | Karelerin %95'i en çok 500 ms | 366<!--=faz6_motor_2.json#sekiz/sure_p95_ms--> ms (ilk ölçümde 829<!--=faz6_motor.json#ekran-karti/sure_p95_ms--> ms ile tutmamıştı) | Tuttu |
| Motor belleği (ekran kartı) | En çok 2 GB | 2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB (sınır 2048 MB) | Tuttu |
| Motor, Python ile aynı mı | Fark ortancası en çok 50 cm; karelerin en çok %5'inde 2 m üstü | Aynı ayardaki Python'a göre ortanca 0,02<!--=faz6_motor_2.json#sekiz/medyan_fark_m--> m; %3,1<!--=faz6_motor_2.json#sekiz/fark_2m_ustu_orani*100--> kare 2 m üstü (ilk ölçümde %7,1<!--=faz6_motor.json#ekran-karti/fark_2m_ustu_orani*100--> ile tutmamıştı) | Tuttu |
| Filtrenin bilmediği hareket hatası | Başarı en çok 10 puan düşmeli, emin olup yanıldığı kare en çok %5 | Başarı farkı en kötü durumda -8,1<!--=faz13_hareket_2.json#filtre/G4/roller/kontrol/basari_farki/deger*100--> puan, emin olup yanıldığı kare %4,6<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100--> (ilk ölçümde dört durumun üçü tutmamıştı) | Tuttu |
| GPS uyarısı | 25 m kaymadan önce uyarı en az %90, temiz uçuşta yanlış alarm en çok %5 | Uyarı %97,6<!--=faz15_uyari.json#gps/ortalama/etkinken*100-->, yanlış alarm %2,5<!--=faz15_uyari.json#gps/yanlis_alarm/deger*100--> | Tuttu |
| Uzun uçuş, 1 km haritasız | 3 km'lik uçuşların en az %80'i sonunda 25 m içinde | Geliştirme yerlerinde 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus-->, yeni bölgelerde 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus--> uçuş | Tuttu |
| Görüntüyle geri dönüş | Dönüşlerin en az %90'ı, görüntü kesilince %80'i eve 25 m içinde varmalı | Gerçek drone karelerinde %94,6<!--=faz24_donus.json#olcum/temiz/iz/evde*100--> ve %94,6<!--=faz24_donus.json#olcum/kesinti/iz/evde*100--> | Tuttu |
| Yalnız görüntüden hareketle sapma | Yaklaşık 800 m sonunda ortanca sapma yolun en çok %3'ü | Benzetimde %2,6<!--=faz13_hareket.json#benzetim/tam/ortanca*100-->, gerçek karelerde %4,7<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100--> | **Tutmadı** |
| Filtrenin kendini kurtarması | 30 uçuşun en az 29'u hedefe varmalı | İki denemede de araç gereksiz yere durdu; özellik kapalı bırakıldı | **Tutmadı** |
| Yerleşimli arama | Görülmemiş yerlerde tek kare başarısı en az 5 puan artmalı | %82,4<!--=faz17_yerlesim.json#tek_kare/bugunku/basari/deger*100--> yerine %86,5<!--=faz17_yerlesim.json#tek_kare/yeni/basari/deger*100-->, artış 4,1<!--=faz17_yerlesim.json#tek_kare/fark/basari/deger*100--> puan; arama değiştirilmedi | **Tutmadı** |
| "Bu bölgede harita tutmuyor" uyarısı | Haritasız yolların en az %80'i yakalanmalı | Yeni bölgelerde %45,0<!--=faz18_uzun_ucus.json#yeni/uyari/yakalama/oran/deger*100-->; uyarı eklenmedi | **Tutmadı** |
| GPS uyarısı, C++ motorunun 60 kaydında | Aynı sınır: yanlış alarm en çok %5 | %6,3<!--=faz15_uyari.json#gps_motor/yanlis_alarm/deger*100-->; ölçüt 152 uçuşluk kümeyle konmuştu, uyarı ekranda kaldı | **Tutmadı** |

## Demo

Docker kurulu olmalı.

```sh
docker compose up --build
```

Sonra <http://127.0.0.1:8080>. İlk derleme modelleri kaynağından indirip ONNX'e çevirir. Örnek bölge Canoas, Brezilya (2024 sel).
Demoda üç iş yapılır: uçuşu izleyip konumun ne kadar güvenilir olduğunu görmek, sistemin neden emin olmadığına bakmak, haritanın
değiştiği yerleri inceleyip onarımı onaylamak.

Kayıtlı üç uçuş her bilgisayarda açılır. **Canlı uçuş için NVIDIA ekran kartı gerekir**, işlemcide bir kare yaklaşık 40 saniye sürer:

```sh
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

İlk açılışta harita özellikleri hesaplanır; bu 1-2 dakika sürer ve yaklaşık 500 MB yer tutar. Sonraki açılışlarda saklanan dosya kullanılır.

## Kendi bölgeniz

Aynı yerin iki GeoTIFF görüntüsü yeter: eski bir uydu haritası (piksel boyu en çok 1 m) ve yeni bir drone mozaiği (en çok 0,3 m).

```sh
uv sync --group model
uv run python scripts/bolge_ekle.py harita.tif mozaik.tif benim-paketim --ad "Bölgenin adı" --harita-tarihi 2024-05-01 --mozaik-tarihi 2024-06-10
PAKET=./benim-paketim docker compose up --build
```

PowerShell'de son satır: `$env:PAKET="./benim-paketim"; docker compose up --build`.

Komut iki görüntüyü hizalar, drone karelerini haritada arar ve değişen alanları çıkarır. Hizalama güvenilir değilse, görüntüler aynı yeri göstermiyorsa
ya da harita bulutluysa paket yazmaz, nedenini söyler. Yeni pakette kayıtlı uçuş yoktur; uçuşu izlemek için NVIDIA ekran kartı gerekir.

Hiç kullanılmamış 8<!--=faz23_yeni_bolge.json#bolge--> bölgede denendi: 5<!--=faz23_yeni_bolge.json#acilan--> bölge açıldı, 3<!--=faz23_yeni_bolge.json#anlasilir_durma--> bölgede komut nedenini söyleyip durdu (biri çok küçüktü, ikisinde harita mozaiği
kaplamıyordu). En uzunu 9<!--=faz23_yeni_bolge.json#en_uzun_dk--> dakika sürdü. Açılması haritanın iyi olduğunu göstermez: Haiti'deki bölgede 338<!--=faz23_yeni_bolge.json#bolgeler/3/kare--> karenin yalnız 8<!--=faz23_yeni_bolge.json#bolgeler/3/guvenilir--> tanesi
güvenilir bulundu. Böyle bir pakette ekranda uyarı çıkar ([ADR 0019](docs/adr/0019-tek-komutla-yeni-bolge.md)).

## Nasıl çalışıyor

1. Kare, pusula ve barometreyle kuzeye çevrilir ve harita ölçeğine getirilir.
2. DINOv2 en benzer beş harita parçasını bulur, ALIKED + LightGlue her birinde nokta eşler.
3. Eğim bilindiği için dört bilinmeyenli (doğu, kuzey, yükseklik, yön) konum iki noktalı RANSAC ile çözülür.
4. Her cevaba metre cinsinden bir hata sınırı verilir. Tek karede ve onarımda sınır 25 m'yi aşarsa cevap kabul edilmez.
5. Parçacık filtresi, hareket tahminini harita ölçümleriyle birleştirir; sınırı geniş ölçümlere daha az ağırlık verir.
6. Uçuştan sonra kareler üç kapıdan geçerse haritaya yama olarak yazılır. Eski harita silinmez, yama geri alınabilir.

Araştırma kodu Python, uçuş motoru C++ (ONNX Runtime, OpenCV), arayüz Next.js. C++ motoru, Python'un ürettiği altın veriyle CI'da
karşılaştırılır.

| Klasör | İçerik |
|---|---|
| `src/yitik/` | Geometri, eşleştirme, filtre, güven, onarım |
| `scripts/` | Veri hazırlığı ve deneyler |
| `motor/` | C++ motoru ve testleri |
| `arayuz/` | Operatör arayüzü |
| `results/` | Raporlanan bütün sayıların kaynağı |
| `docs/adr/` | Ölçümden önce yazılan kabul ölçütleri |
| `docs/ogrenme/` | Yöntemlerin sade matematik anlatımı |

## Geliştirme

```sh
uv sync                     # testler ve demo için
uv sync --group model       # deneyler ve model aktarımı için
uv run pytest -q
docker build --target gelistirme -t yitik-motor-dev motor
cd arayuz && npm ci && npm test
```

## Sınırlar

- **Gerçek uçuş yapılmadı.** Ana sonuçlardaki kareler drone mozaiklerinden kesildi; titreşim, hareket bulanıklığı ve gerçek lens hatası yok. Gerçek karelerle denemeler küçük ve hazır
  veriyle.
- **Başlangıç bilgisi var sayılır.** Sistem bütün dünyada değil, gerçek yere en çok 200 m uzak bir tahminin çevresinde arar; pusula, yükseklik ve eğim gürültülü ama var kabul edilir.
- **Afet örneği az.** Eski ve güncel harita karşılaştırması beş yerden, onarım iki afet yerinden geliyor. En çok değişen haritaların bir kısmı ana tablolara giremedi; sonuçlar bu yönden iyimser.
- **Hata sınırı garanti değildir.** Yeni bir yerde beklenenden sık aşılabilir.
- **Gerçek sis, duman ya da gece görüntüsü yok.**

Tam liste [ayrıntılı sonuçların sonunda](docs/rapor/sonuclar.md#sınırlar).

## Veri ve lisanslar

Ham veri depoda yok.

- [OpenAerialMap](https://openaerialmap.org): drone mozaikleri. Çoğu CC BY 4.0; bölge listesi [burada](docs/arastirma/05-veri-kontrolu.md).
- [Maxar Open Data](https://registry.opendata.aws/maxar-open-data/): afet öncesi ve sonrası uydu görüntüsü. CC BY-NC 4.0.
- [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/): yalnız arazi eğimi sorusunda. © DLR e.V. 2010-2014 ve © Airbus Defence and Space GmbH 2014-2018; COPERNICUS kapsamında Avrupa Birliği ve ESA sağlar.
- [VPAIR örnek paketi](https://zenodo.org/records/6473989) (Schleiss, Rouatbi, Cremers): gerçek uçak kareleri ve konumları. CC BY 4.0. Kareler depoda yok.
- [RescueNet](https://springernature.figshare.com/collections/6647354) (Rahnemoonfar ve ark. 2023): kasırga sonrası gerçek drone kareleri. CC0. Kareler depoda yok.

Maxar görüntüsü yüzünden sonuçlar ticari olmayan kullanım içindir. Demo paketi (`demo/paket`) Maxar görüntüsü içerdiği için o da CC BY-NC 4.0 ile paylaşılır.

Modeller: ALIKED (BSD-3), LightGlue (Apache-2.0), DINOv2 (Apache-2.0), LoFTR (Apache-2.0), RoMa (MIT).

## İlgili çalışmalar

- [GeoAnchor / Knowing When You Do Not Know](https://arxiv.org/abs/2612.00042): DINOv2, LoFTR ve parçacık filtresiyle konum bulma.
  Bu projedeki akışın genel düzeni ona yakındır; kodu kullanılmadı.
- [Localization Is Sufficient for GPS-Denied Aerial Navigation](https://arxiv.org/abs/2611.37888): afet öncesi ve sonrası uydu
  görüntüsüyle hedefe ulaşma.
- [OrthoSLAM](https://arxiv.org/abs/2612.04261): farklı yılların ortofotolarıyla gerçek uçuşta konum bulma.
- [CRASAR-U-DROIDs](https://arxiv.org/abs/2407.17673): afet drone görüntüsü veri seti.

Tam liste: [docs/arastirma/01-yakin-calismalar.md](docs/arastirma/01-yakin-calismalar.md).
