# Yol haritası: eksikler ve sıradaki fazlar

30 Aralık 2026. Önce kaybın nerede olduğu ölçüldü, fazlar ona göre sıralandı. Ölçümler yalnız geliştirme verisinde yapıldı; Türkiye
verisi kullanılmadı.

> **31 Aralık 2026 güncellemesi.** Faz 9 olumsuz bitti: filtre yanlış yere toplanırsa hâlâ kendi kendine dönemiyor. Bu yüzden sıra değişti (bölüm 6)
> ve Faz 10 artık Faz 9'un başarısına dayanmıyor.

> **Bunlar keşif ölçümü, kabul ölçümü değil.** Seçenekler aynı veride denendi. Seçilen her ayar, ölçütü önceden yazılıp yeni
> uçuşlarda yeniden sınanmalı. Kaynak: `scripts/yol_haritasi_teshis.py`, `results/yol_haritasi.json`.

## 1. Kayıp nerede?

Değişmemiş yerler, eski harita, tek kare. Her satırın toplamı %100.

| Eşleştirici | Bulundu | Doğru yer hiç aday olmadı | Adaydı, eşleşmedi | Yanlış aday seçildi |
|---|---|---|---|---|
| ALIKED (sistemin kullandığı) | %55,9<!--=yol_haritasi.json#kayip/aliked-lightglue/kontrol/basari*100--> | %28,9<!--=yol_haritasi.json#kayip/aliked-lightglue/kontrol/arama*100--> | %14,9<!--=yol_haritasi.json#kayip/aliked-lightglue/kontrol/esleme*100--> | %0,2<!--=yol_haritasi.json#kayip/aliked-lightglue/kontrol/secim*100--> |
| LoFTR | %64,0<!--=yol_haritasi.json#kayip/loftr/kontrol/basari*100--> | %25,3<!--=yol_haritasi.json#kayip/loftr/kontrol/arama*100--> | %6,0<!--=yol_haritasi.json#kayip/loftr/kontrol/esleme*100--> | %4,7<!--=yol_haritasi.json#kayip/loftr/kontrol/secim*100--> |
| RoMa | %73,5<!--=yol_haritasi.json#kayip/roma/kontrol/basari*100--> | %20,0<!--=yol_haritasi.json#kayip/roma/kontrol/arama*100--> | %4,7<!--=yol_haritasi.json#kayip/roma/kontrol/esleme*100--> | %1,9<!--=yol_haritasi.json#kayip/roma/kontrol/secim*100--> |

**En büyük kayıp arama.** Güçlü eşleştirici uzaktaki adaydan da eşleşebildiği için bu kaybı biraz azaltıyor, ama RoMa'da bile en
büyük kalem o. ALIKED'de yanlış aday seçimi neredeyse hiç sorun değil.

Yerler arasında fark da çok büyük: ALIKED en zor yerde karelerin %8,3<!--=yol_haritasi.json#kayip/yer_arasi/en_dusuk*100-->, en kolay yerde %90,8<!--=yol_haritasi.json#kayip/yer_arasi/en_yuksek*100--> kadarını buluyor.

**Aramanın çaresi.** Doğru yerin aday listesine girdiği kare (7<!--=yol_haritasi.json#arama/kontrol/grup--> değişmemiş, 7<!--=yol_haritasi.json#arama/degismis/grup--> değişmiş yer):

| Ayar | Değişmemiş | Değişmiş |
|---|---|---|
| 5 aday, 300 m (şimdiki) | %67,1<!--=yol_haritasi.json#arama/kontrol/k5*100--> | %65,0<!--=yol_haritasi.json#arama/degismis/k5*100--> |
| 10 aday | %78,6<!--=yol_haritasi.json#arama/kontrol/k10*100--> | %80,0<!--=yol_haritasi.json#arama/degismis/k10*100--> |
| 20 aday | %85,0<!--=yol_haritasi.json#arama/kontrol/k20*100--> | %92,9<!--=yol_haritasi.json#arama/degismis/k20*100--> |
| 5 aday, 100 m (ilk konum hatası dörtte bire indirilmiş) | %100,0<!--=yol_haritasi.json#arama/kontrol/k5_yakin*100--> | %99,3<!--=yol_haritasi.json#arama/degismis/k5_yakin*100--> |

Son satır şaşırtıcı değil: alan küçülünce beş aday onu zaten kaplıyor. Önemli olan şu: motor aramayı
filtrenin konumuna ortalıyor, ama filtre ne kadar emin olursa olsun her karede aynı 300 metreyi ve beş adayı kullanıyor.

## 2. Uçuş filtresi neden yanlış yerden emin oluyor?

Yanlış güven yaygın değil. 77 uçuşun beşinde görülüyor ve yarısından fazlası tek
uçuştan (`np-kharipati`, 2 numara) geliyor. Filtre yanlış yere toplanınca oradan çıkamıyor. Kodda bunun için bir kurtarma yolu var (parçacıkların küçük bir payını yeni adaylara dağıtmak), ama
**kapalı** duruyor (`rastgele_oran = 0`, hem Python hem C++).

| Seçenek | 25 m içinde | Emin | Emin ama yanlış |
|---|---|---|---|
| Şimdiki, değişmemiş | %92,3<!--=yol_haritasi.json#filtre/simdiki/kontrol/basari*100--> | %92,5<!--=yol_haritasi.json#filtre/simdiki/kontrol/emin*100--> | %4,2<!--=yol_haritasi.json#filtre/simdiki/kontrol/emin_ama_yanlis*100--> |
| Kurtarma %2, değişmemiş | %89,1<!--=yol_haritasi.json#filtre/kurtarma_2/kontrol/basari*100--> | %76,3<!--=yol_haritasi.json#filtre/kurtarma_2/kontrol/emin*100--> | %0,1<!--=yol_haritasi.json#filtre/kurtarma_2/kontrol/emin_ama_yanlis*100--> |
| Yumuşatma, değişmemiş | %88,4<!--=yol_haritasi.json#filtre/yumusatma/kontrol/basari*100--> | %88,3<!--=yol_haritasi.json#filtre/yumusatma/kontrol/emin*100--> | %1,1<!--=yol_haritasi.json#filtre/yumusatma/kontrol/emin_ama_yanlis*100--> |
| Şimdiki, değişmiş | %85,3<!--=yol_haritasi.json#filtre/simdiki/degismis/basari*100--> | %84,1<!--=yol_haritasi.json#filtre/simdiki/degismis/emin*100--> | %1,6<!--=yol_haritasi.json#filtre/simdiki/degismis/emin_ama_yanlis*100--> |
| Kurtarma %2, değişmiş | %88,3<!--=yol_haritasi.json#filtre/kurtarma_2/degismis/basari*100--> | %77,2<!--=yol_haritasi.json#filtre/kurtarma_2/degismis/emin*100--> | %0,1<!--=yol_haritasi.json#filtre/kurtarma_2/degismis/emin_ama_yanlis*100--> |
| Yumuşatma, değişmiş | %87,5<!--=yol_haritasi.json#filtre/yumusatma/degismis/basari*100--> | %85,5<!--=yol_haritasi.json#filtre/yumusatma/degismis/emin*100--> | %0,8<!--=yol_haritasi.json#filtre/yumusatma/degismis/emin_ama_yanlis*100--> |

Kurtarmanın bedeli var: sistem daha seyrek "eminim" diyor ve değişmemiş yerlerde biraz daha az kare buluyor. Şimdiki ayarın sayısı
README'deki tek tohumluk sayıdan biraz farklı, çünkü burada üç tohumun ortalaması alındı.

## 3. Eksikler

| # | Eksik | Neden önemli | Faz |
|---|---|---|---|
| 1 | Filtre yanlış yerden kendini kurtaramıyor | Projenin ana iddiası "yanıldığını bilmek" | 9 denendi, çözülmedi |
| 2 | Arama alanı ve aday sayısı, filtrenin ne kadar emin olduğuna göre değişmiyor | En büyük kayıp ve boşa harcanan süre | 10 |
| 3 | Motor hız ve eşlik kapısını geçmedi; kendi yanlış güveni ölçülmedi | C++ parçası tek başına savunulamıyor | 11, kapandı (ADR 0014) |
| 4 | Gerçek kamera karesiyle hiç denenmedi | Mülakatta ilk gelecek soru | 12, bir uçuşta denendi (ADR 0015); uydu haritası ve alçak uçuşla değil |
| 5 | Kareler arası hareket görüntüden ölçülmüyor, gürültülü sayı olarak üretiliyor | "Kamerayla uçuyor" iddiası yarım kalıyor | Python'da yapıldı (ADR 0016); motorda yok |
| 6 | Uçmadan önce haritanın nerede işe yaramayacağı bilinmiyor | Yerler arası fark çok büyük | 13 |
| 7 | Uçuş yazılımına bağlanmıyor | Sistem yalnız kendi benzetiminde çalışıyor | 14 |
| 8 | Kullanıcı kendi bölgesini yükleyemiyor | Demo hazır paketle sınırlı | 15 |
| 9 | Arayüz akışlarının ve demo imajının CI denetimi yok | Bozulma elle fark ediliyor | 15 |
| 10 | Onarımın değişime özgü yararı gösterilemedi | Çift sayısı az | Beklesin |

## 4. Önerilen fazlar

Ölçütler yukarıdaki keşif sonuçları görülerek yazıldı; bu yüzden sınama yeni veride yapılır. Faz başlarken ADR'ye taşınır, sonuç görüldükten sonra gevşetilmez.

**Faz 9: Kendini kurtaran filtre (küçük iş). Yapıldı, sonuç olumsuz (ADR 0012).** Kurtarma payı Python ve C++'ta açılır; seçim yeni tohumlu yörüngelerde sınanır.
Ölçüt: emin ama yanlış kare iki rolde de en çok %1, 25 m içindeki kare en çok 4 puan düşer, C++ ile Python aynı sonucu verir.
Risk: karar az sayıda kötü uçuşa dayanıyor; bu yüzden yeni uçuş şart.

**Faz 10: Belirsizliğe göre arama (orta iş).** Filtre dağınıkken geniş alan ve 20 aday, toplanınca dar alan ve az aday. Haritadan destek
kesilirse alan yeniden genişler. Ölçüt: uçuşta doğru yerin adaylarda olma oranı en az %95, kare başına eşleştirme sayısı artmaz,
emin ama yanlış kare artmaz. Risk: yanlış yere toplanan filtre dar alanda kendini doğrulayabilir. Faz 9 bunu çözemediği için alan daraltılmaz;
yalnız aday sayısı artırılır ve filtre dağınıkken alan genişletilir.

**Faz 11: Motor kapısını yeniden dene (orta iş).** Harita özellikleri uçuştan önce hesaplanır, süre parça parça ölçülür, 2 m'den çok
ayrılan karelerin nedeni bulunur, motorun kendi yanlış güveni ölçülür. Ölçüt aynı kalır: p95 en çok 500 ms, 2 m üstü ayrılan kare en
çok %5. Art arda karelerde önbellek kısmen işe yaradığında süre düşüyor, ama parça süreleri henüz ölçülmedi; hedefe ulaşılacağı belli değil.

**Faz 12: Gerçek kare (büyük iş).** Önce VPAIR örnek paketi (CC BY 4.0, 200 gerçek kare ve konumları, 861 MB). Uçak 300 metreden
yüksekte, yani sistemin ayarlandığı yükseklikten farklı; sonuç buna göre okunur. Aynı fazda kareler arası hareket görüntüden ölçülür ve
üretilen gürültünün yerine geçer. Ölçüt: önce ayar değiştirmeden bir kez ölç ve sonucu ne çıkarsa çıksın yaz.

**Faz 13: Uçuş öncesi harita sağlığı (orta iş).** Eldeki uydu haritasından "burada konum bulunur / bulunmaz" haritası çıkar ve rota
önerir. Ölçüt: hiç görmediği yerde, kare başarısını yalnız haritaya bakarak tahminde AUC en az 0,70. Tutmazsa ürün özelliği yapılmaz.

**Faz 14: Uçuş yazılımına bağlan (büyük iş).** ArduPilot ya da PX4 benzetimine MAVLink ile konum ve belirsizlik gönderilir, uydu konumu
uçuşta kesilir. Ayrı süreç olarak konuşur. Ölçüt: 20 uçuşun en az 18'i hedefe varır; belirsizlik büyüyünce araç bekler.

**Faz 15: Kullanılabilir demo (orta iş).** Kendi uydu haritanı ve drone mozaiğini yükleyip aynı ölçümü alma, uçuş sonu raporu
indirme, tarayıcı testleri ve demo imajının CI'da kurulması. Ölçüt: yeni bir bölge, kod değiştirmeden tek komutla açılır.

## 5. Şimdilik yapma

- **RoMa'yı motora koymak.** Kare başına yaklaşık beş saniye sürüyor ve en büyük kaybı, yani aramayı yalnız biraz azaltıyor.
- **Kendi eşleştiricini eğitmek.** Aynı nedenle; ayrıca 19 grup eğitim ve sınama için az.
- **Onarımı büyütmek.** Önce kazancın değişimden geldiğini gösterecek kadar yeni uçuş çifti gerekir.
- **Jetson.** Cihaz satın almak gerekir. Faz 11 bitmeden ölçmenin anlamı da yok.

## 6. Sıra

1. **Faz 11, motor ölçümü.** Bitti: kapı ikinci ölçümde tuttu (ADR 0014).
2. **Faz 12.** Gerçek kamera karesi bir kez ölçüldü (ADR 0015). Hareket görüntüden ölçüldü (ADR 0016): filtre ölçütü ikinci ölçümde tuttu, gerçek karelerde yalnız hareketle sapma hedefi tutmadı. Kapalı döngü ve motor hâlâ yapay harekete dayanıyor.
3. **Afetin etkisini haritanın yaşından ayırmak.** Şu an kazancın çoğu, eski haritası kasırgadan üç yıl önce çekilmiş Jamaika'dan geliyor.
4. **Faz 10, arama.** En büyük kayıp burada; alan daraltılmadan yapılır.
5. **Uzun ve zor uçuşlar**, sonra Faz 14.

13 ve 15 bunlardan sonra gelir; 13 ölçütü tutmazsa bırakılır. Zaman azsa ilk üçü yeter.
