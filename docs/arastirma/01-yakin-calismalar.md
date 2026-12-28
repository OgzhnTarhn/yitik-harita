# Yakın çalışmalar: boşluk hâlâ açık mı? (28 Aralık 2026)

Soru: Uydu haritası artık gerçeği göstermiyorsa (ör. deprem sonrası) drone'un görüntüyle konum bulması ne kadar bozuluyor,
sistem yanıldığını fark ediyor mu, nedenini söyleyebiliyor mu, ilk uçuş haritayı ikinci uçuş için güvenle onarabilir mi?

## Kısa sonuç

- **"Eski harita konumlamayı bozar" artık yeni bir bulgu değil.** Gerçek uçuşla (OrthoSLAM), bilgisayarda üretilmiş (render) videoyla
  (OrthoTrack) ve afet öncesi/sonrası uydu görüntüsüyle (2611.37888) ölçülmüş.
- **"Konumla ve değişimi bul" da yapılmış.** ICCP 2024 bunu gerçek drone görüntüsü ve gerçek değişimle gösteriyor.
- **Bulamadığımız şey:** gerçek afet değişimi altında yanlış güvenin sayıyla ölçülmesi, hatanın nedeninin ölçülerek
  ayrılması ve onarılan haritanın ikinci uçuşa yararının ve zararının (zehirlenme) sınanması.
- **En büyük zayıflığımız kendi verimiz:** elimizdeki drone verisi ham kare değil, mozaik. Ayrıntı en altta.

## Nasıl okundu

| Etiket | Anlamı |
|---|---|
| tam metin | Makalenin tam metni açıldı. Çoğu, sayfayı okuyup soruya cevap veren bir araçla (WebFetch) okundu |
| tam metin* | Yukarıdakine ek olarak ham metin de çıkarıldı; ICCP 2024 baştan sona, diğerlerinde kilit bölümler doğrudan okundu |
| özet | Yalnız özet ya da tanıtım sayfası |
| depo | GitHub sayfası; bağımsız doğrulanmadı |
| üretici iddiası | Şirket patenti ya da ürün bilgisi; deney kanıtı değil |
| ikincil kaynak | Başka birinin aktarımı ya da arama sonucu |

Tablolardaki sayılar makaleye alınmadan önce PDF'ten bir kez daha kontrol edilmeli. Şekillerdeki değerler okunmadı.

## İstenen dokuz çalışma

### 1. GeoAnchor / Knowing When You Do Not Know

Kaynak: [arXiv 2612.00042](https://arxiv.org/html/2612.00042) (tam metin*), [depo](https://github.com/YusufGUNEL/GeoAnchor) (depo)

- **Ne yaptı:** DINOv2 ile aday bulma, LoFTR ile doğrulama, görsel odometri ve parçacık filtresi. UAV-VisLoc'tan 10 gerçek uçuş.
- **Sayılar:** 7 uçuşta medyan hata 8,35-24,79 m. 3 uçuş başarısız (53, 127 ve 648 m). Uçuştan önce ölçülebilen eşleşme oranı
  hatayla ilişkili (ρ = -0,764; eşik yaklaşık %50).
- **Bizim için en önemli bulgu:** RoMa, başarısız uçuşlarda eşleşme oranını %12-42'den %96-100'e çıkarıyor ama uçtan uca sonucu
  bozuyor. Haritanın ilgisiz bir yerinde bile 341 eşleşme veriyor; LoFTR 0 veriyor.
- **Ne yapmadı:** Harita yaşı deneyi, kalibre belirsizlik, hata garantisi, harita onarımı yok. Mevsim ve yıl farkından yalnız söz ediyor.
- **Kendi sınırları:** Tek veri seti ve tek ülke, gömülü cihaz denemesi yok, dik bakış varsayımı. Depo ayrıca Almanya'daki
  VPAIR'de 7,70 m medyan bildiriyor (depo).
- **Lisans:** [LICENSE dosyası var, MIT](https://raw.githubusercontent.com/YusufGUNEL/GeoAnchor/main/LICENSE) (depo). Veri seti kendi koşullarına bağlı.
- **Bize etkisi:** Temel yöntem olarak kullanılabilir. "Bilmiyorum diyebilme" fikrini yeni diye sunamayız. RoMa/LoFTR farkını
  yıkım altında ölçmek doğal bir devam.

### 2. Localization Is Sufficient for GPS-Denied Aerial Navigation

Kaynak: [arXiv 2611.37888](https://arxiv.org/html/2611.37888) (tam metin*)

Doğrulanması istenenler:

| Soru | Cevap |
|---|---|
| (a) Gerçek drone görüntüsü yok mu? | **Doğru, yok.** İki tarafta da hava ve uydu ortofotosu kırpıntıları var. SwissView 10 cm hava ortofotosu, xBD uydu. Yazarlar eğim, bulanıklık ve yükseklik değişiminin eksik olduğunu yazıyor |
| (b) Ölçüt hedefe ulaşma mı? | **Doğru.** SR, SPL ve SCT. Yanlış güven, kalibrasyon ve tek kare doğruluğu ölçülmemiş |
| (c) Harita onarımı yok mu? | **Doğru, yok.** Harita sabit |

| Hedefe ulaşma oranı (SR, %95 aralık) | SwissView (hafif eskime) | xBD (ağır değişim) |
|---|---|---|
| Önerilen yöntem | 0,91 ± 0,05 | 0,60 ± 0,07 |
| Double DQN | 0,74 ± 0,07 | 0,36 ± 0,07 |
| DDPG | 0,76 ± 0,07 | 0,34 ± 0,07 |
| SLAM+A* | 0,51 ± 0,08 | 0,08 ± 0,04 |

- **SLAM+A\* nedir:** SIFT görsel odometrisi ile haritaya mutlak hizalamayı poz grafiğinde birleştirip tek konum tahmini üretiyor,
  A* ile rota planlıyor.
- **Dikkat:** Yazarlar bu yöntemin çöküşünü açıkça "emin ama yanlış" kısıtla açıklıyor. Yani **yanlış güven olgusu adlandırılmış,
  ama sayılmamış.**
- **Garanti:** Yanlış hipotezlerin ne hızla eleneceğine dair kuramsal bir sınır var (Teorem 1, varsayımlara bağlı). Bu, metre
  cinsinden konum hatası sınırı değil.
- **Bize etkisi:** Fikir düzeyinde en yakın rakip. Harita eskimesi için kıyas seti yayımlayacaklarını söylüyorlar; çıkınca bakılmalı.

### 3. NGPS

Kaynak: [arXiv 2607.18936](https://arxiv.org/html/2607.18936) (tam metin)

- **2,94 m doğrulandı:** Beş gerçek uçuşun genel RMSE değeri (altı motorlu drone, 60-150 m, 2-4 m/s, RTK referans). Uçuş başına 1,82-6,04 m.
  Yalnız görsel-ataletsel odometriyle 10,37 m.
- **Güven:** İç nokta oranı, eşleştirici güveni ve yeniden izdüşüm hatasından bir puan üretip ölçüm gürültüsünü ayarlıyor.
  Sabit gürültü 3,29 m, uyarlamalı 2,94 m.
- **Ne yapmadı:** Eski harita deneyi, resmi hata sınırı ve kalibrasyon ölçümü yok. Zamansal değişim tespiti gelecek iş.
- **Bize etkisi:** Bu güven puanı yıkılmış alanda da yüksek kalıyor mu? Sınanabilir, somut bir soru.

### 4. Localization and Change Detection (ICCP 2024)

Kaynak: [PDF](https://users.utcluj.ro/~vivianc/papers/ICCP_2024.pdf) (tam metin*, baştan sona okundu)

- **Ne yaptı:** Drone karesinden bina taban izleri çıkarıyor (Grounded SAM, Depth Anything), OpenStreetMap bina haritasına oturtuyor,
  sonra yeni ve değişmiş binaları işaretliyor.
- **Veri:** Gerçek drone videosu (UAVid, Gronau, Almanya, 2018, yaklaşık 50 m). Harita 2018 ve 2024 OSM. Bölgede gerçek bina
  değişimi ve yıkımı var.
- **Sayılar (tek dizi, seq31, 2024 haritası):** Ortalama konum hatası 1,52 m (en çok 5 m), yön hatası 1 derece, arama alanı 120 x 120 m.
  Görünür alan maskesi olmadan ortalama 6,18 m, en çok 172,62 m.
- **Ne yapmadı:**
  - Değişim tespiti yalnız görsel örneklerle gösterilmiş; doğruluk ya da kaçırma oranı yok.
  - Güven, yanlış güven, reddetme, hata sınırı ve neden ayrımı yok.
  - Afet yok. Uydu görüntüsü yerine vektör bina haritası kullanılmış.
  - **Harita güncelleme yapılmamış, gelecek iş olarak yazılmış.**
- **Gizli kolaylık:** Kamera parametreleri ve ölçek, COLMAP ile yapılan 3B yeniden kurulumdan alınıyor. Uçuş sırasında tek kareden değil.
- **Bize etkisi:** **Boşluğu kapatmıyor ama belirgin biçimde daraltıyor.** "Konumlama ile değişim tespitini ilk kez birleştiriyoruz"
  diyemeyiz. OpenAlex'te yalnız bir atıf görünüyor; aynı ekipten devam makalesi bulamadık.

### 5. Real-time Geo-localization

Kaynak: [arXiv 2108.03344](https://ar5iv.labs.arxiv.org/html/2108.03344) (tam metin)

- **Ne yaptı:** Google Earth 3B modelinden üretilen görüntü veritabanına karşı konumlama. İki gerçek uçuş (360 m ve 220 m).
  Haritalar 2018 ve 2020, uçuşlar 2021.
- **Sayılar:** 3B RMSE 2,816 m ve 2,418 m. Birinci yerde karelerin yalnız %42,79-64,42'si konumlanmış.
- **Eski harita iddiası:** Eksik binalara rağmen çalıştığını söylüyor. **Kanıt yalnız örnek görüntüler;** harita yaşı ya da değişim
  oranına göre ölçüm yok.
- **Bize etkisi:** Zayıf ama dürüstçe anılması gereken karşı kanıt: az sayıda bina değişince sistem çalışmaya devam edebilir.
  Bu yüzden değişim oranını bir eksen olarak ölçmeliyiz.

### 6. SASGeo

Kaynak: [arXiv 2607.07737](https://arxiv.org/html/2607.07737) (tam metin)

- **Ne yaptı:** Yol, bina, nehir gibi kalıcı ögelerle eşleme; harita yaşını ağırlığa katma; yanlış konum olasılığı düşükse kabul etme.
- **Kanıt:** Tamamen sentetik. 30 üretilmiş bölge, 220 deneme. Recall@1 genel tanımlayıcıda 0,586, tam modelde 0,955.
  Modüllerin güven aralıkları örtüştüğü için hangi parçanın yaradığı ayırt edilemiyor.
- **Kendi sınırları:** Yanlış konum olasılığı kalibre değil, kararlılık değerleri elle seçilmiş, gerçek görüntü yok.
- **Bize etkisi:** Tasarım fikri olarak yakın, kanıt olarak uzak. Kalıcı ögelere ağırlık verme fikrini onlara atfetmeliyiz.

### 7. koksalan/gnss-denied-nav

Kaynak: [depo](https://github.com/koksalan/gnss-denied-nav) (depo), [LICENSE: MIT](https://raw.githubusercontent.com/koksalan/gnss-denied-nav/main/LICENSE)

- **Ne yaptı:** UAV-VisLoc gerçek görüntülerinde medyan 24 m hata; Gazebo/ArduPlane ile kapalı döngü.
- **Olumsuz sonuç (981 konum, %89,5 kabul oranında, 30 m üstü kötü konum sayısı):** elle yazılmış kural 10, öğrenilmiş model 12,
  yalnız eşleşme sayısı 11. Yazar, kalan hataların mozaiğin yerel hizalama hatasından geldiğini ve hiçbir eşleşme özelliğinin
  bunu gösteremeyeceğini söylüyor.
- **Bize etkisi:** Çok değerli uyarı. Öğrenilmiş güven modeli kuracaksak basit kuralı ve eşleşme sayısını temel almalıyız.
  Mozaik hatası bizim verimizde de olacak.

### 8. UASTHN ve RotSTHN

Kaynak: [UASTHN 2502.01035](https://arxiv.org/html/2502.01035) (tam metin), [RotSTHN 2612.23820](https://arxiv.org/html/2612.23820)
(tam metin, son dörtte biri araçla okunmadı; ham metinde yalnız kelime araması yapıldı)

- **UASTHN:** Gece termal görüntü ile uydu eşleme. 512 m aramada CropTTA ile 7,25 m merkez hatası, örneklerin %97,5'i kabul.
  **Altı başarısızlık türü sayıyor ve biri "eski haritalar".** 2020 haritası ile 2021 termal görüntüsünden tek bir örnek var; bu türün
  ne sıklıkla yakalandığı ya da kaçırıldığı verilmemiş.
- **RotSTHN:** 9 gerçek uçuş, yaklaşık iki yıla kadar eski haritalar, kabul edilen eşleşmelerde ortalama 5,7-27,4 m hata.
  Belirsizliğin ayırt ediciliği tek koşulda AUC 0,97 (UASTHN 0,66), ama bu **sisli ve açık kare ayrımı**, harita değişimi değil.
  Harita yaşının etkisi ayrı ölçülmemiş.
- **Bize etkisi:** "Belirsizlik eski haritayı yakalar" iddiası ortada ama ölçülmemiş. Bunu ölçmek açık bir katkı.

### 9. Visual Measurement Integrity Monitoring

Kaynak: [arXiv 1909.08537](https://arxiv.org/html/1909.08537) (tam metin)

- **Ne yaptı:** GNSS'teki RAIM fikrini stereo görsel konumlamaya uyarlıyor; fark edilemeyecek en büyük hata için koruma düzeyi hesaplıyor.
- **Sayılar:** EuRoC'ta (kapalı alan) MH_01 dikey yönde 3σ kareleri yaklaşık %54, koruma düzeyi %95'ten fazla kapsıyor.
- **Sınır:** Testten sonra en fazla **bir** hatalı özellik varsayıyor. Harita doğru kabul ediliyor; harita belirsizliği gelecek iş.
- **Bize etkisi:** Yıkımda çok sayıda özellik birlikte ve tutarlı biçimde yanlış olur. Bu varsayım tam bizim durumda bozulur.
  Hazır çözüm değil, "neden yetmez" örneği.

## Taramada bulunan yeni rakipler

### Bizi en çok etkileyenler

**OrthoSLAM**, [arXiv 2612.04261](https://arxiv.org/html/2612.04261) (tam metin). Gerçek banliyö uçuşlarını (MultiFly, 30/50 m) farklı yılların
ortofotolarıyla deniyor:

| Ortofoto yılı | Başarı | Yatay hata (başarılı uçuşlarda) | 5 m ve 5 derece içindeki kareler |
|---|---|---|---|
| 2026 | %100 | 1,03 m | %97,3 |
| 2022 | %87,5 | 1,12 m | %82,5 |
| 2016 | %50 | 9,50 m | %32,8 |

Ekinde, 2016 haritasında binaların eksik olduğu ve iç nokta sayısının sıfıra yaklaştığı yazıyor. Tabloda 8 uçuş var gibi görünüyor;
yıl başına uçuş sayısı açıkça verilmemiş. **Gerçek drone ile harita yaşı etkisini ilk ölçen biz olmayız.** Yapmadıkları: afet, yanlış
güven, neden ayrımı, onarım.

**OrthoTrack**, [arXiv 2606.25245](https://arxiv.org/html/2606.25245) (tam metin). Berlin'in 2011-2025 ortofotolarıyla deneme. Konum
hatası (TE), düzeltilmiş ortofotolarda 0,33 m'den (2025) 2,28 m'ye (2013) çıkıyor. Düzeltilmemiş 2016 ve 2011 ortofotolarında 26,28 m ve
102,9 m. İki ders: (1) sorgu videosu gerçek uçuş değil, render; (2) **ortofoto türü, harita yaşından daha büyük hata
yaratabiliyor.** Biz de bu karışmayı denetlemeliyiz.

**LT-1652**, [arXiv 2612.07281](https://arxiv.org/html/2612.07281) (tam metin). University-1652'yi 1995-2025 uydu görüntüleriyle genişletiyor: 1.649 yer,
53.637 görüntü. En eski haritada Recall@1 %34,56, ortadakinde %82,57, en yenisinde %77,81. Görüntü tarihleri bilinmiyor, yalnız sıra var.
Drone görüntüleri Google Earth modelinden üretilmiş ([ikincil kaynak](https://www.mdpi.com/1424-8220/26/4/1322)). Güven ve onarım yok.

**Wing patenti US10685229B2**, [Google Patents](https://patents.google.com/patent/US10685229B2/en) (üretici iddiası). Drone görüntüsü haritadan farklıysa harita
parçasının yeni görüntüyle güncellenmesi **istemlerde** yer alıyor (istem 16 ve 18). Açıklamada, farklı düzeni birden çok görüntü tekrar
tekrar gösterirse güncelleme yapılabileceği yazıyor. Eşik, doğrulama deneyi ya da zehirlenme testi yok. **"Drone haritayı günceller" ve
"tekrar görünce güncelle" fikirleri yeni değil.**

**Low-Rate Cross-View Map Updates**, [Engineering Proceedings 2026](https://www.mdpi.com/2673-4591/163/1/28) (tam metin). Adındaki "map update" haritayı değil **konumu**
düzeltiyor. Dört eşikli kabul kapısı var; gerçek 8,6 km uçuşta sapma %1,34'ten %0,41'e iniyor. Harita afetle eskirse kapıların
güncellemeyi reddedeceğini ve bunun "güvenli" başarısızlık olduğunu yazıyor, **ama bunu denemiyor.** Bizim sınayabileceğimiz hazır hipotez.

### Kısmen ilgili

| Çalışma | Neden önemli | Eksik kalan | Kanıt |
|---|---|---|---|
| [OrthoLoC](https://arxiv.org/html/2509.18350v1) | 16,4 bin gerçek drone görüntüsü, haritayla 2-8 yıl fark | Hata, yıl farkına göre ayrılmamış | tam metin |
| [SatLoc](https://www.mdpi.com/2072-4292/17/17/3048) | Güvene dayalı füzyon, 14,05 m ortalama hata | Haritayı uçarken güncelleme yalnız gelecek iş | tam metin |
| [Jurevicius ve ark. 2019](https://arxiv.org/pdf/1910.12121) | 6 yıla kadar farklı haritalarla parçacık filtresi; bazı ayarlarda doğruluk benzer | Uçuşlar benzetim | tam metin* (ilgili bölümler) |
| [AeroMap3D](https://arxiv.org/pdf/2607.14009) | Zamansal harita değişimini başarısızlık türü sayıyor | Harita geçerliliği modeli gelecek iş | tam metin* (ilgili bölümler) |
| [SatFix](https://arxiv.org/html/2610.11049) | Harita eskimesinin denenmediğini, modelin hatasını haber vermediğini kabul ediyor | Drone görüntüleri render | tam metin |
| [Terlizzi ve Fathian 2026](https://arxiv.org/html/2609.28225v1) | Bina izleriyle 7 gerçek uçuş; eksik bina izinde güvenilirlik düşer diyor | Bu düşüş ölçülmemiş | tam metin |
| [Honeywell US12345795B2](https://patents.google.com/patent/US12345795B2/en) | Harita bölgesini "kullanılamaz" ilan eden izleyici; örneği yıkılan bina | Kamera değil haberleşme ağı sinyali; deney yok | üretici iddiası |
| [SafeVPR](https://arxiv.org/html/2605.28048) | Yanlış eşleşme oranını istatistikle denetliyor | Kara aracı; keyfi kayma altında resmi garanti olamayacağını yazıyor | tam metin |
| [Berrio ve ark. 2020](https://arxiv.org/abs/2008.12449) | Kara aracında uzun süreli harita bakımı, 18 aydan uzun veri | Hava ve afet yok | özet |
| [Fault-Diagnosing SLAM 2019](https://arxiv.org/pdf/1909.09592) | Güçlü ve zayıf konumlayıcı çelişkisini değişim işareti sayıyor | Kara robotu | özet ve giriş |
| [CVDisaster](https://arxiv.org/abs/2408.06761) | Kasırga sonrası konumlama ve hasar birlikte | Sokak görüntüsü, drone değil | özet |
| [Arakawa ve ark. 2026](https://www.mdpi.com/1424-8220/26/4/1322) | Afet için önerilen drone-uydu eşleme | Arama özeti "afet verisi" diyordu; **tam metinde afet verisi yok**, hasar bulanıklıkla taklit edilmiş | tam metin |
| [AliKarali öğrenci projesi](https://github.com/AliKarali/ceng-407-408-2026-2027-GPS-Denied-UAV-Visual-Geo-Localization-and-Autonomous-Map-Matching-System) | %90 kapsama hedefli hata yarıçapı | Sonuç yayımlanmamış; harita değişimi yok | depo |

## Boşluk tablosu

E = evet, K = kısmen, H = hayır ya da metinde bulunamadı.

| Çalışma | Gerçek drone görüntüsü | Gerçek afet/değişim | Yanlış güven ölçümü | Hata sınırı/garanti | Neden ayrımı | Harita onarımı | Zehirlenme testi |
|---|---|---|---|---|---|---|---|
| GeoAnchor | E | K (yıl farkı var, ölçülmemiş) | K (ilgisiz karoda eşleştirici testi) | H | K (eşleşme oranı) | H | H |
| 2611.37888 | H | E (xBD) | H (yalnız sözle) | K (hipotez eleme sınırı) | H | H | H |
| NGPS | E | H | H | H | H | H | H |
| ICCP 2024 | E | K (gerçek değişim, afet değil) | H | H | H | H (gelecek iş) | H |
| 2108.03344 | E | K (yalnız örnek) | H | H | H | H | H |
| SASGeo | H | H (sentetik) | K (sentetik, kalibre değil) | H | H | H | H |
| koksalan | E | H | K (kötü konum sayısı) | H | H | H | H |
| UASTHN | E (termal) | K (tek örnek) | K (genel, harita yaşına özel değil) | H | K (altı tür, sayısız) | H | H |
| RotSTHN | E (termal) | K (iki yıla kadar) | K (sis için) | H | H | H | H |
| 1909.08537 | E (kapalı alan, stereo) | H | E (sınırın kapsaması) | K (tek hata varsayımı) | H | H | H |
| OrthoSLAM | E | E (2016-2026, afet değil) | H | H | H | H | H |
| OrthoTrack | K (harita yaşı deneyi render video) | E (2011-2025, afet değil) | H | H | H | H | H |
| LT-1652 | H | E (1995-2025, afet değil) | H | H | H | H | H |
| Low-Rate Map Updates | E | H | H | H | H | H (konumu düzeltir) | H |
| Wing patenti | iddia | iddia | H | H | H | iddia | H |
| **Hedefimiz** | **K (mozaik, aşağıya bak)** | **E** | **E** | **K (deneysel kapsama)** | **E** | **E** | **E** |

## Açık sözlü değerlendirme

### Artık bizim olmayan iddialar

1. "Eski harita konumlamayı bozuyor." Ölçülmüş.
2. "Yıkımda sistem emin biçimde yanılır." 2611.37888 bunu sözle söylemiş.
3. "Sistem bilmiyorum diyebilmeli." GeoAnchor, UASTHN, RotSTHN ve SASGeo bunu işliyor.
4. "Konumlama ile değişim tespitini birleştirmek." ICCP 2024.
5. "Drone görüntüsüyle haritayı güncellemek." Wing patenti; ICCP ve SatLoc'ta gelecek iş.

### Hâlâ açık görünenler, güçlüden zayıfa

1. **Onarım, zehirlenme ve ikinci uçuş.** GNSS'siz drone için, birinci uçuşun yanlış konumla haritayı ne kadar bozduğunu ve ikinci
   uçuşa net yararını ölçen çalışma bulamadık. En özgün parça bu. Kara araçlarında harita bakımı yazını var; ona atıf şart.
2. **Gerçek afet değişiminde yanlış güvenin ölçülmesi.** Yıkım oranı arttıkça "emin ve yanlış" cevap oranı nasıl değişiyor? Birkaç
   makale bunu varsayıyor ya da gelecek iş diyor, ölçen bulamadık.
3. **Neden ayrımı.** "Harita eski" ile "görüntü bulanık", "zemin dokusuz", "yanlış yer" durumlarını ölçerek ayıran bulamadık.
   UASTHN türleri yalnız örnekle gösteriyor. Tek kareden ayırmak zor olabilir; olumsuz sonuç da olasıdır.
4. **Garanti.** En zayıf parça. Harita değişimi, kalibrasyondaki koşulu bozar; SafeVPR keyfi kayma altında resmi garanti olamayacağını
   açıkça yazıyor. "Garanti" yerine **"ölçülmüş kapsama ve ne zaman bozulduğu"** demeliyiz.

Tek tek parçaların çoğunun öncülü var. Savunulabilir yenilik **bu zincirin gerçek afet verisiyle uçtan uca ölçülmesi**, yeni bir
konumlama yöntemi değil. Bulamamak, yapılmadığını kanıtlamaz; arama İngilizce ağırlıklıydı ve ücretli dergiler taranmadı.

### Kendi planımızın zayıf yerleri

- **Ham kare yok.** 00 numaralı taramadaki OpenAerialMap verileri mozaik. Mozaikten kırpılan görüntüde eğim, hareket bulanıklığı ve
  yükseklik değişimi eksik kalır. 2611.37888'in kabul ettiği sınırın benzeri bize de uygulanır. "Gerçek drone görüntüsü" yerine **"gerçek
  afet alanından drone mozaiği"** demeliyiz. En az bir ham kareli uçuş bulmak iddiayı çok güçlendirir.
- **Doğru konum bilgisi kirli olabilir.** 9 afetten 51 drone mozaiğinde bina çokgenleri için ortalama 75,36 piksel düzeltme gerekmiş ve
  hatalar mozaik içinde düzgün dağılmamış ([2405.06593](https://arxiv.org/abs/2405.06593), özet). Mozaik kayması "harita eskimesi" sanılabilir.
- **Deprem zemini de kaydırmış olabilir.** Hatay ve Elbistan için bunu ölçen [bir çalışma](https://pmc.ncbi.nlm.nih.gov/articles/PMC13319243/) bulundu ama **sayfası
  açılamadı**; sayı veremiyoruz. Hizalamadan önce kontrol edilmeli.
- **Karışan etkenler.** Yıkım; mevsim, ışık, sensör ve çözünürlük farkıyla birlikte geliyor. Aynı mozaikteki hasarsız alanlar kontrol
  grubu olmalı. OrthoTrack'teki ortofoto türü etkisi bunun neden gerekli olduğunu gösteriyor.

### Öneri

Ana soruyu şöyle daraltın: **"Gerçek deprem yıkımında, drone-uydu eşlemesinin emin ama yanlış cevap oranı ne; bu cevaplarla onarılan harita
ikinci uçuşa yarar mı, zarar mı verir?"** Neden ayrımını ikinci hedef yapın, hata garantisini vaat etmeyin.
Temel karşılaştırmalar: LoFTR ve RoMa, NGPS tarzı güven puanı, yalnız eşleşme sayısı, dört eşikli kapı.

## Açılamayan ya da eksik okunanlar

- KOMPSAT ile Kahramanmaraş yer değiştirmesi (PMC13319243): tarayıcı doğrulama ekranı çıktı, okunamadı.
- 2108.03344 ve 2612.04261 PDF'leri boyut sınırına takıldı; HTML sürümleri okundu.
- SatLoc ve OrthoTrack ile UASTHN ailesinde ek ve şekillerdeki bazı değerler okunmadı.
- [ISPRS 2026, UAV Visual Localization in GNSS-Denied Environments](https://isprs-archives.copernicus.org/articles/XLIX-B1-2026/55/2026/): yalnız özet okundu. Arama sonucuna göre
  güvenilirlik ölçütü öneriyor (ikincil kaynak); tam okunmalı.
- [Dam ve ark. 2026](https://doi.org/10.1109/case69030.2026.11704133), harita-ortam benzerliğini çevrim içi ölçme (mobil robot): yalnız başlığı görüldü. ICCP 2024'e atıf yapan tek
  çalışma ve konusu bize yakın; tam metni bulunmalı.
