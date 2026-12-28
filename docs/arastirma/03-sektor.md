# Sektör taraması: görsel seyrüsefer ürünleri ve aranan beceriler

Tarama tarihi: 28 Aralık 2026. Yalnız herkese açık sayfalar kullanıldı; giriş yapılmadı, form doldurulmadı.

## Kısa sonuç

- Bazı üreticiler harita güncelliğinden veya arazi değişiminden söz ediyor: STM, Vantor, Daedalean, Theseus, UAVOS. Bavovna ise haritaya hiç dayanmadığını söylüyor.
- İncelenen sayfaların hiçbirinde **harita yaşına veya yıkıma göre ölçülmüş hata** bulunamadı. "Harita artık uymuyor" uyarısı veren bir özellik anlatımına da rastlanmadı.
- Doğruluk rakamlarının hemen hepsi üretici iddiası. Bağımsız test verisi bulunamadı. Rakamlar farklı koşullardan geldiği için birbiriyle karşılaştırılamaz.
- [İlk taramadaki](00-ilk-tarama.md) "harita eskimesinden söz eden ürün bilgisine rastlanmadı" notu artık geçerli değil: söz eden var, ama ölçen görülmedi.

## Nasıl okunmalı

- **Kanıt:** "üretici iddiası" (firmanın kendi sayfası veya açıklaması), "basın" (haber, ansiklopedi), "bağımsız" (firmadan ayrı test). Bu taramada "bağımsız" alan satır yok.
- **†** = sayfa açılmadı veya tamamı okunmadı; bilgi arama motoru özetinden. Kullanmadan önce doğrulanmalı.
- **bilgi bulunamadı** = bakılan sayfalarda yok demek. Ürünün böyle bir özelliği olmadığını kanıtlamaz.
- Alıntılar sayfadan otomatik okuma aracıyla alındı. Yayımlamadan önce kaynakta gözle kontrol edilmeli.

## 1. Ürünler

| Ürün (ülke) | Ne yapıyor | Belirtilen doğruluk | Harita güncelliği / değişen arazi | Kaynak, tarih | Kanıt |
|---|---|---|---|---|---|
| STM KERKES (TR) | Yüklü ortofotoyla karşılaştırıp konum bulur; harita yoksa kalkışa göre konum verir | Sayı yok ("yüksek hassasiyet") | "up-to-date orthophoto maps of the operational area" yüklenmeli. Blog: "Harita verisinin bulunmadığı veya güncel olmadığı sahalarda" görüntü akışı takibiyle devam | [ürün](https://www.stm.com.tr/en/gnss-independent-navigation) (tarihsiz); [blog](https://www.stm.com.tr/tr/blog/gnssten-bagimsiz-navigasyon-sistemleri-nasil-calisir), 31.07.2026 | üretici iddiası |
| Titra SEYYAH (TR) | Kamera görüntüsünü uydu veya başka İHA görüntüsüyle eşler | Sayı yok ("yüksek doğruluk") | bilgi bulunamadı. Referans için: "başka bir İHA'dan alınan görüntülerin olması yeterli" | [Akşam](https://www.aksam.com.tr/teknoloji/ihalar-kuslar-gibi-gorerek-ucacak/haber-1586938), 22.07.2025 | basın |
| Baykar K2 / Sivrisinek (TR) | Uydu sinyali olmadan yapay zekâlı görsel seyrüsefer gösterimi | bilgi bulunamadı | bilgi bulunamadı | [AA](https://www.aa.com.tr/tr/bilim-teknoloji/baykarin-yeni-platformlari-k2-kamikaze-iha-ve-dolanan-muhimmat-sivrisinek-sahaya-cikti/3916493)†, 2026 | basın |
| ESEN GöRDES (TR) | Görüntüden konum, hız, yönelim (1-10 Hz) | bilgi bulunamadı | bilgi bulunamadı | [ürün](http://www.esensi.com.tr/tr/urun/gordes-goruntu-destekli-seyrusefer-sistemi), tarihsiz | üretici iddiası |
| Vantor (Maxar) Raptor (ABD) | Drone kamerasını 3B arazi verisiyle eşler | Konum <10 m RMSE; yer koordinatı <3 m. Blogda "1 m" (tutarsız) | "regularly updated to provide a reliable view of the physical terrain". Blog: 3B veri istek üzerine yenilenebiliyor | [ürün](https://vantor.com/product/mission-solutions/raptor/) (tarihsiz); [blog](https://vantor.com/blog/five-facts-about-vantors-raptor-software-suite/), 04.06.2025 | üretici iddiası |
| Palantir VNav + Red Cat (ABD) | Görsel ve ataletsel veriyle drone üstünde konum | 2,7 km rotada ortalama yaklaşık 7 m (GPS kesintisi benzetimli†) | Ortak dosyalarında "up-to-date satellite imagery" ifadesi geçtiği bildiriliyor†; doğrulanmadı | [Defence Industry EU](https://defence-industry.eu/red-cat-tests-palantirs-visual-navigation-software-on-black-widow-drone-in-gps-denied-environments/), 28.10.2025; [SEC dosyası](https://www.sec.gov/Archives/edgar/data/748268/000155479525000119/rcat0418forms3a2.htm)†, 2025 | üretici iddiası |
| UAV Navigation VNS01 (İspanya) | Görsel odometri, uydu haritası eşleme, arazi yüksekliği eşleme | Elverişli koşulda yaklaşık 30 m'ye kadar | bilgi bulunamadı | [ürün](https://www.uavnavigation.com/products/navigation-systems/vns01-visual-navigation-system) (tarihsiz); [haber](https://www.militaryaerospace.com/uncrewed/product/55411740/uav-navigation-enhances-visual-navigation-system-for-gnss-denied-flight), 15.10.2026 | üretici iddiası |
| Theseus Micro VPS (ABD) | Kamera görüntüsünü yüklü uydu haritalarıyla eşler | <50 m† (teknoloji sayfasında sayı görülmedi) | "resilient to variations in the terrain and seasonal changes" | [teknoloji](https://www.theseus.us/technology), tarihsiz | üretici iddiası |
| Daedalean VPS (İsviçre) | Uçaklar için kameradan konum | Yatayda yerden yüksekliğin %4'ü (500 m'de yaklaşık 20 m) | "can tolerate most changes, even with significant differences". Haritalar rutin uçuş verisiyle güncelleniyor; işaretlerin yaklaşık %10'unun uyması yetiyor deniyor | [firma yazısı](https://futuretransport-news.com/how-visual-positioning-fills-in-when-gps-goes-down/), 21.07.2023 | üretici iddiası |
| Asio NavGuard (İsrail) | Alt kamerayı coğrafi referanslı ortofotoyla eşler | Metre cinsinden rakam bulunamadı† | bilgi bulunamadı† | [EDR Magazine](https://www.edrmagazine.eu/navguard-overcoming-navigation-issues-in-gnss-denied-conditions)†, tarih doğrulanamadı | basın |
| Spleenlab VISIONAIRY (Almanya) | Görsel-ataletsel odometri ve harita tabanlı yeniden konumlama | "santimetre hassasiyet" (test koşulu yok) | bilgi bulunamadı | [ürün](https://www.spleenlab.ai/solutions-for-gps-denied-navigation), tarihsiz | üretici iddiası |
| Inertial Labs VINS (ABD) | Kamera görüntüsünü 3B uydu haritasıyla eşler | Ortalama 16,55 m konum hatası (firma uçuş testleri) | bilgi bulunamadı | [test yazısı](https://inertiallabs.com/vins-gnss-denied-navigation-flight-test-performance/), 14.07.2026 | üretici iddiası |
| UAVOS NAVAI | Görüntüyü yüklü arazi haritalarıyla eşler | bilgi bulunamadı | "seasonal changes in the landscape" altında yer işaretlerini tanıdığı söyleniyor | [haber](https://www.unmannedairspace.info/uncategorized/uavos-develops-vision-based-navigation-module-for-gnss-degraded-uas-operations/), 13.07.2026 | basın |
| Honeywell VAN (ABD) | Canlı görüntüyü saklı haritalarla karşılaştırır | Sayı bulunamadı | bilgi bulunamadı | [blog](https://www.honeywellaerospace.com/us/en/about-us/blogs/how-vision-aided-navigation-is-defining-the-future), 18.03.2026 | üretici iddiası |
| Auterion VisNav (ABD/İsviçre) | Kamera görüntüsünü yerle eşleyen seyrüsefer kaynağı | bilgi bulunamadı | bilgi bulunamadı | [belge](https://docs.auterion.com/vehicle-operation/auterion-mission-control/fly/gps-denied-workflow), tarihsiz | üretici iddiası |
| Shield AI Hivemind / V-BAT (ABD) | Görsel odometri | bilgi bulunamadı | bilgi bulunamadı | [Wikipedia](https://en.wikipedia.org/wiki/Shield_AI_MQ-35_V-BAT), tarihsiz | basın |
| Bavovna AI Navigation Kit | Haritasız, yapay zekâlı ataletsel seyrüsefer | Uç nokta hatası <%0,5 (30 km) | Haritadan kaçınıyor: "unreliable maps of the flight environment". Basın: araziler hızlı değiştiği için | [ürün](https://bavovna.ai/ai-navigation-kit/) (© 2026); [Balkan Insight](https://balkaninsight.com/2024/07/31/poland-joins-global-race-for-ai-driven-autonomous-drones/), 31.07.2024 | üretici iddiası + basın |

### Aranıp ürün bilgisi bulunamayanlar

| Ad | Durum |
|---|---|
| ASELSAN | İHA için kamera-harita eşleme ürünü bulunamadı |
| HAVELSAN | Görsel seyrüsefer ürünü bulunamadı |
| Skytech | Bu adla ilgili kayıt bulunamadı |
| TensorNAV | Bu adla ürün bulunamadı |
| SBG Systems | [Sitesinde](https://www.sbg-systems.com/) ataletsel ürünler var; kamera-harita eşleme ürünü görülmedi (üretici iddiası, tarihsiz) |

## 2. İş ilanları

"Açık mı" sütunu sayfada yazana göredir. Kapalı ilanlar da beceri sayımı için tutuldu.

### Tam metni okunan ilanlar (sayıma giren 9 ilan)

| # | Firma, pozisyon | Yer | Tarih / durum | Başlıca istenenler |
|---|---|---|---|---|
| 1 | [Ender Ar-Ge, Görüntü İşleme (hedef tespit ve takip)](https://www.techcareer.net/jobs/detail/goruntu-isleme-muhendisi-hedef-tespit-ve-takip-4576183) | Ankara | 09.10.2026, kapalı | C++, Python, OpenCV, PyTorch/TensorFlow, YOLO, Kalman/takip, Linux, kamera geometrisi, Git. Tercih: Jetson, TensorRT, ONNX, CUDA, GStreamer |
| 2 | [STG Mühendislik, Uzman Bilgisayarlı Görü](https://freehire.me/jobs/uzman-bilgisayarli-goru-computer-vision-muhendisi-stg-muhendislik-stratejik-teknolojiler-gelistirme-ve-uretim-a-s-72dqf4ju) | Ankara | 30.11.2026, son başvuru 29.12.2026 | C/C++, Python, gömülü yazılım, OpenCV, CUDA, PyTorch/TensorFlow, gömülü Linux/RTOS (Jetson), haberleşme protokolleri, Git |
| 3 | [STM, Bilgisayarlı Görü](https://toptalent.co/stm-bilgisayarli-goru-muhendisi-114980) | Ankara | tarihsiz, kapalı | C/C++, Linux, gömülü görüntü işleme (Jetson, FPGA), OpenCV, video kodek, CUDA, tespit/takip/SLAM/görsel odometri |
| 4 | [ASİSGUARD, Kıdemli Yazılım Tasarım](https://www.techcareer.net/jobs/detail/kdemli-yazlm-tasarm-muhendisi-4364968) | Ankara | 26.01.2026, kapalı | C/C++, gömülü Linux, Jetson, GStreamer, TensorRT/CUDA, Docker, CI/CD, Qt, RTOS |
| 5 | [ICterra, Güdüm Kontrol ve Seyrüsefer](https://freehire.me/jobs/gudum-kontrol-ve-seyrusefer-muhendisi-icterra-information-and-communication-technologies-hbqkv6fs) | Ankara | 14.12.2026 | MATLAB, kestirim teorisi, kontrol teorisi, sinyal işleme |
| 6 | [Havelsan Teknoloji Radar, Algoritma ve Sinyal İşleme](https://envantermedya.com/ankara-savunma-sanayiinde-firsat-havelsan-teknoloji-radar-algoritma-ve-sinyal-isleme-muhendisi-ariyor/) (basından) | Ankara | 04.08.2026, son başvuru 23.08.2026 | Python/C++/MATLAB, filtreleme ve takip, OpenCV/SciPy, canlı veri, test analizi, Git. Tercih: PyTorch, gömülü/GPU |
| 7 | [Baykar, Kontrol, Güdüm ve Seyrüsefer](https://kariyer.baykartech.com/tr/acik-pozisyonlar/detay/kontrol-gudum-ve-seyrusefer-gelistirme-muhendisi) | belirtilmemiş | tarihsiz | Sensör füzyonu, ataletsel seyrüsefer, MATLAB/Simulink. Tercih: Kalman, GNSS/IMU, donanım döngülü benzetim, C, Git |
| 8 | [Baykar, Yazılım (Computer Vision / ML)](https://kariyer.baykartech.com/tr/acik-pozisyonlar/detay/yazilim-muhendisi-computer-vision-ml) | İstanbul | tarihsiz | Bilgisayarlı görü/ML. Tercih: TensorRT, C++, PyTorch, haritalama veya görüntü verisi |
| 9 | [Baykar, Yapay Zeka](https://kariyer.baykartech.com/tr/acik-pozisyonlar/detay/yapay-zeka-muhendisi) | belirtilmemiş | tarihsiz | C++, Python, algoritma, matematik/geometri. Tercih: PyTorch/TensorFlow, Linux, gerçek zamanlı sistemler, Git |

### Yalnız arama özetinden görülenler (sayıma girmedi)

| Firma, pozisyon | Tarih | Not |
|---|---|---|
| [SmartICT, Güdüm Kontrol ve Seyrüsefer](https://isradar.com.tr/ilan/9d1b411d-da40-4548-9de7-73b4cd19f629)† (Ankara) | 15.12.2026 | Kestirim ve kontrol teorisi, sinyal işleme, MATLAB. Sayfa artık yok (410) |
| [Lasersan, Kıdemli Yapay Zeka](https://www.kariyer.net/is-ilani/lasersan-advanced-technology-systems-a-s-senior-yapay-zeka-muhendisi-4502677)† (Ankara) | 13.07.2026, kapanış 11.08.2026 | Görüntü işleme, SLAM/görsel-ataletsel odometri, uç cihaz |

### Beceri sıklığı (9 ilan; "zorunlu" veya "tercih")

"Bugün" sütunu depodaki duruma göredir: depoda henüz kod yok, yalnız araştırma notları var. Bu yüzden **hiçbir beceri şu an kanıtlanmış değil**. Son sütun bir öneridir, verilmiş bir karar değildir.

| Beceri | İlan sayısı | Bugün | Proje ilerlerse gösterebilir mi |
|---|---|---|---|
| C/C++ | 8 | Hayır | Ancak gerçek zamanlı kısım C++ ile yazılırsa |
| İngilizce teknik okuma/yazma | 8 | Hayır | İngilizce README ve rapor yazılırsa |
| Linux | 5 | Hayır | Evet, Linux üzerinde çalıştırılıp belgelenirse |
| PyTorch / TensorFlow | 5 | Hayır | Evet (eşleme modelleri) |
| Görüntü işleme / bilgisayarlı görü | 5 | Hayır | Evet (projenin ana konusu) |
| Jetson / gömülü uç cihaz | 5 | Hayır | Ancak cihazda ölçüm yapılırsa |
| Git / SVN | 5 | Kısmen (depo ve ilk commit'ler) | Evet |
| Python | 4 | Hayır | Evet |
| OpenCV | 4 | Hayır | Evet |
| CUDA / GPU programlama | 4 | Hayır | Hayır, özel CUDA kodu planda görünmüyor |
| Kalman / filtreleme / kestirim / sensör füzyonu | 4 | Hayır | Kısmen: ilk taramada parçacık filtresi var; Kalman ayrıca eklenmeli |
| TensorRT / ONNX | 3 (ONNX yalnız 1) | Hayır | Ancak model dışa aktarılıp hızlandırılırsa |
| Nesne tespiti / takibi | 3 | Hayır | Hayır, kapsam dışı |
| Gömülü yazılım / RTOS / mikrodenetleyici | 3 | Hayır | Hayır |
| MATLAB / Simulink | 3 (biri Simulink hariç) | Hayır | Hayır |
| GStreamer / video akışı | 2 | Hayır | Büyük olasılıkla hayır |
| Saha testi / test verisi analizi | 2 | Hayır | Kısmen: veri analizi evet, saha uçuşu yapılmadı |
| Qt | 2 | Hayır | Hayır |
| Kamera geometrisi / kalibrasyon | 1 (ayrıca 1 ilanda genel "geometri") | Hayır | Evet (homografi, poz hesabı) |
| SLAM / görsel odometri | 1 (özetten 1 ilan daha) | Hayır | Evet, görsel odometri kullanılırsa |
| Docker | 1 | Hayır | Evet, kolay eklenir |
| Benzetim (donanım döngülü) | 1 | Hayır | Ancak SITL/benzetim eklenirse |
| ROS | 0 | Hayır | Bu örneklemde istenmiyor |

### Bu sayımın sınırları

- 9 ilan küçük bir örneklem; arama motorunda çıkanlar seçildi, rastgele değil.
- İlanların bir kısmı kapalı veya tarihsiz. Üçü Baykar'ın; ikisinde yer yazmıyor, biri İstanbul.
- LinkedIn ve kariyer.net sayfalarının çoğu açılamadı. ASELSAN ilanı bu yüzden tam okunamadı ve sayılmadı.

## Proje için çıkarımlar

1. Fark yaratabilecek nokta: harita yaşı ve yıkım arttıkça hatanın nasıl büyüdüğünü **ölçmek** ve sistemin bunu fark edip etmediğini göstermek. Taranan ürün sayfalarında bu ölçüm yok.
2. "Haritaya dayanıklıyız" iddiaları (Theseus, Daedalean) sınanabilir iddialar. Ürünlerin kendisi denenemez, ama benzer yöntemler aynı veriyle denenebilir.
3. İlanlarda en sık geçen C++ ve gömülü cihaz becerileri, yalnız Python ile yapılan bir araştırma projesinde görünmez. İstenirse kapsama küçük bir C++/ONNX dışa aktarma adımı eklenebilir.
