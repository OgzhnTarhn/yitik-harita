# ADR 0012: Uçuş filtresi kendini kurtarsın

Tarih: 30 Aralık 2026. Ölçütler ve ölçüm biçimi, yeni uçuşlar ölçülmeden yazıldı ve commit edildi.

## Sorun

Filtre bütün parçacıklarını yanlış yere toplayınca oradan çıkamıyor. Keşif ölçümünde emin ama yanlış karelerin çoğu birkaç uçuştan
geldi (`docs/rapor/yol-haritasi.md`). Kodda bir kurtarma yolu hazır ama kapalı: her ölçümden sonra parçacıkların küçük bir payı, güven
paketinin verdiği olasılıklarla o karenin adaylarına dağıtılıyor.

## Denenecek değişiklik

`rastgele_oran` varsayılanı Python ve C++'ta 0'dan 0,02'ye çıkar. Başka ayar değişmez. 0,02 keşif verisinde seçildi; bu yüzden
kabul ölçümü o veride yapılmaz.

## Ölçüm

- **Yeni uçuşlar:** aynı bölgelerde, daha önce üretilmemiş tohumlarla üçer yörünge (uçuş no 3, 4, 5). Eski harita, ALIKED + LightGlue.
  Güven paketi, uçuşun grubu dışarıda bırakılarak eskisi gibi eğitilir. Türkiye verisi kullanılmaz.
- **Eşli karşılaştırma:** her uçuş iki ayarla da, aynı üç filtre tohumuyla koşulur. İlk 10 kare önceki gibi sayılmaz.
- **Birleştirme:** önce coğrafi grup içinde, sonra gruplar arasında ortalama. Kontrol (değişmemiş) ve değişmiş yerler ayrı verilir.
- **Emin:** iki standart sapma 25 m'yi geçmiyor. **Emin ama yanlış:** emin ve hata 25 m'den büyük; bütün karelere bölünür.
- **Kapalı döngü:** Faz 6'daki altı çiftin eski ve onarılmış haritalı 60 uçuşu, yeni ayarlı motorla yeniden koşulur.

## Kapı (hepsi tutmalı)

| # | Ölçüt | Sınır |
|---|---|---|
| 1 | Emin ama yanlış kare, iki rolde ayrı ayrı | en çok %1 |
| 2 | 25 m içindeki karenin şimdiki ayara göre düşüşü, iki rolde ayrı ayrı | en çok 4 puan |
| 3 | Emin olunan kare, iki rolde ayrı ayrı | en az %70 |
| 4 | C++ filtresi Python'un altın verisini geçer; ikisi de yanlış yere toplanmışken kurtulma testini geçer | geçer |
| 5 | Kapalı döngüde hedefe varan uçuş, iki haritanın her birinde | 30 uçuşta en az 29, yanlış varış 0 |

3 ve 5 yol haritasında yoktu, ölçümden önce eklendi. Kurtarma filtrenin bildirdiği belirsizliği büyütüyor; araç belirsizlik 50 m'yi
geçince durduğu için gereksiz duruşa yol açabilir.

## Sonucu okuma kuralı

- Kapı tutmazsa nedeni ölçülür, **bir** düzeltme turu yapılır ve o tur yine yeni tohumlarla (uçuş no 6, 7, 8) sınanır. O da tutmazsa
  varsayılan 0'da kalır ve olumsuz sonuç yazılır.
- Şimdiki ayar da yeni uçuşlarda 1. ölçütü geçerse, ölçüm "kurtarma işe yaradı" demeye yetmez; bu açıkça yazılır.

## Sınırı

Yörüngeler yeni, yerler aynı. Sonuç yeni bir yere genellenmez. Uçuş ölçümünde arama, filtrenin konumuna değil önceden üretilmiş
gürültülü konuma ortalanıyor; filtrenin aramayı yönlendirdiği durum yalnız kapalı döngüde sınanıyor.

## Birinci tur sonucu: kapı tutmadı

| Ölçüt | Değişmemiş | Değişmiş | Tuttu mu |
|---|---|---|---|
| Emin ama yanlış (önceki ayar) | %0,1<!--=faz9_filtre_1.json#roller/kontrol/onceki/emin_ama_yanlis/deger*100--> | %2,2<!--=faz9_filtre_1.json#roller/degismis/onceki/emin_ama_yanlis/deger*100--> | |
| Emin ama yanlış (kurtarma) | %0,7<!--=faz9_filtre_1.json#roller/kontrol/kurtarma/emin_ama_yanlis/deger*100--> | %0,3<!--=faz9_filtre_1.json#roller/degismis/kurtarma/emin_ama_yanlis/deger*100--> | evet |
| 25 m içindeki karenin farkı, puan | -2,0<!--=faz9_filtre_1.json#roller/kontrol/basari_farki/deger*100--> | 1,5<!--=faz9_filtre_1.json#roller/degismis/basari_farki/deger*100--> | evet |
| Emin | %77,5<!--=faz9_filtre_1.json#roller/kontrol/kurtarma/emin/deger*100--> | %75,8<!--=faz9_filtre_1.json#roller/degismis/kurtarma/emin/deger*100--> | evet |
| Kapalı döngü, onarılmış harita (yalnız Asheville) | | 5 uçuşta 2 varış | **hayır** |

- **Kapalı döngü düştü.** İlk çiftte (Asheville) onarılmış haritalı beş uçuşun üçü "belirsizlik büyük" diye durdu. 30 uçuşta en az 29
  artık ulaşılamaz olduğu için koşu orada kesildi; kalan 50 uçuş ölçülmedi.
- **Nedeni:** kurtarma her karede açıktı. Filtre doğru yerdeyken gelen tek bir güçlü yanlış eşleşme parçacıkların bir kısmını oraya çekti,
  belirsizlik 75 m'ye çıktı ve araç durdu.
- **Değişmemiş yerlerde kazanç da yoktu.** Önceki ayar yeni uçuşlarda orada zaten sınırın altındaydı; kurtarma yanlışı artırdı. Kazanç
  yalnız değişmiş yerlerde görüldü ve neredeyse tek uçuştan geldi.

## İkinci tur: tasarım (6, 7, 8 numaralı uçuşlar değerlendirilmeden yazıldı)

Artık geliştirme verisi sayılan 0-5 numaralı uçuşlarda iki ayrı hata görüldü, iki ayrı çare konuyor:

1. **Kanıta bağlı kurtarma.** Parçacıklar her karede değil, yalnız filtreyi desteklemeyen art arda ölçümlerin toplam olasılığı 2'ye varınca
   dağıtılır. Destekleyen ilk ölçüm sayacı sıfırlar. Destek: ölçümün, filtrenin durduğu yerden açıklanma olasılığı en az 0,5.
2. **Yumuşatma 0,5.** En uzun hatalı uçuşta filtre ilk iki karedeki güçlü yanlış eşleşmelerle kilitlendi, sonra 38 kare hiç ölçüm
   gelmedi; kurtaracak kanıt yoktu. Art arda kareler aynı yanlışı birlikte yapabildiği için her karenin kanıtı yarım sayılır.

Eşik için 1,5, 2 ve 3, yumuşatma için 0,3, 0,5 ve 0,7 denendi. Kapı ve ölçüm biçimi aynıdır; kapalı döngünün 60 uçuşu yeniden koşulur. Bu son turdur:
tutmazsa filtre önceki ayarına (kurtarma kapalı, yumuşatma 1) döner.

## İkinci tur sonucu: filtre ölçümü

6, 7 ve 8 numaralı uçuşlarda, tasarım kilitlendikten sonra bir kez ölçüldü.

| Ölçüt | Değişmemiş | Değişmiş | Tuttu mu |
|---|---|---|---|
| Emin ama yanlış (önceki ayar) | %0,1<!--=faz9_filtre_2.json#roller/kontrol/onceki/emin_ama_yanlis/deger*100--> | %0,0<!--=faz9_filtre_2.json#roller/degismis/onceki/emin_ama_yanlis/deger*100--> |  |
| Emin ama yanlış (yeni ayar) | %0,0<!--=faz9_filtre_2.json#roller/kontrol/kurtarma/emin_ama_yanlis/deger*100--> | %0,0<!--=faz9_filtre_2.json#roller/degismis/kurtarma/emin_ama_yanlis/deger*100--> | evet |
| 25 m içindeki karenin farkı, puan | -2,7<!--=faz9_filtre_2.json#roller/kontrol/basari_farki/deger*100--> | -0,2<!--=faz9_filtre_2.json#roller/degismis/basari_farki/deger*100--> | evet |
| Emin (önceki ayar) | %95,9<!--=faz9_filtre_2.json#roller/kontrol/onceki/emin/deger*100--> | %93,7<!--=faz9_filtre_2.json#roller/degismis/onceki/emin/deger*100--> |  |
| Emin (yeni ayar) | %88,8<!--=faz9_filtre_2.json#roller/kontrol/kurtarma/emin/deger*100--> | %93,5<!--=faz9_filtre_2.json#roller/degismis/kurtarma/emin/deger*100--> | evet |

**Bu ölçüm kurtarmanın yararını kanıtlamıyor.** Yeni uçuşlarda önceki ayar da sınırın içindeydi. Bedeli ise görülüyor: değişmemiş
yerlerde "emin" oranı ve 25 m içindeki kare azaldı, ikisi de sınırın içinde. Yararı gösteren kanıt, tasarımda kullanılan 0-5 numaralı
uçuşlar ile filtrenin yanlış yerden döndüğünü sınayan birim testidir.

## Kapalı döngü kısaltıldı

Tasarımdaki 60 uçuş yaklaşık bir saat daha sürecekti. Kullanıcı kısa ölçüm istediği için koşu 17 uçuştan sonra (hepsi vardı) durduruldu.
(İlk yazımda sayı 15 geçiyordu; bitmiş iki uçuş daha olduğu dosyadan görüldü, düzeltildi.)
Kalan çift ve haritalarda beş yerine birer uçuş yapılacak. Bu sayı, kalan uçuşların sonucu görülmeden yazıldı. Bu yüzden 5. ölçüt (harita
başına 30 uçuşta en az 29 varış) **tam sınanmış sayılmaz**; sonuç kısa bir denetimdir ve öyle anılır.

## Karar: filtre önceki ayarına döndü

Durdurmadan sonraki ilk uçuş (canoas-dogu-28, eski harita) "belirsizlik büyük" diye yarıda kaldı. Aynı uçuş önceki ayarla hedefe varmıştı.

| Harita | Uçuş | Varan | Yanlış varış |
|---|---|---|---|
| Eski | 11<!--=faz6_kapali_faz9_2.json#haritalar/eski/ucus--> | 10 | %0<!--=faz6_kapali_faz9_2.json#haritalar/eski/yanlis_vardi/deger*100--> |
| Onarılmış | 7<!--=faz6_kapali_faz9_2.json#haritalar/onarilmis/ucus--> | 7 | %0<!--=faz6_kapali_faz9_2.json#haritalar/onarilmis/yanlis_vardi/deger*100--> |

- **Neden:** üç ölçüm art arda aynı yanlış yeri, yaklaşık 310 m öteyi, yüksek olasılıkla gösterdi. Kurtarma bunu kanıt saydı ve parçacıkları
  oraya dağıttı. Belirsizlik 4 m'den 52 m'ye çıktı, araç durdu. Filtrenin kendisi o sırada 3-7 m hatayla doğru yerdeydi. İkinci tur tek
  yanlış eşleşmeye karşı tasarlanmıştı, art arda gelene karşı değil.
- **Koşu burada kesildi.** Kalan yedi uçuş yapılmadı. Ölçüt 30 uçuşta bir duruşa izin veriyordu, yani tam koşuda tutması matematiksel
  olarak hâlâ mümkündü. Ama ölçüt gösterilemedi, hata türü birinci turdakinin aynısı ve yararı da kanıtlanmamıştı.
- **Sonuç olumsuz:** varsayılan yine kurtarma kapalı ve yumuşatma 1. Kod duruyor, ayar olarak açılabiliyor ve testleri var. Filtre
  yanlış yere toplanırsa kendi kendine dönemiyor; bu bilinen bir eksik olarak kalıyor. Başka tur yapılmayacak.
