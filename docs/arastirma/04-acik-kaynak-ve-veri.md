# Açık kaynak ve veri taraması (28 Aralık 2026)

Kanıt harfleri: **V** doğrudan sorgulandı (API, dosya başlığı, lisans dosyası), **D** depo ya da veri kartının beyanı,
**T** makale metni, **K** genel bilgiden, bu taramada doğrulanmadı, **Ç** bizim çıkarımımız.

Hiçbir yere giriş yapılmadı, koşul kabul edilmedi. Büyük veri indirilmedi; GeoTIFF başlıkları ve zip dizinleri parça parça
okundu. Hiçbir eşleştirici çalıştırılmadı, yani **hız, VRAM ve doğruluk ölçülmedi.** Lisans notları hukuk görüşü değildir.

## Kısa sonuç

- **Lisansı güvenli eşleştirici:** ALIKED + LightGlue (ana), DISK + LightGlue (ikinci), XFeat (hafif), LoFTR (karşılaştırma).
- **Kullanma:** Magic Leap SuperPoint/SuperGlue ağırlıkları, MASt3R. RoMa v2 (DINOv3 koşulları askerî kullanımı yasaklıyor).
- **Dikkat:** EfficientLoFTR lisansı 15 Eylül 2026'da değişti; kurum projesinde kayıt formu istiyor.
- **CRASAR:** 265 ortomozaik, 52'si drone. Hepsinin içinde koordinat bilgisi var. Büyük dosyaların tamamını indirmek gerekmiyor.
- **Afet öncesi NAIP:** Kilauea dışındaki bütün drone mozaiklerinde tam kapsama var.
- **Kontrol verisi:** VPAIR örnek paketi (CC BY 4.0) ve ODM Caliterra (CC0, NAIP ile 5 gün fark).

## 1. Açık kaynak

### 1.1 Eşleştiriciler ve modeller

"Son commit" varsayılan daldaki son commit tarihidir (**V**). "Ticari" sütunu yalnız yazılan lisansa göredir.

| Proje | Son commit | Kod lisansı | Ağırlık lisansı | Ticari | ONNX |
|---|---|---|---|---|---|
| [LightGlue](https://github.com/cvg/LightGlue) | 2026-10-25 | Apache-2.0 (V) | Apache-2.0 (D). SuperPoint ile kullanılan uç hariç, aşağıya bak | Evet | Var (LightGlue-ONNX, OpenCV 5) |
| [ALIKED](https://github.com/Shiaoming/ALIKED) | 2024-05-05 | BSD-3 (V) | Depoda, BSD-3 (D) | Evet | Üçüncü taraf dışa aktarımlar, OpenCV 5 desteği |
| [DISK](https://github.com/cvlab-epfl/disk) | 2023-05-05 | Apache-2.0 (V) | Apache-2.0 (D, LightGlue README) | Evet | Var (LightGlue-ONNX v1.0.0 ve v2.0 sürümleri) |
| [SuperPoint (Magic Leap)](https://github.com/magicleap/SuperPointPretrainedNetwork) | 2020-02-14 | Akademik/kâr amaçsız, **yalnız ticari olmayan** (V) | Aynı | **Hayır** | Var ama lisans aynı |
| [SuperPoint (rpautrat)](https://github.com/rpautrat/SuperPoint) | 2025-05-05 | MIT (V) | `superpoint_v6_from_tf.pth` MIT olarak sunuluyor (D) | Evet (beyana göre) | Bu ağırlık için aranmadı |
| [SuperGlue](https://github.com/magicleap/SuperGluePretrainedNetwork) | 2022-02-15 | Yalnız ticari olmayan (V) | Aynı | **Hayır** | - |
| [XFeat](https://github.com/verlab/accelerated_features) | 2025-01-15 | Apache-2.0 (V) | Depoda (`xfeat.pt` 6 MB, `xfeat-lighterglue.pt` 11 MB) (V) | Evet | Üçüncü taraf: [kornia/xfeat](https://huggingface.co/kornia/xfeat), XFeat-ONNX; OpenCV 5 |
| [LoFTR](https://github.com/zju3dv/LoFTR) | 2023-08-03 | Apache-2.0 (V) | Ayrı lisans yazılmamış (Ç: eğitim verisi koşullarına bak) | Büyük olasılıkla | Üçüncü taraf ([loftr2onnx](https://github.com/oooooha/loftr2onnx), lisanssız) |
| [EfficientLoFTR](https://github.com/zju3dv/EfficientLoFTR) | 2026-09-15 | **PRL v1.0** (V). Önceki commit Apache-2.0 | Ayrı yazılmamış | Kayıtla evet | Üçüncü taraf (Hugging Face) |
| [RoMa](https://github.com/Parskatt/RoMa) | 2026-01-23 | MIT (V) | MIT; içindeki DINOv2 Apache-2.0 (D) | Evet | Bulunamadı |
| Tiny RoMa (aynı depo) | 2026-01-23 | MIT | XFeat üstüne kurulu (D) | Evet | Bulunamadı |
| [RoMa v2](https://github.com/Parskatt/RoMaV2) | 2026-04-20 | MIT (V) | DINOv3 kısmı DINOv3 lisansında (D); ağırlık 1,1 GB | Koşullu | Bulunamadı |
| [MINIMA](https://github.com/LSXI7/MINIMA) | 2025-10-09 | Apache-2.0 (V) | Depo Apache-2.0; `minima_lightglue` SuperPoint'e bağlı (D). `minima_eloftr` için PRL'i de kontrol et (Ç) | Kısmen | Bulunamadı |
| [MASt3R](https://github.com/naver/mast3r) | 2025-06-30 | CC BY-NC-SA 4.0 (V) | Aynı, ek olarak eğitim verisi koşulları (`CHECKPOINTS_NOTICE`) | **Hayır** | Bulunamadı |
| [DINOv2](https://github.com/facebookresearch/dinov2) | 2026-06-03 | Apache-2.0 (V) | Apache-2.0 (D). Depodaki XRay-DINO ve Cell-DINO ticari değil | Evet | Var ([onnx-community](https://huggingface.co/onnx-community/dinov2-small-ONNX)) |
| [DINOv3](https://github.com/facebookresearch/dinov3) | 2026-07-15 | DINOv3 License (V) | Aynı; indirme onaya bağlı (V) | Koşullu; **askerî, silah, ITAR kullanımı yasak** | Üçüncü taraf örnekler |
| [AnyLoc](https://github.com/AnyLoc/AnyLoc) | 2024-03-13 | BSD-3 (V) | DINOv2 + VLAD sözlüğü; sözlük lisansı ayrıca doğrulanmadı | Evet (kod) | Bulunamadı |
| [SALAD](https://github.com/serizba/salad) | 2025-10-27 | **GPL-3.0** (V) | Ayrı yazılmamış | GPL koşuluyla | Üçüncü taraf (Hugging Face) |
| [MegaLoc](https://github.com/gmberton/MegaLoc) | 2026-07-28 | MIT (V) | MIT (V, HF kartı); eğitim verisi paylaşılmıyor | Evet | Bulunamadı; ağırlık 915 MB |

"Bulunamadı": GitHub ve Hugging Face'te ad araması yapıldı, hazır dışa aktarım çıkmadı. Yapılamaz demek değildir.

LoFTR deposu, optimal transport kodunu SuperGlue'nun kısıtlı lisansı yüzünden dağıtmadığını yazıyor (D). Varsayılan dış
ortam modeli için bunu kullanıp kullanmayacağımız kurulumda kontrol edilmeli.

### 1.2 Araçlar ve örnek projeler

| Proje | Son commit | Lisans | Bizim için |
|---|---|---|---|
| [GeoAnchor](https://github.com/YusufGUNEL/GeoAnchor) | 2026-12-10 | MIT (V; GitHub "NOASSERTION" diyor ama dosya MIT) | Parçacık filtresi, kabul oranı eşiği, deney düzeni. Veri setleri kendi koşullarında |
| [gnss-denied-nav](https://github.com/koksalan/gnss-denied-nav) | 2026-10-07 | MIT (V) | SITL kapalı döngü, INT8 ONNX notları. **SuperPoint kullanıyor**, o kısmı kopyalama |
| [LightGlue-ONNX](https://github.com/fabio-sim/LightGlue-ONNX) | 2026-07-30 | Apache-2.0 (V) | Hazır `.onnx` dosyaları. Son sürüm (v3.0) RaCo+ALIKED; DISK eski sürümlerde |
| [kornia](https://github.com/kornia/kornia) | 2026-12-27 | Apache-2.0 (V) | LightGlue, LoFTR, ONNX yardımcıları |
| [deep-image-matching](https://github.com/3DOM-FBK/deep-image-matching) | 2026-12-14 | BSD-3, **yerel özellikler ve eşleştiriciler hariç** (V) | Karşılaştırma aracı; her modelin lisansı ayrı |
| [OpenCV](https://github.com/opencv/opencv) | 2026-12-25 | Apache-2.0 (V) | 5.x dalında ALIKED, DISK, XFeat, LightGlue C++ kodu ve `samples/cpp/features_lightglue.cpp` var (V). 4.x dalında yok |
| [ArduPilot](https://github.com/ArduPilot/ardupilot) | 2026-12-27 | GPL-3.0 (V) | Ayrı süreç olarak MAVLink ile konuş; kodunu projeye katma (Ç) |
| [rerun](https://github.com/rerun-io/rerun) | 2026-12-28 | MIT veya Apache-2.0 (V) | Kayıt ve görselleştirme |
| [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js) | 2026-12-28 | BSD-3 (V, lisans metni) | Web harita |

**Windows 11'de SITL:** ArduPilot belgesi en kolay yolun WSL olduğunu söylüyor; Cygwin ile yerel Windows yolu
"önerilmiyor" ve eski (V, [sayfa](https://ardupilot.org/dev/docs/sitl-native-on-windows.html)). Docker için ana depoda
`Dockerfile` var; üçüncü taraf [radarku/ardupilot-sitl-docker](https://github.com/radarku/ardupilot-sitl-docker)
(Apache-2.0, 2025-07) da kullanılabilir. Öneri: WSL2 (Ç). Denenmedi.

### 1.3 Seçim

| Sıra | Seçim | Neden |
|---|---|---|
| 1 | ALIKED + LightGlue | BSD-3 + Apache-2.0, OpenCV 5 ile C++ yolu hazır |
| 2 | DISK + LightGlue | Apache-2.0, hazır ONNX dosyaları |
| 3 | XFeat (+LighterGlue) | Apache-2.0, çok küçük model |
| 4 | LoFTR | GeoAnchor'da ilgisiz görüntüde susabildiği bildirilmiş (D) |
| Yalnız deney | RoMa | Güçlü ama GeoAnchor yanlış yerde de eşleşme ürettiğini bildiriyor (D). Bu, bizim araştırma sorumuzun tam konusu |

Konum arama (retrieval) için: DINOv2-small + kendi VLAD katmanı ya da MegaLoc.

## 2. CRASAR-U-DROIDs

Kaynak: [veri kartı](https://huggingface.co/datasets/CRASAR/CRASAR-U-DROIDs), CC BY 4.0, girişsiz (V). Sürüm
`5b7d32ca` (13 Kasım 2026). 996 dosya, 218,8 GB (V).

### 2.1 Klasör düzeni

```
statistics.csv                 # her mozaik için olay, tarih, GSD, bina sayıları
format/                        # JSON şemaları
{train,valid,test}/
  imagery/{UAS,UAS_DSM,SATELLITE,CREWED}/*.geo.tif
  annotations/{UAS,SATELLITE,CREWED}/
      building_damage_assessment/<mozaik>.json
      building_alignment_adjustments/<mozaik>.json
  annotations/UAS/road_damage_assessment/, road_alignment_adjustments/
```

| Kaynak | Mozaik | Boyut |
|---|---|---|
| Drone (UAS) | 52 | 195,6 GB |
| Uydu | 160 | 10,8 GB |
| İnsanlı uçak | 53 | 11,6 GB |
| DSM (yükseklik; sayıma girmez) | 29 | 0,5 GB |

Tam liste (265 satır, boyut, GSD, merkez, sınır kutusu, EPSG, NAIP yılları, hizalama ölçüsü):
[`crasar_envanter.csv`](crasar_envanter.csv).

### 2.2 Drone mozaikleri, afete göre (V)

| Afet (tarih, K) | Sayı | GB | GSD (m) | Yer (ABD Census geocoder) | En yakın afet öncesi NAIP |
|---|---|---|---|---|---|
| Ian (2022-09-28) | 25 | 87,9 | 0,020-0,047 | Lee ve Charlotte, FL | 2021 (Aralık), 0,6 m |
| Ida (2021-08-29) | 5 | 18,0 | 0,025-0,032 | Grand Isle ve Terrebonne, LA | 2019-08, 0,6 m |
| Harvey (2017-08-25) | 4 | 14,0 | 0,019-0,037 | Fort Bend, TX | 2016, 1,0 m |
| Laura (2020-08-27) | 2 | 4,4 | 0,039-0,040 | Orange, TX | 2018-11 / 2019-07, 0,6 m |
| Michael (2018-10-10) | 2 | 26,2 | 0,020 | Mexico Beach, FL | 2017-11, 1,0 m |
| Idalia (2023-08-30) | 2 | 1,2 | 0,127 | Taylor ve Dixie, FL | 2021-11, 0,6 m |
| Mayfield hortumu (2021-12-10) | 3 | 32,7 | 0,022-0,031 | Mayfield ve Bowling Green, KY | 2020-05, 0,6 m |
| Champlain Towers (2021-06-24) | 1 | 1,3 | 0,018 | Surfside, FL | 2019-11, 0,6 m |
| Mussett Bayou yangını (2020-05-06) | 5 | 6,2 | 0,020-0,044 | Walton, FL | 2019-11, 0,6 m |
| Kilauea (2018-05-03) | 3 | 3,7 | 0,065-0,078 | Leilani Estates, HI | **Yok** |

Afet tarihleri genel bilgiden yazıldı (K); NAIP süzgeci bunlara göre yapıldı.

**Veri tutarsızlığı:** `0827-B-02` "Hurricane Laura" olarak işaretli ama `statistics.csv` çekim tarihi 2017-09-03
(Harvey zamanı). Konumu Orange, TX. Hangisinin doğru olduğu belli değil; CSV'deki NAIP seçimi Laura'ya göre. Bu mozaiği
netleşene kadar kullanma.

### 2.3 Koordinat bilgisi nasıl alınır

Her `.geo.tif` GeoTIFF'tir; 294 görüntü dosyasının hepsinde EPSG kodu ve dönüşüm okundu (V). Çoğu UTM; Champlain
Towers EPSG:2236 (birim **feet**). Hasar JSON'larında poligonlar hem piksel hem `EPSG:4326` olarak veriliyor (D, örnek V).

```python
import rasterio
from rasterio.windows import from_bounds
url = "/vsicurl/https://huggingface.co/datasets/CRASAR/CRASAR-U-DROIDs/resolve/main/<repo_path>"
with rasterio.open(url) as s:
    print(s.crs, s.transform, s.bounds, s.overviews(1))
```

**Bu bilgisayarda bir sorun:** kurulu `rasterio`, `/vsicurl` ile `UnicodeDecodeError` verdi. Neden büyük olasılıkla
kullanıcı klasöründeki Türkçe harf (Ç). Envanter için saf Python `tifffile` kullanıldı. Projede Python ortamını ve veriyi
yalnız ASCII harfli bir yola kur (örneğin `C:\dev\...`).

**Büyük dosyayı indirmeden okumak:** mozaiklerin çoğu döşemeli ve iç küçültülmüş kopyalı (V):

| Mozaik | Tam dosya | ~0,3 m katman | ~0,5-0,6 m katman |
|---|---|---|---|
| 10142018-MexicoBeach | 15,0 GB | 63 MB (0,31 m) | 17 MB (0,62 m) |
| 20211214-Mayfield | 18,2 GB | 252 MB (0,25 m) | 62 MB (0,50 m) |

NAIP ile eşleme için bu katmanlar yeter (Ç). İstisnalar: Steinhatchee ve Jena'da küçültülmüş kopya yok (0,55-0,65 GB);
Lancaster ve Champlain döşemeli değil.

### 2.4 Bina poligonları görüntüyle ne kadar kayık

Makale: Manzini ve ark., [Non-Uniform Spatial Alignment Errors in sUAS Imagery From Wide-Area
Disasters](https://arxiv.org/abs/2405.06593) (RO-MAN 2025). Sayılar (**T**):

| Ölçü | Değer |
|---|---|
| Kapsam | 51 drone mozaiği, 21.608 bina, 7.880 düzeltme oku |
| Ortalama kayma | 75,36 px = **2,46 m** |
| Ortanca kayma | 59,5 px = **2,01 m** |
| Mozaik ortalamaları | 0,72 m ile 8,40 m arası |
| Düzeltme öncesi/sonrası IoU | ortanca 0,68 |

Kayma **tek tip değil**: aynı mozaik içinde yön ve uzunluk değişiyor, tek bir kaydırma ya da doğrusal dönüşüm yetmiyor (T).

**Düzeltme dosyası:** `[[[x_eski, y_eski], [x_yeni, y_yeni]], ...]`, mozaik pikseli. Her poligon köşesine en yakın okun
kayması uygulanır (D).

**Bizim hesabımız (V, güncel dosyalardan):** 52 mozaikte 7.881 ok. En az 5 oklu 49 mozaikte mozaik ortancasının ortancası
2,31 m; en iyi 0,73 m, en kötü 8,38 m. Mozaik başına değerler CSV'de (`align_median_m`, `align_p90_m`).

**Bunun bize etkisi (Ç):**
- Mozaiğin GeoTIFF koordinatı metre altı doğruluk verisi **değildir**. 2-8 m'lik sapma beklenmeli.
- Oklar, Microsoft bina poligonlarına göre. Poligonun kendi hatası da var; NAIP'in de kendi yatay hatası var (bu
  taramada doğrulanmadı). Okları doğrudan "mozaik hatası" sayma.
- Konum hatası ölçmeden önce mozaiği değişmemiş yapılardan (yol kavşağı, köprü) NAIP'e elle ya da yarı otomatik hizala.

Veri makalesi: [arXiv 2407.17673](https://arxiv.org/abs/2407.17673). Ayrıca uydu ve drone hasar etiketlerinin %29,02
oranında uyuşmadığını bildiren bir çalışma var ([2505.08117](https://arxiv.org/abs/2505.08117), D).

## 3. Afet öncesi görüntü

### 3.1 NAIP (Microsoft Planetary Computer)

- STAC: `https://planetarycomputer.microsoft.com/api/stac/v1`, koleksiyon `naip`. Girişsiz sorgu çalıştı (V).
- İmza: `https://planetarycomputer.microsoft.com/api/sas/v1/sign?href=<cog-adresi>`. Girişsiz imza alındı ve bir TX
  dosyasının ilk 64 KB'ı okundu (V). COG olduğu için yalnız gereken pencere indirilir.
- Lisans: USGS, NAIP'i **kamu malı** olarak tanımlıyor
  ([National Map indeks servisi](https://index.nationalmap.gov/arcgis/rest/services/USGSNAIPImageryIndex/MapServer/info/iteminfo), V).
  Planetary Computer koleksiyon kaydında lisans alanı ise "proprietary" yazıyor (V). Yayında kaynak olarak
  "USDA FSA NAIP" göster.
- AWS NAIP kovaları "requester pays" olduğu için kullanılmadı.
- **Yıl etiketine değil çekim tarihine bak.** Louisiana'nın "2021" NAIP'i Kasım 2021'de, yani Ida'dan sonra çekilmiş.
  Florida'nın bazı "2021" kareleri 2021-12 / 2022-01 tarihli.

Örnek sorgu:

```bash
curl -X POST https://planetarycomputer.microsoft.com/api/stac/v1/search -H "Content-Type: application/json" \
  -d '{"collections":["naip"],"bbox":[BATI,GÜNEY,DOĞU,KUZEY],"datetime":"2010-01-01T00:00:00Z/AFET_TARİHİ"}'
```

CSV'deki `naip_pre_years`: afetten önce çekilmiş ve mozaik kutusunun en az %99'unu kaplayan yıllar (15×15 nokta
örneklemesiyle). `naip_latest_pre`: bunların en yenisi, tarih ve GSD.

**Hawaii:** Puna bölgesi için PC'de 2018 öncesi NAIP yok; Hawaii Adası'nda görülen kareler 2022 tarihli (V). Aramada
USGS/NOAA'da hazır bir patlama öncesi ortofoto da bulunamadı. Kilauea'yı şimdilik dışarıda bırak.

### 3.2 Maxar Open Data

[Katalog](https://github.com/opengeos/maxar-open-data): CC BY-NC 4.0 (Maxar verisi). CRASAR olaylarından yalnız **Ian** ve
**Idalia** var (V). Afet öncesi kareler (nokta: mozaik merkezi):

| Bölge | Afet öncesi tarihler |
|---|---|
| Fort Myers çevresi (Ian) | 2021-04 (0,92 m), 2021-05, 2021-12, 2022-01 (0,57 m) |
| Boca Grande (Ian) | 2022-01 ile 2022-07 arası (0,38-0,53 m) |
| Steinhatchee (Idalia) | 2017-10 (0,49 m), 2020-12 (0,34 m), 2022-05 (0,38 m) |

Harvey, Ida, Michael, Laura, Mayfield, Champlain için Maxar listesinde olay yok. NAIP yetiyor; Maxar yalnız "harita yaşı"
deneyi için ek olabilir.

## 4. Değişmemiş kontrol verisi

Amaç: harita eskimemişken sistemin gerçek karelerde ne yaptığını ölçmek.

| Veri | Lisans | Girişsiz indirme | İçerik | Not |
|---|---|---|---|---|
| **VPAIR örnek** | CC BY 4.0 (V, Zenodo) | Evet, [861 MB](https://zenodo.org/api/records/6473989/files/vpair_sample.zip/content) | 200 gerçek kare + pozlar, 200 çeldirici (V, zip dizini) | Hafif uçak, >300 m, Almanya. Tam set (20,5 GB) yalnız akademik (D) |
| **ODM Caliterra** | CC0 (V, `license.html`) | Evet, [zip ~272 MB](https://codeload.github.com/OpenDroneMap/odm_data_caliterra/zip/refs/heads/master) | 77 gerçek kare, EXIF GPS, TX, 2014-10-19 | NAIP 2014-10-14 (**5 gün fark**). Yön/yükseklik etiketi yok |
| ODM Bellus | CC0 (V) | Evet ([depo](https://github.com/OpenDroneMap/odm_data_bellus)) | 122 kare, ~753 MB, Ohio, 2015-07-31 | NAIP 2015-07-16 |
| ODM Aukerman / Lewis / Seneca / Zoo | CC0 (V) | Evet | 77 / 145 / 167 / 524 kare, Ohio | EXIF GPS var (ilk karede V), NAIP var |
| [UAV-VisLoc](https://github.com/IntelliSensing/UAV-VisLoc) | **Lisans yazılmamış** (V: depo ve makale) | Google Drive / Baidu | 6.742 kare, 11 uydu haritası, 16,4 GB (D) | Uydu kısmı Google Earth (T). GeoAnchor "ticari değil" diyor (D). Uçuş bazında resmî paket yok; yalnız tam set ve 2,04 GB [örnek](https://drive.google.com/file/d/16tY7tPZiNIoyAhknvyXnp0jAfccIcHtL/view?usp=sharing) |
| [AerialVL](https://huggingface.co/datasets/hmf21/AerialVL) | CC BY 4.0 (V, HF); kod MIT | Evet | 145,7 GB, bölünmüş zip (V) | Harita karoları Google Earth'ten (D). Parça parça açılamaz |
| [DenseUAV](https://huggingface.co/datasets/Dmmm997/DenseUAV) | MIT (V, HF) | Evet | 16,7 GB tek zip | Alçak irtifa, kampüs; uçuş sırası için uygun olmayabilir (K) |
| [GTA-UAV-LR](https://huggingface.co/datasets/Yux1ang/GTA-UAV-LR) | Apache-2.0 (V, HF) | Evet | 13,9 GB | **Oyun görüntüsü**, gerçek değil |
| [SUES-200](https://github.com/Reza-Zhu/SUES-200-Benchmark) | Yalnız akademik (D) | Drive / Baidu | Sahne bazlı | Konumlama kontrolü için uygun değil |
| UAVD4L | Lisans yok (V) | Yalnız Baidu | 3B sahne konumlama | Uygun değil |
| [ALTO](https://github.com/MetaSLAM/ALTO) | Depo BSD-3; veri koşulu net değil | Dropbox | Helikopter | İkincil |
| University-1652 | - | - | Kullanılmayacak | Kontrol için uygun değil |
| "World-UAV" | - | Bulunamadı | - | Aranan adla depo çıkmadı |

### 4.1 Afet sonrası ham kareler

| Veri | Lisans | EXIF GPS | Not |
|---|---|---|---|
| [RescueNet](https://springernature.figshare.com/collections/6647354) | **Çelişkili:** Figshare "CC0" (V), GitHub deposu "CC BY-NC-ND" (D) | **Var** (V, test setinden 3 kare) | Michael, Mexico Beach, 2018-10-13. 4000×3000 DJI kareleri. [Test 2,39 GB](https://ndownloader.figshare.com/files/40583084) (450 kare) |
| [FloodNet](https://github.com/BinaLab/FloodNet-Supervised_v1.0) | CDLA-Permissive 1.0 (D) | Bakılmadı | Harvey. Drive/Dropbox |

**RescueNet önemli:** CRASAR'daki Mexico Beach mozaikleriyle aynı yer ve aynı günler. Ham kare + GPS + NAIP 2017 ile
"yıkımdan sonra gerçek kare" deneyi yapılabilir. Lisans çelişkisi yüzünden karelerini yayımlama; yazarlara sor.

FEMA/CAP arşivi ve OpenAerialMap ham kareleri bu taramada incelenmedi.

## 5. Önerilen ilk CRASAR + NAIP çiftleri

Küçük boyut, afet çeşitliliği ve afet öncesi 0,6-1,0 m NAIP ölçütleriyle. Toplam ≈ 11 GB (küçültülmüş katmanlarla
çok daha az).

| # | Drone mozaiği | GB | Afet | NAIP (tarih, GSD) | Bina | Ortanca ok (m) |
|---|---|---|---|---|---|---|
| 1 | 20210901-Cocodrie-2 | 0,29 | Ida | 2019-08-30, 0,6 | 19 | 1,54 |
| 2 | 20230830-SteinhatcheeRiver | 0,55 | Idalia | 2021-11-30, 0,6 | 623 | 1,67 |
| 3 | 20230831-Jena-SteinhatcheeRiverSouth | 0,65 | Idalia | 2021-11-30, 0,6 | 159 | 2,39 |
| 4 | 05-08-2020-MussettBayouFire-NorthOf98 | 0,76 | Yangın | 2019-11-09, 0,6 | 21 | 6,50 |
| 5 | 1002-Palm-Acers.3 | 0,83 | Ian | 2021-12-23, 0,6 | 55 | 4,79 |
| 6 | 1002-Kelly-Road | 0,84 | Ian | 2021-12-23, 0,6 | 175 | 2,58 |
| 7 | 20210901-Cocodrie-3 | 0,87 | Ida | 2019-08-30, 0,6 | 69 | 2,11 |
| 8 | 1001-Harlem-Heights | 0,88 | Ian | 2021-12-23, 0,6 | 988 | 2,04 |
| 9 | 05-08-2020-...-LakeParkCove | 0,94 | Yangın | 2019-11-09, 0,6 | 16 | 2,11 |
| 10 | 090403-Lancaster-Canyon-Gate | 0,96 | Harvey (sel) | 2016-09-28, 1,0 | 648 | 3,64 |
| 11 | 1001-McGregor-College-Pkwy-South.3 | 1,02 | Ian | 2021-12-23, 0,6 | 225 | 2,37 |
| 12 | 05-08-2020-...-DelbertLn | 1,12 | Yangın | 2019-11-09, 0,6 | 37 | 0,78 |
| 13 | 20210901-Cocodrie-1 | 1,24 | Ida | 2019-08-30, 0,6 | 114 | 1,52 |

Ağır yıkım için ek olarak (küçültülmüş katmandan oku): **10142018-MexicoBeach** (NAIP 2017-11) ve **20211214-Mayfield**
(NAIP 2020-05).

Uyarılar (Ç):
- Komşu mozaikler (Cocodrie 1-3, Ian Lee County grubu) bağımsız örnek sayılmamalı.
- Mozaik, ham drone karesi değildir. Mozaikten kesilen "kare" mercek bozulması, eğik bakış ve hareket bulanıklığı
  içermez; sonuçlar iyimser çıkar.
- Bina sayısı yıkım oranı değildir. Hasar sınıfları JSON'lardan ayrıca sayılmalı.

## 6. Açık kalan işler

- Eşleştiricileri RTX 4060 8 GB'de ölçmek (ONNX dışa aktarım dahil).
- RescueNet lisansını yazarlardan netleştirmek.
- `0827-B-02` tarih tutarsızlığını netleştirmek.
- NAIP yatay doğruluk belirtimini okumak; drone-NAIP hizalama yöntemini seçmek.
- LoFTR ağırlıklarının eğitim verisi koşullarını okumak.
