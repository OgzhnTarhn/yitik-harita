# Yitik Harita

GPS kesildiğinde bir drone, yerini uydu haritasına bakarak bulabilir. Peki harita artık gerçeği göstermiyorsa?

Bu proje üç şeyi ölçer: afetten sonra eski haritayla konum bulmak ne kadar bozuluyor, sistem yanıldığını biliyor mu, ilk uçuşun
görüntüsüyle onarılan harita ikinci uçuşa yarıyor mu?

> **Gerçek uçuş yapılmadı.** Kareler, gerçek drone uçuşlarından üretilmiş harita mozaiklerinden benzetilmiş bir kamerayla
> kesildi; yalnız 6. ve 7. bölümdeki gerçek kareler bir uçaktan, 9. bölümdekiler drone'dan, hazır veri setlerinden geliyor. Kapalı döngü uçuşu bilgisayar benzetimidir. Sistem sahada denenmedi ve gömülü bir cihazda ölçülmedi.

[English](README.en.md)

![Kayıt oynatma ekranı: solda konumun hata sınırı ve kamera karesiyle haritadaki aynı yer, sağda uydu haritasında uçuş yolu](docs/gorsel/kayit.png)

Görüntü: OpenAerialMap (CC BY 4.0) ve Maxar Open Data (CC BY-NC 4.0). Canoas, Brezilya.

## Sonuçlar

Geliştirme verisi 7 ülkeden, birbirinden en az 1 km uzak 19 yerdir; her deney bunların uygun olanlarında yapıldı ve yer sayısı yanında
yazıyor. Oranlar yerlerin ortalamasıdır, köşeli parantez %95 aralığıdır (az yerle bu aralık da kabadır).

Kısaca:

- Eski haritanın zararı yerden yere çok değişiyor. Jamaika'da bir yerde tek karede bulunan kare %78,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-bn40*100-->'ten %8,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-bn40*100-->'e düştü; Florida'da neredeyse fark çıkmadı, Brezilya'da eski harita daha iyiydi.
  Beş yerin ortalamasında, uçuş boyunca 25 m içinde kalan kare eski haritayla %77,0<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/eski/deger*100-->, sonraki haritayla %97,8<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/guncel/deger*100-->; bu fark beş yerle kesin değil.
- Başka yerlerde, tarihi seçilmiş uydu görüntüleriyle yapılan ayrı deneyde kayıp haritanın yaşından değil afetten geldi: afetin payı dört yerin üçünde görüldü (ortalama 12,2<!--=faz14_afet_yas.json#afet_ortalama*100--> puan), 2-4 yıllık yaşın payı dört şehrin hiçbirinde.
- Harita değiştikçe sistem susuyor. Tek karede güvenip yanıldığı kare bütün karelerin %1'inden az. Uçuş filtresinde ise afet yaşamamış yerlerde bile %3,7<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_guvenli/emin_ama_yanlis/deger*100-->.
- Onarılan harita ikinci uçuşun tek tek karelerinde işe yarıyor (%62,6<!--=faz5_onarim.json#onarim/eski/basari/deger*100--> → %83,0<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari/deger*100-->), ama bunun değişimi onarmaktan geldiği gösterilemedi.
- Gerçek bir uçaktan çekilmiş 199<!--=faz12_vpair.json#kareler/kare--> karenin %95,5<!--=faz12_vpair.json#kareler/basari/deger*100-->'i, hiçbir ayar değiştirilmeden, güncel bir haritada 25 m içinde bulundu. Gerçek kare eski haritayla denenmedi.
- Hareket görüntüden ölçülüp filtreye bilmediği hatalar verilince ilk ölçüm tutmadı, bir düzeltme turundan sonra yeni uçuşlarda tuttu. Rüzgârı ölçemeyen bir hareket kaynağıyla ise
  25 m içindeki kare değişmemiş yerlerde %94,8<!--=faz13_hareket_2.json#filtre/taban/roller/kontrol/basari/deger*100-->'den %43,5<!--=faz13_hareket_2.json#filtre/E2/roller/kontrol/basari/deger*100-->'e düşüyor (7. bölüm).
- Önceden konan hedeflerden dördü ilk ölçümde tutmadı: harita hizalama denetimi, motorun hızı, motorun Python'la eşliği, filtrenin bilmediği hareket hatasına dayanması. Yöntem düzeltilip yeniden ölçülünce
  dördü de tuttu; ilk sayılar da bu sayfada duruyor. Eşleştirme hedefi (%70) yalnız yavaş RoMa ile tuttu; sistemin kullandığı ALIKED %55,9<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100-->'da kaldı.
- İki hedef hiç tutmadı. Uçuş filtresi yanlış yerden kendini kurtaramıyor: iki deneme de aracı gereksiz yere durdurdu, özellik kapalı bırakıldı
  ([ADR 0012](docs/adr/0012-filtre-kurtarma.md)). Gerçek karelerde yalnız hareketle gidilince sapma yolun %4,7<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100-->'si, hedef en çok %3'tü.

### 1. Eski harita ne kadar bozuyor?

Aynı kareler, afetten önceki ve sonraki uydu haritasıyla (9 bölge, 5 yer):

| 25 m içinde bulunan kare | Eski harita | Güncel harita |
|---|---|---|
| Tek kare | %58,9<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/basari_25/deger*100--> | %84,5<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/basari_25/deger*100--> |
| Uçuş boyunca (parçacık filtresiyle) | %77,0<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/eski/deger*100--> | %97,8<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/guncel/deger*100--> |

Ortalama, birbirinden çok farklı beş yeri gizliyor. Tek karede, yer yer:

| Yer | Eski haritanın tarihi | Güncel haritanın tarihi | Eski haritayla | Güncel haritayla |
|---|---|---|---|---|
| Jamaika, Crawford'un 14 km kuzeyi | Ekim 2022 | Kasım 2025 | %8,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-bn40*100--> | %78,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-bn40*100--> |
| Jamaika, Montego Bay | Ekim 2022 | Kasım 2025 | %53,3<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-mobay*100--> | %91,7<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-mobay*100--> |
| Jamaika, Crawford | Ekim 2022 | Kasım 2025 | %61,7<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-crawford*100--> | %95,0<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-crawford*100--> |
| Florida, Fort Myers | Ocak 2022 | Ekim 2022 | %81,5<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/fl-fortmyers*100--> | %82,7<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/fl-fortmyers*100--> |
| Brezilya, Canoas | Şubat 2024 | Mayıs 2024 | %89,4<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/br-canoas*100--> | %75,0<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/br-canoas*100--> |

Tek karedeki fark ortalama 26<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/basari_25_farki_guncel_eksi_eski/deger*100--> puan, %95 aralığı 1<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/basari_25_farki_guncel_eksi_eski/alt*100--> ile 50<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/basari_25_farki_guncel_eksi_eski/ust*100--> puan arası. Zararın büyüğü Jamaika'da; oradaki eski harita kasırgadan
üç yıl önce çekilmişti, yani haritanın yaşı ile afetin etkisi burada birbirinden ayrılamıyor; aşağıda ayrı bir deneyle ayrıldı. Canoas'ta "güncel" harita selin ortasında, 7 Mayıs'ta
çekildi ve sokakları su altında gösteriyor; uçuşlar ise su büyük ölçüde çekildikten sonra, 25-26 Mayıs'ta yapıldı. Eski haritanın orada daha iyi çıkmasının olası nedeni bu.

**Kazanç afetten mi, haritanın yaşından mı? Afetten.** Tarihi seçebilmek için bu deneyde kareler de uydu görüntüsünden kesildi, o yüzden oranlar
yukarıdakilerle karşılaştırılamaz. Her olayda hasarı görülen bir mahalle, birkaç kilometre ötedeki sağlam bir mahalleyle karşılaştırıldı:

| Olay (önceki harita afetten 3 gün ile 8 ay arası önce) | Hasarlı mahalle, sonraki harita | Hasarlı mahalle, önceki harita | Afetin payı (puan) |
|---|---|---|---|
| Altadena, ABD: yangın | %98,8<!--=faz14_afet_yas.json#afet/altadena/hasarli/yakin*100--> | %82,5<!--=faz14_afet_yas.json#afet/altadena/hasarli/once*100--> | 23,8<!--=faz14_afet_yas.json#afet/altadena/etki/deger*100--> [12,6<!--=faz14_afet_yas.json#afet/altadena/etki/alt*100-->; 35,7<!--=faz14_afet_yas.json#afet/altadena/etki/ust*100-->] |
| Fort Myers Beach, ABD: kasırga | %76,2<!--=faz14_afet_yas.json#afet/fort-myers-beach/hasarli/yakin*100--> | %57,5<!--=faz14_afet_yas.json#afet/fort-myers-beach/hasarli/once*100--> | 11,2<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/deger*100--> [1,4<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/alt*100-->; 21,1<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/ust*100-->] |
| Porto Alegre, Brezilya: su baskını | %92,5<!--=faz14_afet_yas.json#afet/porto-alegre/hasarli/yakin*100--> | %86,2<!--=faz14_afet_yas.json#afet/porto-alegre/hasarli/once*100--> | 11,2<!--=faz14_afet_yas.json#afet/porto-alegre/etki/deger*100--> [2,0<!--=faz14_afet_yas.json#afet/porto-alegre/etki/alt*100-->; 21,3<!--=faz14_afet_yas.json#afet/porto-alegre/etki/ust*100-->] |
| Paiporta, İspanya: sel | %98,8<!--=faz14_afet_yas.json#afet/paiporta/hasarli/yakin*100--> | %95,0<!--=faz14_afet_yas.json#afet/paiporta/hasarli/once*100--> | 2,5<!--=faz14_afet_yas.json#afet/paiporta/etki/deger*100--> [-3,8<!--=faz14_afet_yas.json#afet/paiporta/etki/alt*100-->; 8,8<!--=faz14_afet_yas.json#afet/paiporta/etki/ust*100-->] |

Afetin payı dört yerin üçünde görüldü (sınır 10 puan); ikisi sınırı az farkla geçiyor. Afet yaşamamış dört şehirde 1,9-4,2 yıl uzaktaki harita, birkaç haftalık harita
kadar iyiydi: fark ortalama -1,2<!--=faz14_afet_yas.json#yas_ortalama*100--> puan, hiçbirinde kayıp 10 puana varmadı. Belirleyici olan yukarıdan görünen değişim: Mandalay depreminde binalar çöktü ama çatı ve yol
düzeni kaldığı için kayıp görülmedi. Ağır hasarlı yerler bilerek seçildi, ortalama bir afeti anlatmaz ([ADR 0017](docs/adr/0017-afet-mi-yas-mi.md)).

Uçuştaki fark ortalama 21<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/fark_guncel_eksi_eski/deger*100--> puan, aralığı -1<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/fark_guncel_eksi_eski/alt*100--> ile 44<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/fark_guncel_eksi_eski/ust*100--> puan arası: büyük ama beş yerle kesin değil. Bu uçuşlar
yaklaşık 110 m'lik başlangıç belirsizliğiyle başlar; afet yerlerinde yalnız hareket tahminiyle karelerin %0,0<!--=faz3_ucus.json#sonuclar/degismis/eski/yalniz_odometri/basari_25/deger*100-->'ı 25 m içinde kaldı.
Uçuş 800 m'dir ve filtre konumu buluncaya kadar geçen ilk 200 m ölçüme girmez; girseydi sekiz afet yerinin hepsinde eski haritayla başarı %83,3<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_guvenli/basari_25/deger*100--> yerine %78,5<!--=faz3_ucus.json#ilk_adimlar_dahil/degismis/eski/filtre_guvenli/basari_25/deger*100--> olurdu.
**Bu uçuşlar gerçeğinden kolay.** Filtre, hareket gürültüsünün ölçek sapmasını (%2) ve yön kaymasını (adım başına 0,5°) benzetimi üreten modelle aynı
varsayıyor. Gerçek uçuşta gürültü önceden bilinmez, o yüzden başarı daha düşük olabilir; bilinmeyen gürültüyle ölçüm 7. bölümde.

### 2. Sistem yanıldığını biliyor mu?

Cevap ancak hata sınırı 25 m'nin altındaysa kabul edilir. Haritanın ne kadarı hâlâ gerçeği gösteriyor?

| Uyan kısım | Kabul edilen kare | Güvenip yanıldığı kare (bütün kareler içinde) | Güvenip yanıldığı kare (kabul edilenler içinde) | Yer / kare |
|---|---|---|---|---|
| %60'tan çok | %78,3<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/kabul/deger*100--> | %0,25<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/yanlis_guven/deger*100--> | %0,29<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/kosullu_yanlis_guven/deger*100--> | 11<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/grup--> / 1312<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/kare--> |
| %25-60 | %64,0<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/kabul/deger*100--> | %0,68<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/yanlis_guven/deger*100--> | %1,30<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/kosullu_yanlis_guven/deger*100--> | 11<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/grup--> / 1080<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/kare--> |
| %25'ten az | %37,2<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/kabul/deger*100--> | %0,50<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/yanlis_guven/deger*100--> | %1,90<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/kosullu_yanlis_guven/deger*100--> | 5<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/grup--> / 360<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/kare--> |

Harita eskidikçe sistem daha az cevabı kabul ediyor. Yanlışına güvendiği kareler bütün karelerin %1'inin altında kalıyor, ama kabul
ettikleri içindeki payı artıyor. Bu yerler yöntemin seçildiği yerlerdir, yani sonuç biraz iyimserdir.
**Uçuşta güvene göre ağırlık veren filtre sade filtreden üstün çıkmadı.** Eski haritayla 25 m içinde kalan kare afet yaşamamış yerlerde %92,8<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_guvenli/basari_25/deger*100--> (sade filtre %92,7<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_saf/basari_25/deger*100-->),
afet yerlerinde %83,3<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_guvenli/basari_25/deger*100--> (sade %79,9<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_saf/basari_25/deger*100-->); aralıklar örtüşüyor. Yanlışından emin olduğu kare afet yaşamamış yerlerde %3,7<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_guvenli/emin_ama_yanlis/deger*100-->
(sade %0,6<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_saf/emin_ama_yanlis/deger*100-->), afet yerlerinde %1,8<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_guvenli/emin_ama_yanlis/deger*100--> (sade %2,1<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_saf/emin_ama_yanlis/deger*100-->); bu aralıklar da örtüşüyor. Neden emin olmadığını ise yarım
söyleyebiliyor: "harita değişmiş" ile "yanlış yere eşleşti"yi ayıramıyor (ayırma puanı AUC 0,54<!--=faz4_neden.json#degisim_ayrimi_auc/deger-->; kusursuz ayrım 1, yazı tura 0,50). Arayüz bu yüzden ikisini birleştiriyor.

### 3. Onarılan harita ikinci uçuşa yarıyor mu?

Farklı tarihli iki uçuş, 6 çift, 4 yer (on adayın dördü örtüşme az olduğu için elendi). Birinci uçuş haritayı onarır, ikincisi onarılmış haritada ölçülür.

| | Onarımsız | Üç kapılı onarım |
|---|---|---|
| 25 m içinde bulunan kare | %62,6<!--=faz5_onarim.json#onarim/eski/basari/deger*100--> | %83,0<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari/deger*100--> |
| Güvenip yanıldığı kare | %1,3<!--=faz5_onarim.json#onarim/eski/yanlis/deger*100--> | %1,2<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/yanlis/deger*100--> |
| Kabul edilen kare | %59,2<!--=faz5_onarim.json#onarim/eski/kabul/deger*100--> | %83,9<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/kabul/deger*100--> |
| Kabul edilenler içinde yanılan | %3,4<!--=faz5_onarim.json#onarim/eski/kosullu_yanlis/deger*100--> | %2,0<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/kosullu_yanlis/deger*100--> |

Çift çift, 25 m içinde bulunan kare:

| Çift | Onarımsız | Onarılmış |
|---|---|---|
| Asheville (afet) | %38,3<!--=faz5_onarim.json#onarim/ciftler/asheville/eski/basari*100--> | %51,7<!--=faz5_onarim.json#onarim/ciftler/asheville/politikalar/uc_kapi/basari*100--> |
| Canoas 1 (afet) | %89,7<!--=faz5_onarim.json#onarim/ciftler/canoas-25-28/eski/basari*100--> | %100,0<!--=faz5_onarim.json#onarim/ciftler/canoas-25-28/politikalar/uc_kapi/basari*100--> |
| Canoas 2 (afet) | %86,7<!--=faz5_onarim.json#onarim/ciftler/canoas-dogu-28/eski/basari*100--> | %98,3<!--=faz5_onarim.json#onarim/ciftler/canoas-dogu-28/politikalar/uc_kapi/basari*100--> |
| Dandora (kontrol) | %61,7<!--=faz5_onarim.json#onarim/ciftler/dandora/eski/basari*100--> | %93,3<!--=faz5_onarim.json#onarim/ciftler/dandora/politikalar/uc_kapi/basari*100--> |
| Ruai 1 (kontrol) | %100,0<!--=faz5_onarim.json#onarim/ciftler/ruai-ward-chokka/eski/basari*100--> | %100,0<!--=faz5_onarim.json#onarim/ciftler/ruai-ward-chokka/politikalar/uc_kapi/basari*100--> |
| Ruai 2 (kontrol) | %26,7<!--=faz5_onarim.json#onarim/ciftler/ruai-yeni-dandora3/eski/basari*100--> | %76,7<!--=faz5_onarim.json#onarim/ciftler/ruai-yeni-dandora3/politikalar/uc_kapi/basari*100--> |

**Bu kazanç değişimi onarmaktan gelmiyor olabilir.** Hiçbir şeyin değişmediği kontrol yerleri 0,29<!--=faz5_onarim.json#onarim/role_gore/kontrol/uc_kapi/basari_artisi/deger-->, afet yerleri 0,12<!--=faz5_onarim.json#onarim/role_gore/degismis/uc_kapi/basari_artisi/deger--> kazandı. Yama aynı tür
drone görüntüsü olduğu için eşleşmek zaten kolaylaşıyor.

Konumu yanlış bir uçuş haritayı zehirleyebilir. Tablo, onarımdan önce yanlış kabul edilmeyen ama onarımdan sonra güvenip yanılınan karelerin
oranını verir. Konum hataları yapaydır ve çift başına 30 kare ölçüldü; %0,0 "olmaz" demek değildir. Kapıların bedeli de var: hata yokken
yalnız hata sınırıyla başarı artışı 0,27<!--=faz5_onarim.json#onarim/politikalar/yalniz_sinir/basari_artisi/deger-->, üç kapıyla 0,20<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari_artisi/deger-->.

| Yanlış konum | Yalnız hata sınırı | Üç kapı |
|---|---|---|
| Karelerin %20'si, arka arkaya, 25 m | %20,8<!--=faz5_onarim.json#zehir/9/yalniz_sinir/zarar/deger*100--> | %0,0<!--=faz5_onarim.json#zehir/9/uc_kapi/zarar/deger*100--> |
| Bütün uçuş 25 m | %43,1<!--=faz5_onarim.json#zehir/12/yalniz_sinir/zarar/deger*100--> | %6,7<!--=faz5_onarim.json#zehir/12/uc_kapi/zarar/deger*100--> |
| Bütün uçuş 50 m | %88,3<!--=faz5_onarim.json#zehir/13/yalniz_sinir/zarar/deger*100--> | %28,4<!--=faz5_onarim.json#zehir/13/uc_kapi/zarar/deger*100--> |

### 4. Uçuş boyunca çalışır mı?

Kendi simülasyonumuzda C++ motoru uçuşu yönetti: sistem yalnız kendi tahminini görür, rüzgârı ve sapmayı bilmez. 6 çift, 4 yer, hâl
başına 30<!--=faz6_kapali.json#haritalar/eski/ucus--> uçuş, 200-1200 m. "Vardı", sistem vardığını sandığında gerçekten hedefe 25 m içinde olduğu uçuştur.

| | Vardı | Vardığını sandı, varmadı | Rotadan uzaklık (ortanca) |
|---|---|---|---|
| Yalnız hareket tahmini | %67,5<!--=faz6_kapali.json#haritalar/odometri/vardi/deger*100--> | %25,0<!--=faz6_kapali.json#haritalar/odometri/yanlis_vardi/deger*100--> | 6,3<!--=faz6_kapali.json#haritalar/odometri/yol_uzakligi_m/deger--> m |
| Eski harita | %100<!--=faz6_kapali.json#haritalar/eski/vardi/deger*100--> | %0<!--=faz6_kapali.json#haritalar/eski/yanlis_vardi/deger*100--> | 3,2<!--=faz6_kapali.json#haritalar/eski/yol_uzakligi_m/deger--> m |
| Onarılmış harita | %100<!--=faz6_kapali.json#haritalar/onarilmis/vardi/deger*100--> | %0<!--=faz6_kapali.json#haritalar/onarilmis/yanlis_vardi/deger*100--> | 3,0<!--=faz6_kapali.json#haritalar/onarilmis/yol_uzakligi_m/deger--> m |

Uçuş neredeyse bilinen bir noktadan başlar ve Asheville'de yalnız 200 m kadardır; hareket tahmini tek başına bu yüzden burada 1. bölümdekinden
iyi görünür. Eski haritanın zayıf olduğu tek afet yeri de Asheville'dir, yani uzun ve zor bir afet uçuşu denenmiş olmadı. Araç noktasal bir kütle olarak benzetildi ve rotalar ilk uçuşun alanında kaldı. 30 uçuşta %0 yanlış varış, "olmaz" demek değildir.

**Onarım burada fark yaratmadı.** Uçuş boyunca birkaç doğru kare yetiyor, o yüzden eski harita da bütün uçuşları tamamladı.

C++ motoru dizüstü ekran kartında iki kez ölçüldü. Süre, karelerin %95'inin altında kaldığı değerdir (p95).

| | Hedef | İlk ölçüm (4 yer, 160<!--=faz6_motor.json#ekran-karti/kare--> kare) | İkinci ölçüm (8 yer, 320<!--=faz6_motor_2.json#sekiz/kare--> kare) | İkincinin yalnız yeni 4 yeri |
|---|---|---|---|---|
| Kare başına süre | en çok 500 ms | 829<!--=faz6_motor.json#ekran-karti/sure_p95_ms--> ms, tutmadı | 366<!--=faz6_motor_2.json#sekiz/sure_p95_ms--> ms | 361<!--=faz6_motor_2.json#yeni_dort/sure_p95_ms--> ms |
| Python'dan 2 m'den çok ayrılan kare | en çok %5 | %7,1<!--=faz6_motor.json#ekran-karti/fark_2m_ustu_orani*100-->, tutmadı | %3,1<!--=faz6_motor_2.json#sekiz/fark_2m_ustu_orani*100--> | %2,5<!--=faz6_motor_2.json#yeni_dort/fark_2m_ustu_orani*100--> |
| Python'la fark ortancası | en çok yarım metre | 0,16<!--=faz6_motor.json#ekran-karti/medyan_fark_m--> m | 0,02<!--=faz6_motor_2.json#sekiz/medyan_fark_m--> m | 0,02<!--=faz6_motor_2.json#yeni_dort/medyan_fark_m--> m |
| İşlem belleği | en çok 2048 MB | 1791<!--=faz6_motor.json#ekran-karti/bellek_mb--> MB | 2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB | 2014<!--=faz6_motor_2.json#yeni_dort/bellek_mb--> MB |

- Hız, harita hesabının uçuştan önceye alınmasından ve eşleştiricinin yarım hassasiyetle çalışmasından geliyor. Hazırlık yer başına 1 ile 3,5 dakika
  sürüyor ve en çok 1337<!--=faz6_motor_2.json#hazirlik/us-asheville-cap/boyut_mb--> MB yer tutuyor.
- **Eşlik karşılaştırması da değişti.** İkinci ölçüm, motorla aynı ayarda çalışan Python'a göre. Python'un ilk ölçümdeki hızlandırma ayarı açıkken ayrılan kare
  hâlâ %7,2<!--=faz6_motor_2.json#sekiz/budamali_pythona_gore/fark_2m_ustu_orani*100-->. Tek tek bakınca %5'i aşan yer, aynı ayarda sekizde üç, hızlandırma ayarıyla sekizde beş.
- Bu oranlar yalnız ikisinin de cevap verdiği kareler içindir. Yalnız birinin cevap verdiği kare ilk ölçümde 13<!--=faz6_motor.json#ekran-karti/biri_cevapli-->, ikincide 4<!--=faz6_motor_2.json#sekiz/biri_cevapli-->, hızlandırma ayarıyla 26<!--=faz6_motor_2.json#sekiz/budamali_pythona_gore/biri_cevapli-->.
- Motorun kabul ettiği 227<!--=faz6_motor_2.json#sekiz/guven/motor/kabul--> karenin 1<!--=faz6_motor_2.json#sekiz/guven/motor/yanlis-->'i yanlıştı (37<!--=faz6_motor_2.json#sekiz/guven/motor/en_buyuk_yanlis_m--> m).
- İşlemci yalnız ilk ölçümde denendi: kare başına ortanca yaklaşık 40 saniye. Gömülü cihazda ölçülmedi.

### 5. Türkiye testi

Kod etiketlendikten sonra **bir kez** ölçüldü: 6 Şubat 2023 depremlerinden sonraki 7 drone mozaiği, 4 yer, depremden önceki uydu haritası.
Sistem bu veriyi eğitimde ya da ayar seçiminde görmedi.

| Yer | 25 m içinde bulunan kare | Kabul edilen kare | Kabul edilen / bütün kare | Güvenip yanıldığı (bütün kareler içinde) | Güvenip yanıldığı (kabul edilenler içinde) | Uçuş boyunca 25 m içinde |
|---|---|---|---|---|---|---|
| Antakya çevresi | %76,6<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/basari/deger*100--> | %76,6<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kabul/deger*100--> | 151<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kabul_sayisi--> / 197<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kare--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/yanlis_guven/deger*100--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kosullu_yanlis_guven/deger*100--> | %100,0<!--=faz8_turkiye.json#ucus/gruplar/tr-antakya/filtre_guvenli/basari_25/deger*100--> |
| İslahiye | %75,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/basari/deger*100--> | %75,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kabul/deger*100--> | 45<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kare--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/yanlis_guven/deger*100--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kosullu_yanlis_guven/deger*100--> | %100,0<!--=faz8_turkiye.json#ucus/gruplar/tr-islahiye/filtre_guvenli/basari_25/deger*100--> |
| Kahramanmaraş | %31,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/basari/deger*100--> | %25,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kabul/deger*100--> | 15<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kare--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/yanlis_guven/deger*100--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kosullu_yanlis_guven/deger*100--> | %92,5<!--=faz8_turkiye.json#ucus/gruplar/tr-maras/filtre_guvenli/basari_25/deger*100--> |
| Osmaniye | %76,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/basari/deger*100--> | %78,3<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kabul/deger*100--> | 47<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kare--> | %1,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/yanlis_guven/deger*100--> | %2,1<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kosullu_yanlis_guven/deger*100--> | %100,0<!--=faz8_turkiye.json#ucus/gruplar/tr-osmaniye/filtre_guvenli/basari_25/deger*100--> |
| **Dört yerin ortalaması** | %65,0<!--=faz8_turkiye.json#tek_kare/eski/tum/basari/deger*100--> | %63,7<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul/deger*100--> | 258<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul_sayisi--> / 377<!--=faz8_turkiye.json#tek_kare/eski/tum/kare--> | %0,42<!--=faz8_turkiye.json#tek_kare/eski/tum/yanlis_guven/deger*100--> | %0,53<!--=faz8_turkiye.json#tek_kare/eski/tum/kosullu_yanlis_guven/deger*100--> | %98,1<!--=faz8_turkiye.json#ucus/tum/filtre_guvenli/basari_25/deger*100--> |

Sekizinci mozaik, uydu görüntüsü alanın %90'ını kaplamadığı için elendi. Osmaniye'nin ortasındaki 2×2 km kullanıldı. Antakya çevresi dört
mozaiktir ve kendi içinde çok değişir: %43,3<!--=faz8_turkiye.json#tek_kare/eski/bolgeler/defne-elektrik/basari/deger*100--> (Defne) ile %98,3<!--=faz8_turkiye.json#tek_kare/eski/bolgeler/turunclu-armutlu/basari/deger*100--> (Turunçlu) arası. En küçük mozaik 17<!--=faz8_turkiye.json#tek_kare/eski/bolgeler/narlica-ortaokul/kare--> kare verdi ve uçuşa sığmadı.

**Önceden yazılan beklenti doğrulanmadı.** Beklenti, sistemin afet yaşamamış geliştirme yerlerine göre daha az cevabı kabul etmesi ve daha sık
yanılmasıydı. Kabul oranı orada %52,4<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/kontrol/25/kullanilabilirlik*100--> iken burada daha yüksek çıktı. Bunun bir nedeni haritaların sanılandan az
eskimiş olması olabilir: yedi mozaiğin beşinde haritanın en az üçte ikisi hâlâ gerçekle uyuşuyordu. Uçuşta güvene göre ağırlık veren filtre
sade filtreden daha başarılı olmadı. Yanlış güven tek bir karedir; bu sayıyla "daha iyi" ya da "daha
kötü" denemez. Kahramanmaraş'ta sistem karelerin çoğunu bulamadı, ama kabul ettiklerinde yanılmadı. Deprem sonrası uydu haritasıyla
karşılaştırma yapılmadı, yani bu test değişimin payını göstermez. Dört yer genelleme için azdır.

### 6. Gerçek kamera karesi

Buraya kadarki bütün kareler mozaiklerden kesildi. Sistem, hiçbir ayarı değiştirilmeden, gerçek bir uçaktan çekilmiş karelerle de bir kez denendi:
[VPAIR örnek paketi](https://zenodo.org/records/6473989), Bonn'un güneyi, 13 Ekim 2020, yerden yaklaşık 300 m yükseklik, tek uçuş.

| Ölçü | Sonuç |
|---|---|
| 25 m içinde bulunan kare | 190<!--=faz12_vpair.json#bulunan--> / 199<!--=faz12_vpair.json#kareler/kare--> (%95,5<!--=faz12_vpair.json#kareler/basari/deger*100-->) |
| Konum hatası ortancası | 4,9<!--=faz12_vpair.json#kareler/medyan_m--> m |
| Kabul edilen kare | 186<!--=faz12_vpair.json#kabul_sayisi--> |
| Güvenip yanıldığı kare | 0<!--=faz12_vpair.json#yanlis_guven_sayisi--> |

Bulunamayan dokuz karenin beşi suyun (Ren) üstünde, dördü tarlalarda. Yerleşim ağırlıklı 160<!--=faz12_vpair.json#ortu/yerlesim/kare--> karenin hepsi bulundu.

**Bu, "eski harita sorun değil" ya da "benzetim karamsar" demek değildir.** Harita uydudan değil, 2019-2021 arasında çekilmiş hava fotoğrafından kuruldu, yani günceldi. Uçak
yüksekte olduğu için her kare daha geniş bir alan gösteriyor. Harita yalnız uçuş yolunun çevresindeki yaklaşık 300 m'lik şerit olduğundan yanlış aday da az. Bunların
payı ayrı ayrı ölçülmedi. Ölçümden önce yazılan beklenti %30-50'ydi ve tutmadı. Sonucun gösterdiği şu: yöntem gerçek lens, arazi yüksekliği ve 16<!--=faz12_vpair.json#en_buyuk_yatis_derece--> dereceye varan
yatışla bozulmadı. Başlangıç tahmini ile pusula, yükseklik ve eğim hatası yine yapay eklendi. Kareler birbirine komşu, yani 199 bağımsız kanıt değil.

### 7. Hareket görüntüden ölçülünce

Yukarıdaki benzetim uçuşlarında iki kare arasındaki hareket yapay üretildi ve filtre onun gürültüsünü önceden biliyordu. Burada hareket, art arda iki karenin
ortak noktalarından ölçüldü. Bu bir Python deneyidir; C++ motorunda henüz yok.

**Yalnız bu hareketle, haritasız gidilirse** yaklaşık 800 m sonunda ne kadar sapılıyor? Yolun yüzdesi olarak, ortanca:

| | Benzetim (77<!--=faz13_hareket.json#benzetim/tam/ucus--> uçuş) | Gerçek kareler (11<!--=faz13_hareket.json#gercek_kare/tam/ucus--> parça) |
|---|---|---|
| Algılayıcılar hatasız olsaydı | %0,0<!--=faz13_hareket.json#benzetim/hatasiz/ortanca*100--> | %1,7<!--=faz13_hareket.json#gercek_kare/hatasiz/ortanca*100--> |
| Pusula, yükseklik ve eğim hatasıyla | %2,6<!--=faz13_hareket.json#benzetim/tam/ortanca*100--> | %4,7<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100--> |

Algılayıcı hataları iki sütunda da yapay eklendi. Hedef en çok %3'tü. Benzetimde tuttu, **gerçek karelerde tutmadı**. Benzetim iyimser, çünkü art arda iki kare aynı mozaikten kesiliyor.

**Haritayla birlikte**, filtrenin bilmediği bozulmalarla (152<!--=faz13_hareket_2.json#benzetim/tam/ucus--> yeni uçuş, eski harita, önce değişmemiş sonra değişmiş yerler):

| Hareketin kaynağı | 25 m içinde kalan kare | Emin olup yanıldığı kare |
|---|---|---|
| Yapay, gürültüsü bilinen (önceki bölümlerdeki) | %94,8<!--=faz13_hareket_2.json#filtre/taban/roller/kontrol/basari/deger*100--> / %91,4<!--=faz13_hareket_2.json#filtre/taban/roller/degismis/basari/deger*100--> | %0,1<!--=faz13_hareket_2.json#filtre/taban/roller/kontrol/emin_ama_yanlis/deger*100--> / %1,1<!--=faz13_hareket_2.json#filtre/taban/roller/degismis/emin_ama_yanlis/deger*100--> |
| Görüntü | %92,8<!--=faz13_hareket_2.json#filtre/G1/roller/kontrol/basari/deger*100--> / %90,8<!--=faz13_hareket_2.json#filtre/G1/roller/degismis/basari/deger*100--> | %1,1<!--=faz13_hareket_2.json#filtre/G1/roller/kontrol/emin_ama_yanlis/deger*100--> / %1,2<!--=faz13_hareket_2.json#filtre/G1/roller/degismis/emin_ama_yanlis/deger*100--> |
| Görüntü, algılayıcı hataları iki kat | %88,7<!--=faz13_hareket_2.json#filtre/G2/roller/kontrol/basari/deger*100--> / %84,0<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/basari/deger*100--> | %4,4<!--=faz13_hareket_2.json#filtre/G2/roller/kontrol/emin_ama_yanlis/deger*100--> / %4,6<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100--> |
| Görüntü, kamera 6 saniye kesik | %90,2<!--=faz13_hareket_2.json#filtre/G3/roller/kontrol/basari/deger*100--> / %88,6<!--=faz13_hareket_2.json#filtre/G3/roller/degismis/basari/deger*100--> | %1,4<!--=faz13_hareket_2.json#filtre/G3/roller/kontrol/emin_ama_yanlis/deger*100--> / %1,2<!--=faz13_hareket_2.json#filtre/G3/roller/degismis/emin_ama_yanlis/deger*100--> |
| Görüntü, kamera 6 saniye kesik, o sırada 6 m/s rüzgâr | %86,7<!--=faz13_hareket_2.json#filtre/G4/roller/kontrol/basari/deger*100--> / %85,2<!--=faz13_hareket_2.json#filtre/G4/roller/degismis/basari/deger*100--> | %2,9<!--=faz13_hareket_2.json#filtre/G4/roller/kontrol/emin_ama_yanlis/deger*100--> / %2,5<!--=faz13_hareket_2.json#filtre/G4/roller/degismis/emin_ama_yanlis/deger*100--> |
| Yapay, ölçülemeyen 10 saniyelik rüzgâr | %43,5<!--=faz13_hareket_2.json#filtre/E2/roller/kontrol/basari/deger*100--> / %52,6<!--=faz13_hareket_2.json#filtre/E2/roller/degismis/basari/deger*100--> | %46,2<!--=faz13_hareket_2.json#filtre/E2/roller/kontrol/emin_ama_yanlis/deger*100--> / %35,5<!--=faz13_hareket_2.json#filtre/E2/roller/degismis/emin_ama_yanlis/deger*100--> |

- Hedef, görüntüyle ölçülen dört satırda başarının ilk satıra göre en çok 10 puan düşmesi ve emin olup yanıldığı karenin %5'i geçmemesiydi. **İlk ölçümde dördün üçü tutmadı.** Hata iki katına
  çıkınca filtre, değişmemiş yerlerde karelerin %20,5<!--=faz13_hareket.json#filtre/G2/roller/kontrol/emin_ama_yanlis/deger*100-->'inde, değişmiş yerlerde %14,9<!--=faz13_hareket.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100-->'unda emin olup yanıldı, çünkü hareketin ne kadar belirsiz olduğunu bilmiyordu.
- Düzeltmede iki şey değişti: hareketin her adımdaki belirsizliği filtreye verildi ve filtrenin varsaydığı pusula ve yükseklik hatası, benzetimdeki algılayıcınınkine çıkarıldı (2° ve %2 yerine 4° ve %3).
  Bu ayar, ilk uçuşlarda denenen beş aday arasından seçildi, sonra yeni uçuşlarda bir kez sınandı ve dört satır da tuttu. Eski ayar aynı uçuşlarda iki satırda kalıyor: iki kat hata ve rüzgârlı kesinti.
- **Bedeli:** filtre daha sık "emin değilim" diyor. Kesintide emin olduğu kare değişmemiş yerlerde %91,4<!--=faz13_hareket_2.json#onceki_ayar/G3/roller/kontrol/emin/deger*100-->'ten %79,2<!--=faz13_hareket_2.json#filtre/G3/roller/kontrol/emin/deger*100-->'ye indi.
- **Pay dar.** Hata iki katken %95 aralıkları iki sınırı da aşıyor: emin olup yanıldığı kare %8,3<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/emin_ama_yanlis/ust*100-->'e, başarı farkı -12,1<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/basari_farki/alt*100--> puana uzanıyor. Uçuşlar yeni, yerler aynı.
- **Gerçekte daha zor olabilir.** Harita araması filtrenin bulduğu yerin değil, önceden kaydedilmiş bir tahminin çevresinde yapıldı. Filtre çok saparsa gerçekte arama da doğru yeri kaçırırdı.
- **Pusula hatası büyük ölçüde düzeliyor.** Pusulada 5° sabit hata varken, harita kesildikten sonraki 500 metrede eklenen sapma, düzeltmesiz 44,8<!--=faz20_pusula.json#pusula/sabit/5.0/duzeltmesiz/ek_sapma--> m yerine 16,6<!--=faz20_pusula.json#pusula/sabit/5.0/bugunku/ek_sapma--> m
  (152 uçuş, yapay hareket): filtre hatayı haritayla eşleştiği sırada öğreniyor. Yönü görüntüden ayrıca ölçmek yeterince kazandırmadı, eklenmedi ([ADR 0020](docs/adr/0020-pusula-ve-arazi.md)).
- **Haritasız 1 km uçuşu bozmadı.** 3 km'lik benzetimde harita 1 km boyunca hiç yokken geliştirme yerlerindeki uçuşların 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus-->'i, yeni bölgelerdekilerin 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus-->'ü
  sonunda 25 m içinde. 200 m yanlış başlayınca 19<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200/ucus--> ve 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200/ucus-->. Buna karşılık "bu bölgede harita tutmuyor" uyarısı kabul edilmedi: kilitlenen kural yeni bölgelerde haritasız
  yolların %45,0<!--=faz18_uzun_ucus.json#yeni/uyari/yakalama/oran/deger*100-->'ini yakaladı, hedef en az %80'di ([ADR 0021](docs/adr/0021-uzun-ve-zor-ucus.md)).
- **Son satır çözülmedi.** Rüzgârın aracı sürüklediğini ölçemeyen bir hareket kaynağıyla filtre yanlış yerden emin oluyor.

6. bölümdeki gerçek kareler bu ayarla tek uçuş gibi oynatılınca, ilk 10 kareden sonra hepsi 25 m içinde kaldı (yalnız haritayla %95,2<!--=faz13_hareket_2.json#gercek_ucus/yalniz_harita_basari*100-->). Harita günceldi, pusula ve yükseklik hatası yapaydı,
kareler daha önce görülmüştü ve bu tek uçuştur; kanıt değil, gösterimdir. Ölçütler ve ayrıntı: [ADR 0016](docs/adr/0016-goruntuden-hareket.md).

### 8. GPS yanlışsa fark ediliyor mu?

Kesilen GPS görülür, **yavaşça kayan** GPS görülmez: konum normal biçimde gelmeye devam eder. Sistem yerini kameradan ayrıca bulduğu için ikisini karşılaştırıyor
ve "GPS ile harita uyuşmuyor" diyor. Hangisinin yanlış olduğunu söylemiyor, çünkü bunu bilemez. GPS, konum hesabına hiç girmiyor.

152<!--=faz15_uyari.json#gps/ucus--> yeni benzetim uçuşunda (16<!--=faz15_uyari.json#gps/yer--> yer, eski harita) GPS'e saniyede 0,5-2 m büyüyen bir kayma eklendi. Radyo sinyali üretilmedi.

| | Sonuç | Hedef |
|---|---|---|
| Kayma 25 m'ye varmadan uyarı, denetim etkinken | %97,6<!--=faz15_uyari.json#gps/ortalama/etkinken*100--> | en az %90 |
| Temiz uçuşta yanlış alarm | %2,5<!--=faz15_uyari.json#gps/yanlis_alarm/deger*100--> [0,0<!--=faz15_uyari.json#gps/yanlis_alarm/alt*100-->; 6,2<!--=faz15_uyari.json#gps/yanlis_alarm/ust*100-->] | en çok %5 |
| Denetimin etkin olduğu kayma | %83,2<!--=faz15_uyari.json#gps/ortalama/etkin_oran*100--> | en az %70 |

- Denetim, konumun kendisi çok belirsizken kapanıyor ve ekran bunu yazıyor. Kapalı olduğu anlar da sayılınca kayma hızına göre %86,2<!--=faz15_uyari.json#gps/hizlar/2.0/hepsi/deger*100--> ile %92,0<!--=faz15_uyari.json#gps/hizlar/0.5/hepsi/deger*100--> arası yakalanıyor.
- **C++ motorunun 60<!--=faz15_uyari.json#gps_motor/ucus--> kayıtlı uçuşunda yanlış alarm %6,3<!--=faz15_uyari.json#gps_motor/yanlis_alarm/deger*100-->, hedefin üstünde.** Çoğu, filtrenin yanlış yerden fazla emin olduğu tek bir yerden geliyor.
- Harita işe yaramaz olunca ekran ayrıca "haritasız yaklaşık şu kadar yol" diyor. Söylenen yol uçuşların %99,0<!--=faz15_uyari.json#kalan_yol/filtrenin_bildigi/uzun_degil/deger*100-->'unda gerçekte gidilebilenden uzun çıkmadı, ama pusulada filtrenin
  bilmediği 4° hata olunca bu %74,5<!--=faz15_uyari.json#kalan_yol/sabit_yon_4_derece/uzun_degil/deger*100-->'e düşüyor. Ayrıntı: [ADR 0018](docs/adr/0018-gps-uyarisi-ve-kalan-yol.md).

### 9. Ne harita ne GPS varken eve dönebilir mi?

Araç giderken gördüğü kareleri saklıyor, dönüşte onları tanıyıp yolunu düzeltiyor. Gerçek drone kareleriyle denendi: RescueNet, kasırga sonrası Mexico Beach, 7 uçuş,
45<!--=faz24_donus.json#olcum/temiz/donus--> gidiş-dönüş, ortanca 916<!--=faz24_donus.json#olcum/temiz/yol_ortanca_m--> m. Harita ve GPS kullanılmadı. Oranlar uçuşların ortalamasıdır.

| | 25 m içinde eve varan, izle | Yalnız hareketle | Ortanca hata, izle | Yalnız hareketle |
|---|---|---|---|---|
| Bütün kareler gelir | %94,6<!--=faz24_donus.json#olcum/temiz/iz/evde*100--> | %40,0<!--=faz24_donus.json#olcum/temiz/yalniz_hareket/evde*100--> | 6,1<!--=faz24_donus.json#olcum/temiz/iz/hata_ortanca_m--> m | 26,1<!--=faz24_donus.json#olcum/temiz/yalniz_hareket/hata_ortanca_m--> m |
| Dönüşte yaklaşık 180 m görüntü yok | %94,6<!--=faz24_donus.json#olcum/kesinti/iz/evde*100--> | %22,6<!--=faz24_donus.json#olcum/kesinti/yalniz_hareket/evde*100--> | 6,1<!--=faz24_donus.json#olcum/kesinti/iz/hata_ortanca_m--> m | 37,7<!--=faz24_donus.json#olcum/kesinti/yalniz_hareket/hata_ortanca_m--> m |

- Hedefler ölçümden önce yazıldı (%90, %80, hata yarıya inmeli, yanlış düzeltme en çok %1) ve tuttu. Kaçıran üç dönüşün üçü de aynı uçuştan.
- Uçuşlar tarama uçuşu: dönüş, gidişin yaklaşık 30 m yanındaki şeritten ve dakikalar sonra. Saatler sonraki ışıkta ve birkaç kilometrelik yolda denenmedi.
- Gerçek kareler bilgisayarda yeniden oynatıldı; pusula ve yükseklik hatası yapay. Motorda ve ekranda yok. Ayrıntı: [ADR 0026](docs/adr/0026-goruntuyle-donus.md).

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

- **Gerçek uçuş yok.** Kareler drone mozaiklerinden kesildi. Yer düz kabul edildi; titreşim, hareket bulanıklığı ve gerçek lens hatası yok. Gerçek kamera karesi yalnız bir uçuşta ve güncel haritayla denendi (6. bölüm).
- **Başlangıç bilgisi var sayılır.** Tek karede sistem bütün dünyada değil, gerçek yere en çok 200 m uzak bir tahminin çevresinde arar. Pusula
  (±10°), yükseklik (±%5) ve eğim (0,7°) ölçümleri gürültülü ama var kabul edilir.
- **En zor haritaların bir kısmı ana tablolarda yok.** 58<!--=faz2_referans.json#kapi/harita_sayisi--> haritanın 49<!--=faz2_referans.json#kapi/kullanilabilir_harita-->'u kullanıldı. Elenen dokuzdan altısında doğru konum güvenilir
  biçimde ölçülemedi, üçü de doğruluk sınamasını geçemedi. Dokuzun yedisi afet yerlerindendir, yani sonuçlar iyimserdir. Ölçülemeyenlerde 50 m sınırıyla karelerin %37,8<!--=faz3_degisim.json#olculemeyen/tum/basari/deger*100-->'i bulundu.
- **Afet örneği az.** Eski/güncel karşılaştırması beş yerden, onarım iki afet yerinden geliyor. Altı çiftin beşinde
  iki uçuşun arası 1-19 gün; birinde onaran uçuş ölçülenden bir gün sonra. Yalnız onarılan alanın içi ölçüldü.
- **Hata sınırı garanti değildir.** Yeni bir yerde beklenenden sık aşılabilir, referansın kendi hatasını kapsamaz. Hedef, bütün karelerin en çok
  %20'sinde aşılmasıydı ve tuttu (%14,6<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/10/asim*100-->). Yalnız cevap verilen karelerde ise %24,9<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/10/cevapli_asim*100--> aşıldı. En kötü yerde aşım %38,6<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/10/en_kotu_asim*100-->; sınır %40 idi ve denenen dört hesaplama yönteminden yalnız bu tuttu.
- **C++ motorunun güveni az karede ölçüldü.** Hata sınırı Python çıktısıyla ayarlandı. İkinci ölçümde motorun kabul ettiği 227<!--=faz6_motor_2.json#sekiz/guven/motor/kabul--> karenin 1<!--=faz6_motor_2.json#sekiz/guven/motor/yanlis-->'i yanlıştı;
  ilk ölçümde bir karede 317 m yanılıp cevabını kabul etmişti. Bellek de sınırın hemen altında (2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB, sınır 2048).
- **Hizalama denetimi ancak ikinci yöntemle tuttu.** Uydu haritası ile drone mozaiği arasında birkaç metrelik kayma var; doğru konumu bilmek için önce bu
  ölçülüyor. Denetim, haritayı bilerek kaydırıp kaymanın geri bulunup bulunmadığına bakıyor. İkinci yöntemde haritaların %93,1<!--=faz2_hizalama_ortak.json#kapi/gecen_oran*100-->'i geçti (hedef %90); aynı haritanın iki ayrı yarısından hesaplanan kaymaların uyuşması da
  istenince %84,5<!--=faz2_hizalama_ortak.json#kapi/gecen_ve_yarilari_uyusan_oran*100-->. İlk yöntem ölçülebilen haritalarda %84,6<!--=faz2_referans.json#kapi/dort_kaymada_da_gecen_oran_olculebilen*100-->, bütün haritalarda %75,9<!--=faz2_referans.json#kapi/dort_kaymada_da_gecen_oran_tum*100--> ile tutmamıştı. Bu sayfadaki konum
  sonuçları ilk yöntemin referansıyla hesaplandı ve değiştirilmedi.
- **Hedefi tutmayan ölçütler var.** Değişmemiş yerde tek kare başarısı (hedef %70) yalnız yavaş RoMa ile tuttu: %73,5<!--=faz3_tek_kare.json#kapi/basari_25/deger*100-->. Sistemin kullandığı ALIKED %55,9<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100-->'da kaldı.
  Güven ve onarım deneyleri bu hâldeki eşleştiriciyle yapıldı.
- **Hareket yalnız 7. bölümde görüntüden ölçülüyor.** Öteki uçuş sonuçlarında ve motorda gerçek yola gürültü eklenerek üretiliyor ve filtre bu gürültünün türünü önceden biliyor.
  7. bölümde de pusula, yükseklik ve eğim hataları gerçek değil, varsayımdır.
- **Neden ayrımı yapay bozulmuş görüntüyle sınandı.** Gerçek sis, duman ya da gece görüntüsü yok.
- **Ayarlar geliştirme bölgelerinde seçildi.** Türkiye verisi yalnız bir kez, en sonda ölçüldü.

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
