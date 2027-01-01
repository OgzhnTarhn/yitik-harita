# ADR 0023: Yerleşimli arama ve tek yer seçmeden uçuş

1 Ocak 2027. Görülmemiş verideki ölçümden **önce** yazıldı. Geliştirme sayıları bu dosyadadır; onlar sonuç değil, ayar seçimidir.

## Neden

Sistem bir karede önce haritada en benzer 5 yeri seçiyor, sonra yalnız bu 5 yerde ayrıntılı eşleştirme yapıyor. Geliştirme yerlerinde doğru yer bu 5 adayın
içinde yalnız karelerin üçte ikisinde bulunuyordu; aday listesinde yoksa gerisi boşa çalışıyor. Seçim, bütün kareyi tek bir sayı dizisine sıkıştırıp
karşılaştırıyor: karede **ne** olduğunu biliyor, **nerede** olduğunu bilmiyor. Karenin boş köşeleri de sayıyı bozuyor.

İkinci eksik: kare hiçbir adayda eşleşmezse uçuş o kareden hiçbir şey öğrenmiyor. Oysa "şu sokaklara benziyor, şunlara benzemiyor" bilgisi elde.

## Ne değişiyor

1. **Yerleşimli arama.** DINOv2 kareyi 16 × 16 hücreye böler ve her hücreye bir tanım verir. Harita da aynı boyda hücrelere (8 m) bölünür. Karenin hücreleri
   haritanın üstünde kaydırılır; her yerde hücre hücre benzerliğin ortalaması alınır. Boş hücre sayılmaz. En iyi 5 yer, arası en az 60 m, eşleştirmeye gider.
   Yer, 40 m içinde varsa uçuştan önce hazırlanmış en yakın harita parçasına yaslanır; motor böylece haritayı uçuşta yeniden işlemez. Yeni model ya da eğitim
   yok; aynı model, son katman yerine 10. katman.
2. **Bütün yerlerin kanıtı uçuşa girer.** Arama zaten her yere bir skor veriyor. Skor, 300 m çevrenin ortalamasından kaç yayılım yukarıda olduğuna çevrilir ve
   filtredeki her olası konumun ağırlığını değiştirir. Hiçbir yer sınırsız ceza almaz; benzerlik yanılırsa filtre geri dönebilir.
3. **Dört karelik görüş.** Uçuşta hem arama hem kanıt tek kareye değil, son dört kareye bakar. Kareler kuzeye çevrilir, arada ölçülen yol kadar kaydırılıp üst üste
   konur. Kareler birbirine eşlenmez, bu yüzden hesabı ucuzdur. Hareket ölçülemezse eski kareler bırakılır.
4. **Daha sağlam hareket.** Gerçek uçuşlarda sıra sonu dönüşlerinde 15-36 yanlış nokta hareket diye kabul ediliyordu. Artık en az 100 ortak nokta aranıyor;
   ölçülemeyen adımda belirsizlik geçen süreye göre büyüyor.

Güven modeli aynı kalır, yalnız yeni aramanın geliştirme sonuçlarıyla yeniden eğitilir.

## Ayarlar nasıl seçildi

Yalnız geliştirme yerlerinde (19 grup) ve iki keşif uçuşunda (ADR 0022). Katman 8-11, ham ya da sıkıştırılmış tanım, 1/4/8 karelik görüş, kanıtın eğimi, kayması ve ağırlığı
denendi. Seçilen: katman 10, ham tanım, 4 kare, eğim 2,5, kayma 4,5, taban 0,1, ağırlık 0,25. Sekiz karelik görüş dört kareden iyi çıkmadı.

| Geliştirmede | Bugünkü | Yeni |
|---|---|---|
| Doğru yer ilk 5 adayda, harita değişmemiş / değişmiş | %64 / %68 | %84 / %90 |
| Tek kare, harita değişmemiş / değişmiş (28 harita) | %67 / %65 | %74 / %70 |
| Tek kare, güvenip yanılma | %0,3 / %0,6 | %0,4 / %1,0 |
| Uçuş, harita değişmemiş / değişmiş yerler (benzetim, 26 uçuş) | %92 / %83 | %99 / %98 |
| Gerçek keşif uçuşları, kasırga öncesi harita | %34 ve %0 | %92 ve %52 |

Uçuş satırlarında aday yerler eski aramadan, yalnız hareket, kanıt ve dört karelik görüş yeniden geliyor; "bugünkü" sütununda da hareket yenidir. Emin olup yanıldığı kare
benzetimde en çok %0,7. İkinci keşif uçuşunda %5: bazı batı yönlü sıralarda benzer sokak düzeni 40 m yanı gösteriyor. Buna göre ayar yapılmadı.

## Ölçüm

Ayarlarda hiç kullanılmamış yerlerde, **bir kez**, bugünkü sistemle yan yana:

1. **Tek kare, 21 yer:** ADR 0017'deki 16 uydu penceresi (afetten önceki ya da eski tarihli harita; kareler aynı) ve ADR 0019'da açılan beş yeni bölge.
2. **Uçuş, beş yeni bölge:** bölge başına en çok üç benzetim uçuşu, hareket görüntüden ölçülür, 8 tohum.
3. **Gerçek uçuş:** ADR 0022'deki yedi ölçüm uçuşu, o dosyadaki ölçütle.
4. **Motor:** C++ motoruna geçirilirse süre, bellek ve kapalı döngü.

| | Ölçüt |
|---|---|
| Tek kare başarısı | En az 5 puan artar ve %95 aralığının altı sıfırın üstünde |
| Tek kare, güvenip yanılma | En çok 1 puan artar |
| Yeni bölgelerde uçuş | Başarı bugünkünden en çok 1 puan düşük; emin olup yanıldığı kare en çok %5 |
| Motor | Kare süresi p95 en çok 500 ms, bellek en çok 2048 MB; 60 kapalı döngü uçuşunda varış bugünkünden az değil, yanlış varış 0 |

İlk üçü tutarsa motora geçer. Her yer eşit ağırlıktadır; aralık yerler yeniden çekilerek bulunur.

**Beklenti.** Tek karede 5-12 puan artış. Yeni bölgelerin ikisinde (Haiti, Marikina) bugünkü sistem karelerin yarısından azını buluyor; asıl fark orada beklenir.

## Sınırları

- 16 uydu penceresinde kare de uydudan; drone karesi değil.
- Kanıt, aracın yön ve yüksekliğini aşağı yukarı bildiğini varsayar (pusula ±10°).
- Aynı düzende tekrar eden sokaklarda skor da yanılır; ağırlık bu yüzden düşük.

## Sonuç, 1 Ocak 2027

**Dört ölçütün üçü tuttu, ilki tutmadı. Yeni arama varsayılan olmadı.** Sayılar: `results/faz17_yerlesim.json`.

| 21 yer, tek kare | Bugünkü | Yeni | Ölçüt | |
|---|---|---|---|---|
| 25 m içinde bulunan | %82,4<!--=faz17_yerlesim.json#tek_kare/bugunku/basari/deger*100--> | %86,5<!--=faz17_yerlesim.json#tek_kare/yeni/basari/deger*100--> | artış 4,1<!--=faz17_yerlesim.json#tek_kare/fark/basari/deger*100--> puan [2,5<!--=faz17_yerlesim.json#tek_kare/fark/basari/alt*100-->; 5,9<!--=faz17_yerlesim.json#tek_kare/fark/basari/ust*100-->], en az 5 | **tutmadı** |
| Güvenip yanıldığı | %0,6<!--=faz17_yerlesim.json#tek_kare/bugunku/yanlis_guven/deger*100--> | %0,6<!--=faz17_yerlesim.json#tek_kare/yeni/yanlis_guven/deger*100--> | en çok 1 puan artış | tuttu |

| 5 yeni bölge, 15 benzetim uçuşu | Bugünkü | Yeni | Ölçüt | |
|---|---|---|---|---|
| 25 m içinde | %78,8<!--=faz17_yerlesim.json#ucus/bugunku/basari/deger*100--> | %93,8<!--=faz17_yerlesim.json#ucus/yeni/basari/deger*100--> | en çok 1 puan düşük | tuttu |
| Emin olup yanıldığı | %3,5<!--=faz17_yerlesim.json#ucus/bugunku/emin_ama_yanlis/deger*100--> | %1,5<!--=faz17_yerlesim.json#ucus/yeni/emin_ama_yanlis/deger*100--> | en çok %5 | tuttu |

Artış gerçek (aralığın altı sıfırın üstünde) ama ölçümden önce yazılan 5 puanın altında. Sınır sonradan değiştirilmedi.

**Neden az arttı?** Arama işini yaptı: doğru yer ilk 5 adayda %70,9<!--=faz17_yerlesim.json#neden/adayda/bugunku*100--> yerine %94,5<!--=faz17_yerlesim.json#neden/adayda/yeni*100--> oranında. Başarı aynı ölçüde artmadı, çünkü:

- 21 yerin 12<!--=faz17_yerlesim.json#neden/tavanda_yer-->'sinde bugünkü sistem zaten %95 ve üstündeydi; orada artış 1,9<!--=faz17_yerlesim.json#neden/tavanda_fark*100--> puan, kalan 9<!--=faz17_yerlesim.json#neden/oteki_yer--> yerde 7,0<!--=faz17_yerlesim.json#neden/oteki_fark*100--> puan. Kolay
  yerlerde 60 m'den uzaktaki bir aday da yetiyordu: parçanın bir ucu doğru yeri görüyor ve eşleşme kuruluyordu.
- En zor yerlerde darboğaz ikinci adıma kaydı. Marikina'da doğru yer karelerin %95<!--=faz17_yerlesim.json#neden/adayda_yerler/yeni/ph-marikina*100-->'inde adayda, konum yalnız %18<!--=faz17_yerlesim.json#tek_kare/yerler/ph-marikina/yeni*100-->'inde bulunuyor;
  Haiti'de %78<!--=faz17_yerlesim.json#neden/adayda_yerler/yeni/ht-canan*100--> ve %10<!--=faz17_yerlesim.json#tek_kare/yerler/ht-canan/yeni*100-->. Orada nokta nokta eşleştirme tutmuyor.

**Düzeltme turu yapılmadı.** Kalan kayıp aramada değil eşleştirmede; eşleştiriciyi değiştirmek ayrı ve büyük bir iş (RoMa kare başına yaklaşık 5 saniye, ADR 0007). Aynı 21 yerde ikinci
kez ölçmek de artık görülmemiş veri olmazdı.

**Ne kaldı.** C++ motorunda kod duruyor ve yalnız harita klasöründe hücre tanımları varsa açılıyor; yayındaki haritalarda yok. Motorun hız, bellek ve 60 uçuşluk ölçümü bu yüzden
yapılmadı. Uçuştaki artış 15 uçuşta ölçüldü ve çoğu tek yerden (Haiti) geliyor; aralığın altı 0,0<!--=faz17_yerlesim.json#ucus/fark/alt*100-->. Gerçek drone kareleriyle sonucu ADR 0022'de.
