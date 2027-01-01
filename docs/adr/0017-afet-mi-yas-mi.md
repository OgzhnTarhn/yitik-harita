# ADR 0017: Kazanç afetten mi, haritanın yaşından mı?

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

README'deki en büyük fark Jamaika'dan geliyor: eski harita Ekim 2022, kasırga Ekim 2025. Harita üç yıl yaşlı olduğu için kaybın ne kadarı
kasırgadan, ne kadarı üç yıllık olağan değişimden geliyor, bilinmiyor.

Elimizdeki drone bölgeleri bunu ayıramıyor. Açık uydu kataloğu tarandı:

- Jamaika'daki drone bölgelerinin hiçbirinde kasırgadan hemen önceki görüntü yok; yalnız Kingston'da var (20 Ekim 2025) ve orada drone uçuşu yok.
- Canoas (harita selden 3 ay önce) ve Fort Myers (8 ay önce) afeti yaştan iyi ayırıyor, ama iki yer. Orada eski haritanın zararı görülmemişti.

## Nasıl ayrılır

Tarihleri seçebilmek için kareler bu kez **uydu görüntüsünden** kesilir. Sistem, kare üretimi ve 25 m sınırı öteki deneylerdekiyle aynıdır. Pencereler ve
tarihler `configs/afet_yas.json` içinde; eşleştirme sonucu görülmeden, yalnız görüntüye bakılarak seçildi.

**Afet etkisi: kısa aralık.** Harita afetten en çok dokuz ay önce çekilmiş (sayılan dört yerin üçünde en çok 100 gün); bu sürede yaşlanma küçük
kalır. Her olayda iki mahalle var: hasarı gözle açıkça görülen ve aynı görüntülerde birkaç kilometre ötede sağlam kalan. Her mahallede afet sonrası kareler iki haritada aranır: afetten hemen önceki ve aynı
günlerde çekilmiş başka bir afet sonrası görüntü.

> afet etkisi = (yakın harita − önceki harita), hasarlı mahallede, eksi aynı fark sağlam mahallede

Sağlam mahalle çıkarıldığı için ışık, mevsim ve bakış açısı farkı da büyük ölçüde çıkar.

| Olay | Önceki harita | Kareler | Yakın harita |
|---|---|---|---|
| Altadena, ABD: yangın, 7 Ocak 2025 | 1 Ocak 2025 | 14 Ocak 2025 | 15 Ocak 2025 |
| Paiporta, İspanya: sel, 29 Ekim 2024 | 26 Ekim 2024 | 9 Kasım 2024 | 10 Kasım 2024 |
| Porto Alegre, Brezilya: su baskını, Mayıs 2024 | 2 Şubat 2024 | 7 Mayıs 2024 | 9 Mayıs 2024 |
| Fort Myers Beach, ABD: kasırga Ian, 28 Eylül 2022 | 21 Ocak 2022 | 3 Ekim 2022 | 30 Eylül 2022 |
| *Derna, Libya: baraj seli, 10 Eylül 2023* | 1 Temmuz 2023 | 13 Eylül 2023 | yok; karelerin kendi görüntüsü |
| *Mandalay, Myanmar: deprem, 28 Mart 2025* | 23 Mart 2025 | 3 Nisan 2025 | 31 Mart 2025 |

İlk dördü sayılır. Eğik yazılan ikisi yalnız yanında gösterilir: Derna'da ikinci bir afet sonrası görüntü yok, Mandalay'da havadan görünen değişim çok az.

**Yaş etkisi: afetsiz yıllar.** Arada büyük afet yaşamamış dört şehirde kareler, en çok 100 gün uzaktaki haritada ve 1,9-4,2 yıl uzaktaki haritada
aranır. İki haritanın yılın hangi günü çekildiği en çok 65 gün ayrılır; yoksa yaş ile mevsim karışırdı.

| Şehir | Kareler | Yakın harita | Uzak harita (karara giren) | Fark | Öteki haritalar |
|---|---|---|---|---|---|
| Marakeş, Fas | 28 Ağustos 2023 | 6 Ağustos 2023 | 21 Temmuz 2019 | 4,1 yıl | 2022, 2021 |
| Taroudant, Fas | 17 Temmuz 2018 | 29 Temmuz 2018 | 20 Eylül 2022 | 4,2 yıl | yok |
| Kingston, Jamaika | 20 Ekim 2025 | 31 Ekim 2025 | 15 Ekim 2023 | 2,0 yıl | yok |
| Tampa, ABD | 6 Şubat 2024 | 1 Şubat 2024 | 13 Mart 2022 | 1,9 yıl | yok |

Taroudant'ta harita kareden daha yeni; aradaki değişim aynı büyüklükte olduğu için fark etmez. Kingston'ın yakın haritası Melissa kasırgasından üç gün
sonra çekildi; şehirde gözle görülen hasar yok, varsa yaş etkisini küçültür.

Her pencere 1 km × 1 km, 80 kare.

**Kayma.** İki uydu görüntüsü birbirine göre birkaç metre kayık olabilir. Kayma, drone bölgelerindeki araçla (eşleştirici kullanmadan) ölçülür ve doğru yer
buna göre düzeltilir. Ölçülemezse sıfır alınır ve sonuçta belirtilir.

**Aralıklar.** Komşu kareler aynı yeri gördüğü için tek tek değil, 250 m'lik bloklar hâlinde yeniden örneklenir.

**Eksik veri.** Görüntü pencerenin %99'unu kaplamıyorsa ya da 80 kare çıkmıyorsa ölçüm durur; eksik görüntü başarısızlık gibi sayılmaz.

## Ölçüt

- Bir yerde etki **görüldü** sayılır: fark en az 10 puan ve %95 aralığının alt ucu sıfırın üstünde.
- **Afetin payı var** denir: sayılan dört yerin en az üçünde görülürse.
- **Yaşın payı var** denir: dört şehrin en az üçünde görülürse.
- İkisi de tutmazsa "ayrılamadı" yazılır. Ölçüm bir kez yapılır; yer, tarih ve sınır sonradan değişmez.

## Ölçümden önce değişenler

İlk taslak ölçümden önce başka bir modele (Gemini) okutuldu ve altı kusur bulundu; hepsi sonuç görülmeden düzeltildi: kaymanın hesaba katılmaması,
Derna'nın sayılması, yaş haritalarının başka mevsimden olması, eksik görüntünün başarısızlık sayılması, aynı gün çekilen iki görüntünün karışması ve
komşu karelerin bağımsız sayılması.

İlk çalıştırma hiçbir kare üretmeden durdu: gölgedeki tek tük simsiyah pikseller "görüntü yok" sayılmıştı. 9 metrekareden küçük siyah lekeler artık dolu
sayılıyor. Bu da hiçbir eşleşme sonucu görülmeden düzeltildi.

## Yanında yapılacak keşif

Bunlardan iddia çıkarılmaz, yalnız açıklama aranır:

1. Eldeki drone ölçümlerinde başarının harita yaşı, değişen alan, mevsim farkı ve keskinlikle ilişkisi.
2. Jamaika'da aynı eski haritada, az değişen ve çok değişen yerlerdeki kareler.
3. Canoas'ta afet sonrası haritanın neden daha kötü olduğu: haritada az ve çok su görünen yerlerdeki kareler.

## Sınırları

- Kare de harita da uydudan. Drone karesinin getirdiği görünüm farkı yok; sonuç oranları drone için geçerli değil, yalnız iki etkinin karşılaştırması anlamlı.
- Ağır hasarlı yerler bilerek seçildi. Çıkan sayı "hasar gözle görülüyorsa" ne olduğudur, ortalama bir afetin etkisi değildir.
- Afet türleri farklı: yanan ev, çamur, yıkım ve su. Dört yer türlere göre ayrılamaz.
- Yaş etkisi 1,9-4,2 yıl için sınanıyor; Jamaika'daki 3 yıl bunun içinde. Dört şehir de yerleşik mahalleler, hızla büyüyen bir yer değil.
- Porto Alegre'nin yakın haritası eğik çekilmiş (42 derece) ve sağlam mahallede yüksek yapı daha çok; bu, orada afet etkisini olduğundan büyük gösterebilir.
- Fort Myers Beach'in önceki haritası hafif puslu ve eğik çekilmiş (44 derece); sağlam mahalle aynı görüntüden geldiği için bu fark çıkarılır.

## Sonuç (1 Ocak 2027)

Ölçüm bir kez yapıldı. **Afetin payı var: sayılan dört yerin üçünde görüldü. Yaşın payı görülmedi: dört şehrin hiçbirinde.**

25 m içinde bulunan kare ve afetin payı (puan, köşeli parantez %95 aralığı):

| Olay | Hasarlı, yakın harita | Hasarlı, önceki harita | Sağlam, yakın | Sağlam, önceki | Afetin payı |
|---|---|---|---|---|---|
| Altadena, ABD: yangın | %98,8<!--=faz14_afet_yas.json#afet/altadena/hasarli/yakin*100--> | %82,5<!--=faz14_afet_yas.json#afet/altadena/hasarli/once*100--> | %88,8<!--=faz14_afet_yas.json#afet/altadena/saglam/yakin*100--> | %96,2<!--=faz14_afet_yas.json#afet/altadena/saglam/once*100--> | 23,8<!--=faz14_afet_yas.json#afet/altadena/etki/deger*100--> [12,6<!--=faz14_afet_yas.json#afet/altadena/etki/alt*100-->; 35,7<!--=faz14_afet_yas.json#afet/altadena/etki/ust*100-->] |
| Fort Myers Beach, ABD: kasırga | %76,2<!--=faz14_afet_yas.json#afet/fort-myers-beach/hasarli/yakin*100--> | %57,5<!--=faz14_afet_yas.json#afet/fort-myers-beach/hasarli/once*100--> | %100,0<!--=faz14_afet_yas.json#afet/fort-myers-beach/saglam/yakin*100--> | %92,5<!--=faz14_afet_yas.json#afet/fort-myers-beach/saglam/once*100--> | 11,2<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/deger*100--> [1,4<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/alt*100-->; 21,1<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/ust*100-->] |
| Porto Alegre, Brezilya: su baskını | %92,5<!--=faz14_afet_yas.json#afet/porto-alegre/hasarli/yakin*100--> | %86,2<!--=faz14_afet_yas.json#afet/porto-alegre/hasarli/once*100--> | %95,0<!--=faz14_afet_yas.json#afet/porto-alegre/saglam/yakin*100--> | %100,0<!--=faz14_afet_yas.json#afet/porto-alegre/saglam/once*100--> | 11,2<!--=faz14_afet_yas.json#afet/porto-alegre/etki/deger*100--> [2,0<!--=faz14_afet_yas.json#afet/porto-alegre/etki/alt*100-->; 21,3<!--=faz14_afet_yas.json#afet/porto-alegre/etki/ust*100-->] |
| Paiporta, İspanya: sel | %98,8<!--=faz14_afet_yas.json#afet/paiporta/hasarli/yakin*100--> | %95,0<!--=faz14_afet_yas.json#afet/paiporta/hasarli/once*100--> | %98,8<!--=faz14_afet_yas.json#afet/paiporta/saglam/yakin*100--> | %97,5<!--=faz14_afet_yas.json#afet/paiporta/saglam/once*100--> | 2,5<!--=faz14_afet_yas.json#afet/paiporta/etki/deger*100--> [-3,8<!--=faz14_afet_yas.json#afet/paiporta/etki/alt*100-->; 8,8<!--=faz14_afet_yas.json#afet/paiporta/etki/ust*100-->] |
| *Derna, Libya: baraj seli* | %97,5<!--=faz14_afet_yas.json#afet/derna/hasarli/yakin*100--> | %58,8<!--=faz14_afet_yas.json#afet/derna/hasarli/once*100--> | %100,0<!--=faz14_afet_yas.json#afet/derna/saglam/yakin*100--> | %97,5<!--=faz14_afet_yas.json#afet/derna/saglam/once*100--> | 36,2<!--=faz14_afet_yas.json#afet/derna/etki/deger*100--> [18,1<!--=faz14_afet_yas.json#afet/derna/etki/alt*100-->; 56,5<!--=faz14_afet_yas.json#afet/derna/etki/ust*100-->] |
| *Mandalay, Myanmar: deprem* | %93,8<!--=faz14_afet_yas.json#afet/mandalay/hasarli/yakin*100--> | %96,2<!--=faz14_afet_yas.json#afet/mandalay/hasarli/once*100--> | %97,5<!--=faz14_afet_yas.json#afet/mandalay/saglam/yakin*100--> | %96,2<!--=faz14_afet_yas.json#afet/mandalay/saglam/once*100--> | -3,8<!--=faz14_afet_yas.json#afet/mandalay/etki/deger*100--> [-10,6<!--=faz14_afet_yas.json#afet/mandalay/etki/alt*100-->; 2,1<!--=faz14_afet_yas.json#afet/mandalay/etki/ust*100-->] |

Sayılan dört yerin ortalaması 12,2<!--=faz14_afet_yas.json#afet_ortalama*100--> puan.

| Şehir | Uzak haritanın yaşı | Yakın harita | Uzak harita | Yaşın payı |
|---|---|---|---|---|
| Marakeş | 4,1<!--=faz14_afet_yas.json#yas/marakes/asil/yil--> yıl | %100,0<!--=faz14_afet_yas.json#yas/marakes/yakin*100--> | %100,0<!--=faz14_afet_yas.json#yas/marakes/asil/basari*100--> | 0,0<!--=faz14_afet_yas.json#yas/marakes/asil/etki/deger*100--> [0,0<!--=faz14_afet_yas.json#yas/marakes/asil/etki/alt*100-->; 0,0<!--=faz14_afet_yas.json#yas/marakes/asil/etki/ust*100-->] |
| Taroudant | 4,2<!--=faz14_afet_yas.json#yas/taroudant/asil/yil--> yıl | %92,5<!--=faz14_afet_yas.json#yas/taroudant/yakin*100--> | %98,8<!--=faz14_afet_yas.json#yas/taroudant/asil/basari*100--> | -6,2<!--=faz14_afet_yas.json#yas/taroudant/asil/etki/deger*100--> [-12,2<!--=faz14_afet_yas.json#yas/taroudant/asil/etki/alt*100-->; -1,4<!--=faz14_afet_yas.json#yas/taroudant/asil/etki/ust*100-->] |
| Kingston | 2,0<!--=faz14_afet_yas.json#yas/kingston/asil/yil--> yıl | %97,5<!--=faz14_afet_yas.json#yas/kingston/yakin*100--> | %98,8<!--=faz14_afet_yas.json#yas/kingston/asil/basari*100--> | -1,2<!--=faz14_afet_yas.json#yas/kingston/asil/etki/deger*100--> [-6,2<!--=faz14_afet_yas.json#yas/kingston/asil/etki/alt*100-->; 2,7<!--=faz14_afet_yas.json#yas/kingston/asil/etki/ust*100-->] |
| Tampa | 1,9<!--=faz14_afet_yas.json#yas/tampa/asil/yil--> yıl | %100,0<!--=faz14_afet_yas.json#yas/tampa/yakin*100--> | %97,5<!--=faz14_afet_yas.json#yas/tampa/asil/basari*100--> | 2,5<!--=faz14_afet_yas.json#yas/tampa/asil/etki/deger*100--> [0,0<!--=faz14_afet_yas.json#yas/tampa/asil/etki/alt*100-->; 5,9<!--=faz14_afet_yas.json#yas/tampa/asil/etki/ust*100-->] |

Ortalama -1,2<!--=faz14_afet_yas.json#yas_ortalama*100--> puan. Kayma bütün haritalarda ölçülebildi.

**Nasıl okunmalı.**

- Porto Alegre ve Fort Myers Beach 10 puanlık sınırı az farkla geçiyor. Aralıkların alt ucu 1-2 puan; etkinin varlığı görüldü, büyüklüğü belirsiz.
- Altadena'da payın bir bölümü sağlam mahallede yakın haritanın daha kötü çıkmasından geliyor. Yalnız hasarlı mahalleye bakılırsa kayıp 16 puan.
- En büyük kayıp, yıkımın en ağır olduğu Derna'da. Orada yakın harita karelerin kendi görüntüsü olduğu için sayıma girmedi.
- Mandalay'da etki yok: binalar çöktü ama yukarıdan görünen çatı ve yol düzeni çoğunlukla aynı kaldı. Sel suyu çekilmiş Paiporta'da da etki küçük.
  Yani belirleyici olan afetin kendisi değil, **yukarıdan görünen değişim**.
- Yerleşik bir mahallede 2-4 yıllık harita, uydu karesiyle, birkaç haftalık harita kadar iyi çalıştı. Hızlı büyüyen yerler denenmedi.
