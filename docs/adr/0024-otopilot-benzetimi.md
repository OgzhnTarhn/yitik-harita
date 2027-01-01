# ADR 0024: Konumu otopilota vermek (ArduPilot benzetimi)

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

Kapalı döngüdeki araç noktasal bir kütleydi; tahmini yönlendirmeye veren kod bizimdi. Gerçek bir drone'da konumu otopilot kullanır, kendi süzgeciyle
(EKF) birleştirir ve aracı eğerek uçurur. Bulduğumuz konum bir otopilota verildiğinde araç hâlâ hedefe varıyor mu, bilinmiyor.

## Kurulum

- **Otopilot:** ArduPilot'un resmi benzetimi (ArduCopter, kararlı sürüm), kapsayıcı içinde, gerçek zamanda. Aracın fiziği, algılayıcıları ve EKF'si onundur.
- **Kamera:** ArduPilot'un **gerçek** konumu ve eğiminden drone mozaiği kesilir. Kamera gövdeye sabittir; araç eğilince görüntü de eğilir.
- **Köprü** (`scripts/otopilot.py`): iki ayrı hızda çalışır.
  - 2 saniyede bir kare C++ motoruna gider; motor karenin **çekildiği andaki** konumu verir.
  - Saniyede en az 4 kez, art arda görüntülerden ölçülen hareketle bu konum **şimdiki ana** taşınır ve `ODOMETRY` iletisiyle, belirsizliğiyle birlikte
    otopilota gönderilir. Motorun gecikmesi böylece konuma karışmaz.
- **Uçuş:** kalkış ve ilk 100 m uydu konumuyla. Sonra EKF dış konuma geçirilir ve benzetimin uydu alıcısı kapatılır. Yol noktaları otopilota dünya
  koordinatıyla verilir; otopilot kendi inandığı konuma göre uçar.
- **Bekleme:** filtrenin std'si 50 m'yi aşınca (ADR 0006'daki sınır) köprü otopilota olduğu yerde durmasını söyler. 30 saniyede toparlanmazsa görev biter.

Köprü gerçek konumu yalnız kamerayı üretmek ve sonucu ölçmek için bilir; yönlendirmeye ve konuma karışmaz.

## Ölçüm

Kapalı döngüde kullanılan altı bölge çiftinden yolu en uzun dördünde (iki Canoas, Dandora, Ruai) beşer uçuş, aynı yollar, eski harita: 20 uçuş. Yol noktası 15 m'den yakına gelince alınır.

| | Ölçüt |
|---|---|
| Varış | 20 uçuşun en az 18'inde son noktaya ulaşılır ve gerçek konum hedefe en çok 25 m uzaktadır |
| Yanlış varış | 0: otopilot "vardım" derken gerçek konum 25 m'den uzakta olmaz |
| Hız | `ODOMETRY` iletileri arasındaki süre, uçuşların tamamında, %95 oranında en çok 250 ms |
| Kopma | EKF dış konumu reddedip kendini kapatmaz (EKF failsafe yok) |

Karşılaştırma için her çiftte bir uçuş da dış konum **verilmeden** yapılır; bunlar sayıma girmez, uydu konumu gidince otopilotun tek başına ne yaptığını gösterir.

**Beklenti.** Kapalı döngüde haritalı 60 uçuşun 60'ı varmıştı (ADR 0010). Burada eğilen gövde görüntüyü bozar ve iki süzgeç üst üste çalışır; bir iki uçuşun beklemeye geçmesi
bekleniyor.

## Sınırları

- Benzetimdir: gerçek otopilot donanımı, telsiz ve rüzgârlı hava yok; benzetimin rüzgârı 3 m/s'dir.
- İlk ve ikinci görüntü farklı tarihli drone uçuşlarındandır ama kamera kusursuzdur (donma, titreşim bulanıklığı yok).
- Kod yalnız bilinen noktalar arasında uçurur; iniş, engelden kaçınma ve otomatik hedef seçimi yoktur.

## Ölçümden önceki hata ayıklama (1 Ocak 2027)

Köprü, konum motoru **yerine** gerçek konuma 2 m gürültü ekleyen bir cevaplayıcıyla denendi; ekran kartı kullanılmadı. Bunlar ölçüm değildir, ölçütler ve yollar değişmedi.
İlk dört deneme `canoas-25-28` çiftinin 0. yolundaydı (ölçümde de var); sonrakiler ölçümde olmayan `ruai-ward-chokka` çiftinde yapıldı.

| Görülen | Neden | Yapılan |
|---|---|---|
| Otopilot motorları çalıştırmıyor ("VisOdom: not healthy") | Dış konum seçiliyse uçmadan önce veri ister | Köprü yerdeyken uyduyla bilinen konumu gönderir; denetim kapatılmadı |
| İlk iletide hata | Hızı gövde eksenine çeviren satır hiç çalışmamıştı | Düzeltildi, testi yazıldı |
| Uydu kesildikten 2 saniye sonra EKF failsafe: konumun ret oranı 0,01, hızınki 2,2 | Otopilot hız belirsizliğini iletiden değil `VISO_VEL_M_NSE` ayarından okur (varsayılan 0,1 m/s) | Ayar 1,0 m/s. Sonraki uçuşta ölçülen hata eksen başına 0,8 m/s |
| Araç yatarken hızda 6 m/s'ye varan hata | Kare bir anın pozundan çiziliyor, eğim çizim bittikten sonra okunuyordu | Kare, eğim ve zaman damgası aynı anda alınır |

Yatış ve yunuslama işaretleri otopilotun dönüş matrisiyle karşılaştırıldı (`tests/test_otopilot.py`). Yerde bekleme, kalkış ve başlangıç noktasına gidiş uyduyla yapıldığı ve ölçülmediği için 4 kat hızlı
benzetilir; ölçülen kısım gerçek zamandadır.

Bu düzeltmelerle deneme uçuşu 1200 m'lik yolu uydu kapalıyken tamamladı. Konum sahte cevaplayıcıdan geldiği için bu, yalnız köprünün çalıştığını gösterir.
