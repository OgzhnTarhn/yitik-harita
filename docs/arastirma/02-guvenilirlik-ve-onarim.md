# Güvenilirlik ve onarım: kaynak taraması (28 Aralık 2026)

Sorular: Konum hatasına nasıl sınır konur? Az bölgeyle bu sınır ne kadar garanti verir? Yanlış güven nasıl ölçülür?
Harita, onu bozmadan nasıl onarılır? Referansın kendi kayması nasıl ölçülür?

**Kanıt etiketleri**

- **tam metin**: Belgenin tamamına erişildi ve ilgili bölümleri okundu. Baştan sona her satırı okunmuş demek değildir.
- **özet**: Yalnız özet, tanıtım sayfası ya da arama sonucundaki alıntı görüldü.
- **ikincil kaynak**: Bilgi, asıl çalışmayı anlatan başka bir kaynaktan geldi.
- **bizim çıkarımımız**: Kaynakta yazmıyor. Formülden türettik ya da mühendislik kararı olarak öneriyoruz.

## Kısa sonuç

1. Sınır için birim **kare değil, bölge** olmalı. Aynı bölgenin kareleri birbirine benzer, bağımsız sayılmaz.
2. Bölge sayısı az olduğunda garanti zayıftır. Kalibrasyonda **9'dan az** bağımsız bölge varsa %90'lık sınır sonsuz çıkar.
   Elimizdeki 8 Türkiye mozaiği yalnız dört şehirden geliyor. Bu veriyle %90 garanti **veremeyiz**.
3. "Bir bölgeyi dışarıda bırak" denemesinde kapsama hedefi kendiliğinden tutar. Bu yüzden tek başına kanıt değildir.
   Asıl sınama, başka türden bölgelere geçişte yapılmalı.
4. RoMa için doğru ile yanlış yeri hatasız ayıran bir eşik bulunamadığı bildirilmiş. Eşleşme sayısı tek başına güven ölçüsü olmamalı.
5. Referans kayması küçümsenecek boyutta değil: uydu, drone mozaiği ve depremin yer değiştirmesi metre düzeyinde
   katkı yapabilir. Bu kayma, konumlamada kullanılan eşleyicilerle ölçülmemeli.

## 1. Konum bütünlüğü

### Temel kavramlar

| Kavram | Basit anlamı |
|---|---|
| Koruma düzeyi (PL) | Sistemin o an hesapladığı hata sınırı: "Hatam bundan büyük değil" |
| Alarm sınırı (AL) | Görevin kaldırabileceği en büyük hata; önceden seçilir |
| Bütünlük riski | Hata sınırı aşılmışken sistemin uyarmama olasılığı |
| Kullanılamaz | PL > AL; sistem "bana güvenme" der |
| Yanıltıcı bilgi (MI) | Sistem kullanılabilir görünürken gerçek hata > PL |
| Tehlikeli yanıltıcı bilgi (HMI) | Yanıltıcı bilgi varken gerçek hata AL'yi de aşıyor |

Kaynaklar: [Zhu ve ark., görsel seyrüseferde bütünlük incelemesi](https://navi.ion.org/content/69/2/navi.518) (tam metin),
[Navipedia, Stanford-ESA diyagramı](https://gssc.esa.int/navipedia/index.php/The_Stanford_%E2%80%93_ESA_Integrity_Diagram:_Focusing_on_SBAS_Integrity) (tam metin).

**Stanford diyagramı:** Yatay eksende gerçek hata, dikey eksende PL bulunur. Köşegenin altında kalan noktalar (hata > PL)
yanıltıcı bilgidir. PL > AL bölgesi kullanılamaz alandır. Aynı
[Navipedia sayfası](https://gssc.esa.int/navipedia/index.php/The_Stanford_%E2%80%93_ESA_Integrity_Diagram:_Focusing_on_SBAS_Integrity),
Stanford-ESA türünün yalnız bütünlüğe baktığını ve her an için bütün uydu kombinasyonlarını çizdiğini anlatıyor (tam metin).
Bizde uydu kombinasyonu yok; bize uygun olan sade Stanford çizimi.

### Görsel konumlamaya uyarlamalar

| Çalışma | Yöntem | Bulgu ve sınır | Kanıt |
|---|---|---|---|
| [Li ve Waslander 2019](https://ar5iv.arxiv.org/html/1909.08537) | RAIM uyarlaması. Uyumsuz noktaları tek tek atar, kalan artığa ki-kare testi uygular, sonra eksen başına PL hesaplar | EuRoC'ta x ekseninde 1 piksel ayarında 3σ karelerin yaklaşık %22-54'ünü, PL çoğu dizide yaklaşık %95'ini sınırlıyor. Gauss gürültüsü ve testten sonra en çok bir hatalı nokta varsayıyor. **Haritayı doğru kabul ediyor** | tam metin |
| [Gupta ve Gao 2021](https://arxiv.org/pdf/2101.06379v3) | Kamera ile 3B harita arasındaki hatanın dağılımını sinir ağıyla tahmin edip PL çıkarıyor | KITTI'de hatayı örneklerin yaklaşık %99'unda sınırladığını bildiriyor. Sınır boşluğu, başarısızlık oranı ve yanlış alarm oranı tanımları bize uygun | tam metin |
| [Bruvik ve ark. 2026](https://arxiv.org/pdf/2608.10023) | Pist noktalarından 6 serbestlik dereceli PL; fark edilmemiş en kötü hatayı arıyor | Sinir ağı noktaları için kalibre edilmiş hata olasılığı bulunmadığını, bunu gelecek işe bıraktıklarını yazıyorlar | tam metin |
| [Zhu ve ark. 2022](https://navi.ion.org/content/69/2/navi.518) | İnceleme | Yanlış eşleşme, çoklu hata, uzun kuyruklu dağılım ve ışığa bağlılık temel engeller. RANSAC'ın bütünlük riski iyi incelenmemiş | tam metin |

**Bizim için anlamı (bizim çıkarımımız):** RAIM "az sayıda ölçüm bozuk, çoğu sağlam" fikrine dayanır. Eski haritada hatalar
ortak nedenlidir: aynı mahallenin bütün binaları değişmiş olabilir. Bu durumda yanlış noktalar kendi aralarında tutarlı
görünebilir. RAIM türü PL iyi bir **karşılaştırma yöntemidir**, ana garanti olmamalıdır.

Havacılık ölçüsünde risk çok küçüktür. [Stanford ARAIM bölümü](https://web.stanford.edu/group/scpnt/gpslab/pubs/books/Chapter12ARAIM.pdf)
LPV-200 örneğinde yaklaşma başına 2×10⁻⁷'nin altını veriyor (özet). Bizim ulaşabileceğimiz düzey %80-90'dır. Belgelerde
"havacılık düzeyinde güvenlik" gibi bir ifade kullanılmamalı.

## 2. Uyumlu tahmin (conformal prediction) ile hata sınırı

### Yöntemler ve varsayımlar

| Yöntem | Ne garanti ediyor | Varsayımı | Bizdeki yeri | Kanıt |
|---|---|---|---|---|
| Bölünmüş (split) | Yeni örnek için ortalama en az 1-α kapsama | Örnekler değiş tokuş edilebilir | Kare düzeyinde varsayım bozuk; yalnız "yanlış yapılmış" karşılaştırma | [Angelopoulos ve Bates](https://arxiv.org/pdf/2107.07511), tam metin |
| Mondrian / grup koşullu | Her grup içinde ayrı kapsama | Grup içinde değiş tokuş edilebilirlik ve her grupta yeterli veri | Hasar sınıfına göre ayırmak bölge sayısını daha da azaltır | [aynı kaynak](https://arxiv.org/pdf/2107.07511), tam metin |
| Ağırlıklı | Girdi dağılımı değiştiğinde 1-α | Olabilirlik oranı bilinmeli; hedefteki koşullar kalibrasyonda bulunmalı | Oranı az bölgeyle güvenilir tahmin edemeyiz. Ağırlık etkin örnek sayısını da düşürür | [Tibshirani ve ark.](https://arxiv.org/pdf/1904.06019), tam metin |
| Değiş tokuş dışı | Kapsama kaybı, dağılım farklarının ağırlıklı toplamıyla sınırlı | Ağırlıklar önceden seçilir | "Bölgeler farklıysa ne kaybederiz" sorusunun kuramsal yanıtı; fark ölçülemediği için sayı vermez | [Barber ve ark.](https://arxiv.org/pdf/2202.13415), tam metin |
| Risk denetimi (CRC) | Beklenen kayıp ≤ α | Kayıp sınırlı, eşikle artmıyor, birimler değiş tokuş edilebilir | **Ana yöntem**; birim bölge | [Angelopoulos ve ark.](https://arxiv.org/pdf/2208.02814), tam metin |
| Hiyerarşik (HCP) | Görülmemiş gruptan bir gözlem için ≥ 1-α | Gruplar ve grup içi gözlemler değiş tokuş edilebilir | CRC ile aynı eşiği verir | [Lee ve ark.](https://arxiv.org/html/2306.06342v4), tam metin |
| Çok ortamlı (α, δ) | Yeni ortamın örneklerinin en az 1-α'sı, en az 1-δ olasılıkla kapsanır | Ortamlar değiş tokuş edilebilir | **İkinci, daha güçlü sonuç** | [Duchi ve ark.](https://arxiv.org/html/2403.16336v2), tam metin |
| Çevrimiçi uyarlamalı (ACI) | Uzun dönem hata oranı α'ya yaklaşır; dağılım varsayımı yok | Her adımda gerçek yanıt sonradan öğrenilir | GNSS yokken gerçek hata bilinmez; uçuşta **kullanılamaz** | [Gibbs ve Candès](https://arxiv.org/pdf/2106.00170), tam metin |

Yakın örnek: [baş kamerasıyla poz tahmini çalışması](https://arxiv.org/html/2605.00233) %90 hedefini genelde tutturuyor, ama en zor
%25'lik karelerde kapsama belirgin biçimde düşüyor (tam metin). Aynı çalışma zor kareleri hatanın kendisine göre seçtiği
için bu düşüşün bir bölümü beklenen bir sonuç olabilir (bizim çıkarımımız). Genel ortalama yine de tek başına yetmez.

Drone-uydu konumlamasında uyumlu tahminle hata sınırı veren bir çalışmaya bu taramada rastlamadık. Üç sorgu yapıldı; bu,
çalışma olmadığını kanıtlamaz.

### Değiş tokuş edilebilirlik bölgeler üzerindeyse garanti neye benzer?

K kalibrasyon bölgesi olsun. HCP her bölgeye toplam 1/(K+1) ağırlık verir, kalan 1/(K+1) ağırlığı sonsuza koyar. Sınır bu
ağırlıklı dağılımın 1-α noktasıdır. Kapsama en az 1-α, puanlar eşit değilse en çok 1-α + 2/(K+1) olur
([Lee ve ark.](https://arxiv.org/html/2306.06342v4), tam metin).

Garantinin **söylediği**: "Aynı türden rastgele yeni bir bölge ve o bölgeden rastgele bir kare seçilirse, hata olasılığı en
çok α." Olasılık, kalibrasyon bölgelerinin seçimi üzerinden de alınır.

Garantinin **söylemediği** (bizim çıkarımımız):

- "Bu bölgede karelerin %90'ı sınır içinde." Bir bölge çok iyi, diğeri çok kötü olabilir.
- "Ağır hasarlı bölgelerde de %90."
- "Bir uçuş boyunca sınır hiç aşılmaz."
- "Kalibrasyondakilere benzemeyen bir şehirde de geçerli."

### Az bölgeyle ne olur?

- [Mallick ve ark. 2026](https://arxiv.org/pdf/2608.15500) HCP'nin az grupta aşırı temkinli olduğunu yazıyor. K = 10 kalibrasyon grubu ve
  α = 0,05 ile HCP sonsuz genişlikte aralık veriyor (tam metin).
- [Dunn ve ark.](https://arxiv.org/pdf/1809.07441) grup dağılımlarını doğrudan havuzlamanın az grupta eksik kapsadığını gösteriyor. Dengesiz
  deneylerinde 20 ve üzeri grupta eksik yaklaşık 0,05 (tam metin).
- Sonlu sınır için gereken koşul 1/(K+1) ≤ α (HCP formülünden bizim çıkarımımız).

| Kalibrasyon bölgesi (K) | Mümkün en küçük α | K bölgenin hiçbirinde ihlal yoksa gerçek ihlal oranı için %95 üst sınır |
|---:|---:|---:|
| 4 | 0,200 | 0,527 |
| 7 | 0,125 | 0,348 |
| 9 | 0,100 | 0,283 |
| 10 | 0,091 | 0,259 |
| 19 | 0,050 | 0,146 |
| 20 | 0,048 | 0,139 |

Son sütun binom hesabıdır: 1 - 0,05^(1/K). İki sütun da bizim hesabımız. On bölgede sıfır ihlal görmek bile
"ihlal oranı %10'un altında" demeye yetmez.

Kalibrasyon kümesi sabitlendiğinde gerçek kapsama 1-α'nın çevresinde oynar ve Beta dağılımı izler
([Angelopoulos ve Bates](https://arxiv.org/pdf/2107.07511), tam metin). Bölge başına tek puan kullanılır ve K = 10, α = 0,2 seçilirse dağılım
Beta(9, 2) olur: ortalama 0,82, ama %10 olasılıkla 0,66'nın altında (bizim hesabımız).

### CRC neden HCP'den daha uygun?

Bölge kaybı şöyle tanımlansın: L_k(λ) = k bölgesinde hatası sınırı aşan karelerin oranı. Sınır λ ile büyüdüğü için bu
kayıp hiç artmaz ve 0-1 arasındadır. CRC teoremi yalnız bu kayıp eğrilerinin değiş tokuş edilebilir olmasını ister
([kaynak](https://arxiv.org/pdf/2208.02814), Teorem 1, tam metin). Buradan çıkan sonuçlar bizim çıkarımımızdır:

- Bir uçuşun ardışık kareleri kendi içinde değiş tokuş edilebilir olmak zorunda **değildir**. HCP bunu varsayar.
- Eşik HCP'nin eşiğiyle aynıdır: Σ L_k(λ) + 1 ≤ α (K+1) koşulunu sağlayan en küçük λ.
- Garanti "yeni bölgede beklenen ihlal oranı ≤ α" diye okunur.

### Bir bölgeyi dışarıda bırakma (LORO) hakkında uyarı

Puan işlevi ve bütün ayarlar sabitse, K bölgede LORO ile CRC uygulandığında ortalama ihlal oranı her zaman α'nın altında
kalır. Bu, verinin özelliği değil, yöntemin aritmetiğidir. Kısa gerekçe: her katın eşiği, bütün bölgelerle bulunan eşikten
küçük olamaz. Küçük bir benzetimle de denedik; 2.000 denemenin hiçbirinde ortalama α'yı aşmadı (bizim çıkarımımız).

Bu yüzden "LORO'da %91 kapsama bulduk" cümlesi garantinin **kanıtı olarak sunulmamalı**. LORO şunları göstermek için iyidir:
sınırın genişliği, en kötü bölge, bölgeden bölgeye değişim ve yanlış yöntemlerin farkı.

Her katta model eğitilirse durum değişir. Hiyerarşik jackknife+ için genel garanti 1-2α'ya iner
([Lee ve ark.](https://arxiv.org/html/2306.06342v4), Ek C, tam metin). Duchi ve arkadaşlarının jackknife-minmax yöntemi (α, δ) düzeyini korur, ama
aralığı daha temkinli kurar ([kaynak](https://arxiv.org/html/2403.16336v2), tam metin).

## 3. Eşleştirmede "bilmiyorum" diyebilmek

| Bulgu | Kaynak | Kanıt |
|---|---|---|
| Doğru yerde LoFTR 709, RoMa 4.598 uyumlu eşleşme veriyor. İlgisiz yerde LoFTR 0, RoMa 341. LoFTR için üç ölçütün ikisinde hatasız eşik var; RoMa için üçünde de yok (en iyi doğruluk %98,1) | [GeoAnchor](https://arxiv.org/pdf/2612.00042) | tam metin |
| Uçuş 08'de LoFTR karelerin %4,5'inde konum veriyor. RoMa %95,5'inde veriyor, ama ortalama 6.250 m yanılıyor | [GeoAnchor](https://arxiv.org/pdf/2612.00042) | tam metin |
| Benzer görünen farklı yapıları ayırmada eşleşme sayısı yetmiyor: LoFTR sayısı için ortalama kesinlik 85,3, öğrenilmiş sınıflandırıcı için 95,2 | [Doppelgangers](https://ar5iv.labs.arxiv.org/html/2309.02420) | tam metin |
| Uyumlu eşleşme sayısı yer tanımada çoğu zaman iyi bir belirsizlik ölçüsü, ama eşleyiciye bağlı. On veri kümesi ortalamasında AUPRC: LoFTR ve SuperPoint+LightGlue 94,8; yalnız betimleyici uzaklığı 93,3; RoMa 91,5 | [Sferrazza ve ark.](https://arxiv.org/html/2504.06116v2) | tam metin |
| En yakın adayların haritada ne kadar dağıldığı (SUE) ucuz ve yararlı bir ölçü. Ortalama AUC-PR: SUE 0,77; SIFT-RANSAC 0,76; DELF-RANSAC 0,93 | [Zaffar ve ark.](https://arxiv.org/html/2404.00546v1) | tam metin |
| LightGlue'nun güven sınıflandırıcısı eşleşmeden sonra, ayrı aşamada eğitiliyor | [LightGlue](https://arxiv.org/pdf/2306.13643) | özet |

LightGlue'nun afet sonrası drone-uydu çiftlerinde kalibre olduğunu gösteren bir kaynak bulmadık. Bunu kendimiz ölçmeliyiz.

**Ölçü tasarımı (bizim çıkarımımız):** Her kare yalnız doğru yerle değil, yanlış yerlerle de eşleştirilmeli. En yararlı
puan büyük olasılıkla mutlak eşleşme sayısı değil, **en iyi aday ile en iyi yanlış aday arasındaki fark** olacaktır. Yanlış
adaylar üç zorlukta seçilmeli: rastgele yer, aynı şehirde benzer yer ve doğru yerin 50-100 m yanı.

**Kabul edilenler üzerinde hata oranı:** Kabul koşuluna bağlı risk için
[Seçici CRC](https://arxiv.org/html/2512.12844v1) iki yöntem veriyor (tam metin). Kalibrasyon yalnız geçmiş veriyle yapıldığında garanti
1-δ olasılıkla geçerli ve ek düzeltme istiyor. On bölgede bu düzeltme büyük olasılıkla kullanılamaz sonuç verir; ortak oran
garanti edilip koşullu oran yalnız raporlanmalı (bizim çıkarımımız).

## 4. Haritayı güncelleme ve onarma

| Çalışma | Bize öğrettiği | Kanıt |
|---|---|---|
| [Halodová ve ark.](https://arxiv.org/html/2603.12460) | Haritayı her geçişte son görüntüyle değiştirmek birkaç geçiş sonra kaymaya yol açıyor. Yanlış konumlanan görüntü özellikleri yanlış yere yazıyor. Bir seferde çok özellik değiştirmek riski büyütüyor; en iyi iki yöntem koşu başına %5 değiştirmiş | tam metin |
| [Bürki ve ark.](https://ar5iv.labs.arxiv.org/html/1808.02658) | Yeni veri önce var olan haritada konumlanıyor. Hassasiyet 10 cm eşiğinden kötüyse yeni işaret ekleniyor, iyiyse yalnız gözlem kaydediliyor. Yanlış konumlanmış veri riskini doğrudan incelemiyor | tam metin |
| [Li ve ark., şerit doğrulama](https://par.nsf.gov/servlets/purl/10206854) | Her öğe üç durumdan birinde: tutarlı, tutarsız, **kararsız**. Olasılık ardışık gözlemlerle güncelleniyor | tam metin |
| [Rosen ve ark., kalıcılık filtresi](https://dspace.mit.edu/handle/1721.1/107620) | Bir özelliğin hâlâ var olma olasılığını zaman içinde güncelliyor | özet |
| [RTMap](https://arxiv.org/html/2507.00980v2) | Öğeleri uyan, eskimiş ve yeni diye ayırıyor; gözlemleri belirsizliğe göre ağırlıklandırıyor. Ayrı bir poz hatası kapısı anlatılmıyor | tam metin |
| [PCM](https://robots.engin.umich.edu/publications/jmangelson-2018a.pdf) | Birbirleriyle tutarlı en büyük ölçüm kümesini seçiyor, gerisini atıyor. Harita birleştirmede yanlış bağları elemek için tasarlanmış | tam metin |
| [HD harita incelemesi](https://arxiv.org/html/2409.09726v1) | Kitle kaynaklı güncellemede yanlış veriyle bir bölgenin bozulabileceğini belirtiyor. İtibar sistemi önerisi olası bir yön olarak geçiyor | tam metin |
| [Sato ve ark.](https://www.usenix.org/system/files/vehiclesec25-sato.pdf) | Küçük harita değişikliklerinin benzetimde aracı güvenli yoldan çıkarabildiğini gösteriyor; güncellemelerin doğrulanmasını istiyor | tam metin |
| [Chiciudean ve ark., ICCP 2024](https://users.utcluj.ro/~vivianc/papers/ICCP_2024.pdf) | Drone görüntüsünü OSM bina izleriyle hizalayıp değişim buluyor. Bir dizide ortalama 1,52 m hata. En az %50 örtüşme ve birbirini doğrulayan iki hipotez istiyor. Yıkım sonrası veri ve ikinci uçuş için onarım yok | tam metin |
| [Localization Is Sufficient](https://arxiv.org/pdf/2611.37888) | Harita eskiyince başarı 0,91'den 0,60'a düşüyor. Gerçek drone karesi kullanmadığını ve kare düzeyinde doğruluk vermediğini kendi yazıyor | tam metin |

"Birinci uçuşla uydu haritasını onar, ikinci uçuşta yararını ve zararını ölç" düzenini kuran bir çalışmaya bu taramada
rastlamadık (iki sorgu). [MDPI'daki "harita güncelleme" yöntemi](https://www.mdpi.com/2072-4292/17/20/3470) yalnız arama penceresini
kaydırıyor; saklanan haritayı değiştirdiğine dair bir anlatım yok (tam metin).

**Temel zorluk (bizim çıkarımımız):** Onarılması gereken yer, konumun en az güvenilir olduğu yerdir. Bu nedenle değişmiş
bölgenin yeri, o bölgenin kendi eşleşmesinden alınmamalı. Yer, değişmemiş iki komşu alan arasındaki görsel odometriden
ve bu alanlara yapılan geriye dönük düzeltmeden gelmeli.

## 5. Parçacık filtresinin dayanıklılığı

- [Thrun ve ark.](https://www2.cs.sfu.ca/~vaughan/teaching/415/papers/thrun_robust.pdf) temel yöntemin kaçırılmış robot sorununda uygun olmadığını ve
  algılayıcı **fazla kesin** olduğunda da kötüleştiğini yazıyor. Çözümler arasında rastgele parçacık, ölçümden parçacık
  üretme ve gürültüyü yüksek varsayma var (tam metin).
- Uyarlamalı MCL iki ortalama tutar: yavaş ve hızlı. Rastgele parçacık olasılığı max(0, 1 - w_hızlı / w_yavaş) olur
  ([ders notu](https://calvinfeng.gitbook.io/probabilistic-robotics/localization/grid-and-monte-carlo/monte-carlo-localization), ikincil kaynak).
- GeoAnchor düz bir aykırı değer tabanı ve ölçümden parçacık ekleme kullanıyor. Bir filtre, doğru ölçümler gelirken 20 kare
  boyunca 105 m ötede kilitli kalmış. Ölçümden eklemeyi kaldırmak ortancaya 1,0 m ekliyor. Aykırı değer tabanını kaldırmak
  ise ölçülebilir fark yaratmamış ([kaynak](https://arxiv.org/pdf/2612.00042), tam metin).
- Etkin parçacık sayısı (ESS) düşünce yeniden örnekleme yapılır; N/2 yaygın bir eşiktir
  ([derleme](https://arxiv.org/pdf/2511.01281), özet).

**Bizim çıkarımlarımız:**

- ESS ve parçacık yayılımı doğruluk ölçüsü değildir. Bütün parçacıklar yanlış yerde toplanınca yayılım küçük, güven büyük
  görünür. Yayılım tek başına PL olarak kullanılmamalı.
- Ölçümden parçacık ekleme iki yönlüdür. Doğru ölçümde kurtarır, kendinden emin yanlış ölçümde filtreyi yanlış yere taşır.
  Ekleme, birbiriyle odometri üzerinden tutarlı birkaç ölçümden sonra yapılmalı.
- Eski harita hatası kareler arasında bağımsız değildir. Aynı yanlış kanıt her karede yeniden çarpılırsa sahte kesinlik
  oluşur. Olabilirliği yumuşatma ayrı bir deney olarak sınanmalı.

## 6. Referans kaymasını döngüsel olmadan ölçmek

### Kaymanın kaynakları

| Kaynak | Bilinen büyüklük | Kanıt |
|---|---|---|
| WorldView-1/2/3 ürün belirtimi | Yatay CE90 5,0 m; algılayıcı bazında bildirilen değerler 4,0 / 3,5 / 3,5 m | [ORNL raporu](https://www.osti.gov/servlets/purl/2573344), tam metin |
| WorldView-3 HD, bağımsız ölçüm | Pankromatik bantta CE90 La Crau'da 1,84 m (61 nokta), Ankara'da 1,81 m (yalnız 8 nokta). Ürünün kendi üst verisi 10,16 m yazıyor | [ESA teknik notu](https://earth.esa.int/eogateway/documents/20142/37627/Technical-Note-on-Quality-Assessment-for-Maxar-WorldView-3-HD-Products.pdf), tam metin |
| 1:12.000 ölçekli ortorektifiye 30 cm ürün | Belirtim CE90 < 10,2 m | [aynı not](https://earth.esa.int/eogateway/documents/20142/37627/Technical-Note-on-Quality-Assessment-for-Maxar-WorldView-3-HD-Products.pdf), tam metin |
| Maxar ARD | Kılavuz ortorektifikasyonu ve isteğe bağlı blok dengelemeyi anlatıyor; **CE90 vermiyor** | [ARD kılavuzu](https://developers.maxar.com/docs/specifications/ard-user-guide/about-ard), tam metin |
| Maxar Open Data | ARD hattıyla üretildiği yazıyor; **doğruluk bilgisi yok** | [AWS kaydı](https://registry.opendata.aws/maxar-open-data/), tam metin |
| Afet sonrası drone mozaiği ile bina izi | 51 mozaikte ortalama 2,46 m, ortanca yaklaşık 2,0 m, %99'luk değer 8,4 m. Yön ve miktar mozaik içinde değişiyor | [Alignment Errors](https://arxiv.org/html/2405.06593v2), tam metin |
| OpenAerialMap gönüllü mozaikleri | Topluca ölçülmüş bir doğruluk değeri **bulunamadı**. Yukarıdaki satır yalnız yakın bir örnektir | arama sonucu |
| Depremin yatay kayması | Faya yakın toplam kayma Karasu/Amanos bölümünde ortalama 3,8 ± 1,2 m, Pazarcık'ta 6,0 ± 1,1 m | [Scientific Reports 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC10957881/), tam metin |
| Hatay'da GNSS istasyonu | HAT2'de en büyük yatay yer değiştirme 68,97 cm | [Pırtı 2024](https://journals.vilniustech.lt/index.php/GAC/article/view/19634), özet |

Fay kayması iki yaka arasındaki göreli harekettir. Bir noktanın mutlak hareketi genelde bundan küçüktür ve yere göre
değişir. Yine de deprem **öncesi** harita ile deprem **sonrası** GNSS arasında gerçek bir fark vardır. Bu fark konumlama
hatası değildir (bizim çıkarımımız). İslahiye faya yakın olduğu için özellikle denetlenmeli.

### Ölçüm yöntemleri

Kaynağı yazılmayan artı ve eksiler bizim değerlendirmemizdir.

| Yöntem | Artısı | Eksisi |
|---|---|---|
| Elle seçilen kontrol noktası | Öğrenilmiş eşleyiciden bağımsız, yıkımı insan ayırt eder | Emek ister, kişiye göre değişir |
| Faz korelasyonu ([AROSICS](https://www.mdpi.com/2072-4292/9/7/676), tam metin) | Açık kaynak; güvenilirlik, yapısal benzerlik ve RANSAC süzgeçleri var. Kendi uydu testlerinde 0,3 piksel dolayında RMSE | Görüntüler benzer olmalı. Dönmeye dayanıklı değil. Arazi değişimi ve bulut sonucu bozuyor |
| Karşılıklı bilgi ([Patel ve ark.](https://www.dynsyslab.org/wp-content/papercite-data/pdf/patel-icra20.pdf), tam metin) | Işık farkına dayanıklı; altı 1.132 m uçuşta 3 m'nin altında RMSE | Tekrarlayan doku ve büyük gölge yanıltıyor |
| Yol çizgisi hizalama ([Costea ve Leordeanu](https://bmva-archive.org.uk/bmvc/2016/papers/paper118/paper118.pdf), özet; [DLR](https://elib.dlr.de/209913/), özet) | Bina yıkımından az etkilenir | OSM bağımsız doğru sayılamaz; uydudan kaymış çizilmiş olabilir |

Üç uyarı:

- **Tek kaydırma yetmeyebilir.** Drone mozaiklerindeki kayma tekdüze değil; yazarlar tek doğrusal dönüşümün uygun olmadığını
  söylüyor ([kaynak](https://arxiv.org/html/2405.06593v2), tam metin).
- **Zemindeki noktalar kullanılmalı.** Yüksek yapılar eğik çekimde kayar. OSM rehberi de hizalamada zemindeki nesneleri
  öneriyor ([kaynak](https://wiki.openstreetmap.org/wiki/Using_aerial_imagery), tam metin). Çatı köşesi kullanılmamalı.
- **Ölçüm aracı da sınanmalı.** [Bir eş-kayıt çalışması](https://arxiv.org/html/2608.22300) görüntüye bilinen bir kayma ekleyip yöntemin bunu
  bulup bulmadığına bakıyor. Orada AROSICS'in en kötü durumu, bloktaki en iyi sonucun 408 katı (tam metin). Otomatik araca körü
  körüne güvenilmemeli.

## Bu proje için somut kararlar

Aşağıdaki sayısal eşikler, kaynak belirtilmedikçe **bizim önerimizdir**. Deney başlamadan dondurulmalı.

### Karar 1. Hata sınırı: bölge düzeyinde CRC

- **Birim:** Bağımsız bölge. Komşu mozaikler tek bölge sayılır. Defne, Turunçlu, iki Narlıca ve Hatay Uçuş 1, aksi
  gösterilmedikçe **tek Antakya grubu** olur. Eldeki sekiz mozaik böylece dört gruba iner: Antakya, Kahramanmaraş,
  İslahiye, Osmaniye. Aynı bölgenin bütün uçuşları, tarihleri ve kareleri aynı tarafta kalır.
- **Puan:** s = gerçek hata / u(x). u(x) sabit ve basit bir belirsizlik işlevi: parçacık yayılımı, aday dağılımı ve alt
  sınır. Ayarları kalibrasyon bölgelerinde değil, ayrı geliştirme verisinde seçilir.
- **Sınır:** PL(x) = λ · u(x). λ, Σ L_k(λ) + 1 ≤ α (K+1) koşulunu sağlayan en küçük değerdir. L_k, bölgedeki sınır aşımı oranıdır.
- **Risk düzeyi:** Ana sonuç α = 0,20. α = 0,10 yalnız kalibrasyonda en az 9 bağımsız bölge varsa verilir. LORO için bu, toplam
  en az 10 bölge demektir. α = 0,05 hedeflenmez; kalibrasyonda 19 bölge ister.
- **Bugünkü durum:** Dört grupla LORO yapılırsa kalibrasyonda üç grup kalır ve en küçük α 0,25 olur. İlk iş, bağımsız bölge
  sayısını en az 10'a çıkarmak. Çıkmazsa Türkiye sonucu garanti değil, **betimleyici sonuç** olarak yazılır.
- **İkinci sonuç:** Duchi (α, δ) sınırı, α = 0,10 ve δ = 0,20. Anlamı: "Yeni bölgelerin en az %80'inde karelerin en az %90'ı sınır
  içinde." En az 4 kalibrasyon bölgesi ister; bu kadar az bölgede sınır, en kötü bölgenin puanına eşit olur.
- **Hasar sınıfı:** Mondrian ana garanti olmaz. Kapsama hasar düzeyine göre ayrıca raporlanır. Sınıf, uçuşta görülebilen bir ölçüyle
  tanımlanmalı; gerçek hasar etiketi uçuş anında bilinmez.
- **Asıl sınama:** LORO yanında iki geçiş denemesi yapılır: az hasarlıdan çok hasarlıya ve ABD afetlerinden Türkiye'ye. Burada
  garanti beklenmez; ne kadar bozulduğu ölçülür.
- **Yazılacak cümle:** "Bölgeler değiş tokuş edilebilir varsayımı altında, yeni bir bölgede beklenen sınır aşımı oranı en çok α."

### Karar 2. Karşılaştırma yöntemleri

| Konu | Yöntemler |
|---|---|
| Hata sınırı | (a) parçacık filtresi 3σ, (b) tek sabit yarıçap, (c) kare düzeyinde split conformal, (d) RAIM türü PL, (e) havuzlanmış dağılım, (f) **bölge düzeyinde CRC**, (g) Duchi (α, δ) |
| Güven puanı | Eşleşme sayısı, uyumlu oranı, eşleyicinin kendi güveni, SUE, parçacık yayılımı, en iyi yanlış adayla fark |
| Eşleyici | LoFTR, SuperPoint+LightGlue, RoMa. Hepsi aynı doğru ve yanlış çiftlerle sınanır |
| Filtre | Düz filtre, aykırı değer tabanı, ölçümden ekleme, tutarlılık kapılı ekleme |

(c) özellikle gerekli: kareleri bağımsız saymanın sınırı ne kadar yanlış daralttığını gösterir.

### Karar 3. Yanlış güvenin tanımı

- **Kabul:** PL ≤ AL.
- **Yanlış güven (ana ölçü, HMI):** Kabul edilmiş ve gerçek hata > AL. Oran **bütün karelere** bölünür.
- **Yanıltıcı bilgi (MI):** Kabul edilmiş ve gerçek hata > PL.
- **Koşullu yanlış güven:** Aynı olay, yalnız **kabul edilen** karelere bölünür. Her zaman birlikte raporlanır.
- **Kullanılabilirlik:** Kabul edilen karelerin oranı. Bu olmadan diğerleri yanıltır; hep "bilmiyorum" diyen sistem sıfır yanlış güven verir.
- **AL:** 10, 25 ve 50 m; ana değer 25 m. Tek eşik seçip sonra değiştirmek yasak.
- **Referans belirsizliği:** Hata AL'ye u_ref'ten yakınsa kare "belirsiz" sayılır. Sonuç, bu kareler iyi ve kötü sayılarak iki kez verilir.
- **Bölge ağırlığı:** Önce bölge içi oran, sonra bölgelerin ortalaması. En kötü bölge ayrıca yazılır. Güven aralığı bölge
  yeniden örneklemesiyle kurulur.
- **Olay ölçüsü:** Kare oranının yanında, kesintisiz en uzun yanlış güven süresi ve mesafesi verilir.
- **Görsel:** Bölge başına bir Stanford diyagramı.

PL ≥ hata olduğunda HMI oluşamaz. Bu yüzden Karar 1'deki sınır, ortak HMI oranını da α ile sınırlar. Koşullu oranı
sınırlamaz (bizim çıkarımımız).

### Karar 4. Onarım güvenlikleri

Karşılaştırılacak düzenler: **onarma**, **körlemesine değiştir**, **yalnız PL kapısı**, **bütün kapılar**. Kapılar tek tek
çıkarılarak da denenir.

1. **Özgün harita silinmez.** Onarım ayrı katmandır; her parçanın kaynağı, zamanı ve PL'si tutulur. Geri alma tek adımdır.
2. **PL kapısı.** Kaynak karenin PL'si sınırın altında olmalı. Başlangıç önerisi: AL'nin yarısı.
3. **Çapa kapısı.** Değişmiş alanın çevresindeki değişmemiş zemin eski haritayla uyuşmalı. Konum bu çapalardan gelir.
4. **Tutarlılık kapısı.** PCM türü denetim: gözlemler odometriyle birbirini doğrulamalı. Aynı geçişin ardışık kareleri tek
   gözlem sayılır; ortak kaymaları vardır.
5. **Üç durum.** Aynı, değişmiş, **kararsız**. Kararsız yere dokunulmaz.
6. **Karantina.** Yeni parça önce gölge katmanda bekler. Eski ve yeni parça birlikte sınanır; yenisi bağımsız gözlemde daha iyi
   uyarsa etkinleşir.
7. **Değişim bütçesi.** Bir uçuşta değişebilecek alanın üst sınırı vardır. Aşılırsa onarım durur ve insan bakar.

**Bozma testleri:** Parçalara 10, 25 ve 50 m kayma verilir. Güncellemelerin %5, %10 ve %20'si yanlış yerden alınır. Bütün
uçuşa ortak bir kayma eklenir; bu en zor sınamadır, çünkü gözlemler birbiriyle tutarlı kalır.

**Ölçüler:** İkinci uçuşta hata, yanlış güven ve kullanılabilirlik. Ayrıca **zarar oranı**: onarılmış haritanın eski haritadan
belirgin biçimde kötü olduğu parça oranı. Yanlış kabul edilen ve gereksiz reddedilen onarım oranları da verilir.
Ortalama iyileşme, zarar oranını gizlememeli.

**Sızıntı yasağı:** İkinci uçuş, onarımda kullanılan mozaiğin kendisinden kesilemez. Aynı pikseller kullanılırsa sonuç yapay
olarak kusursuz çıkar. Farklı tarihli ya da farklı uçuşa ait görüntü gerekir. Böyle bir çift yoksa onarım iddiası yapılmaz.

### Karar 5. Referans kaymasının ölçümü

1. **İki hata ayrı yazılır.** *Haritaya göre hata* kayma düzeltildikten sonraki hatadır. *Mutlak hata* kaymayı da içerir. Ana sonuç
   haritaya göre hatadır. Gerçek koordinat iddiası için kayma payı PL'ye eklenir.
2. **Ana yöntem elle seçilen noktadır.** Bölge başına en az 30 nokta, bir ızgaraya yayılır. Yalnız zemindeki ve yıkılmamış
   ayrıntılar kullanılır. İki kişi birbirinden ve algoritma sonuçlarından habersiz işaretler.
3. **Noktalar bölünür.** 20'si dönüşümü bulmak, 10'u denetlemek içindir. u_ref, denetim noktalarındaki %90'lık hatadır. İki kişi
   arasındaki fark da yazılır.
4. **Bağımsız denetim:** Kenar görüntüsünde faz korelasyonu ve karşılıklı bilgi. Yıkılmış alanlar maskelenir. LoFTR, LightGlue,
   RoMa ve DINO bu adımda **kullanılmaz**. OSM yolları yalnız üçüncü, zayıf denetimdir.
5. **Araç sınaması:** Görüntüye bilinen 1, 3, 5 ve 10 m kaymalar eklenir. Bunları geri bulamayan araç o bölgede kullanılmaz.
6. **Dönüşüm sırası:** Önce kaydırma, sonra benzerlik, sonra afin. Daha karmaşığına yalnız denetim noktalarında hata belirgin
   düşerse geçilir. Kalan hata haritası yayımlanır.
7. **Kabul koşulu:** u_ref ≤ AL/3. Sağlamayan bölge, o AL için değerlendirme dışıdır.
8. **Yasak:** Kaymayı, sınanan konumlama yönteminin ortalama hatasından çıkarmak. Bu, yöntemin hatasını referansa saklar.
9. **Deprem kayması:** İslahiye ve faya yakın bölgelerde fayın iki yakası ayrı ölçülür. Tek kaydırma kullanılmaz.

### Açık kalanlar

- En az 10 bağımsız bölge bulunabilir mi? Bütün garanti planı buna bağlı.
- Aynı yerin, afet sonrası iki **farklı** uçuşu var mı? Onarım deneyi buna bağlı.
- Open Data görüntülerinin Türkiye'deki gerçek doğruluğu bilinmiyor; bölge bölge ölçülecek.
- ABD afet bölgeleriyle Türkiye deprem bölgelerinin değiş tokuş edilebilir olduğunu savunmak zor. Birleştirilirse bu varsayım
  açıkça yazılmalı.
