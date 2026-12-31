# ADR 0016: Hareket görüntüden ölçülsün, filtre bilmediği gürültüyle sınansın

31 Aralık 2026. Bu dosya ölçümden **önce** yazıldı.

## Neden

Uçuş sonuçlarında araç, iki kare arasında ne kadar gittiğini yapay bir modelden öğreniyor: gerçek hareket + rastgele gürültü. Filtre de aynı
gürültüyü varsayıyor, yani sınav soruları cevap anahtarından çıkmış. Üstelik karelerdeki pusula hatası (±8°) bu yapay harekete hiç girmiyor.

## Ne yapılacak

Art arda iki karede ortak noktalar bulunur (konum bulmanın kullandığı ALIKED özellikleri ve LightGlue). Ölçülen yükseklik, eğim ve pusulayla yere
indirilir; ikinci karenin birinciye göre yeri dört bilinmeyenli çözücüyle (`konum_coz`) hesaplanır. Çıktı: metre cinsinden yer değiştirme ve
belirsizliği. Belirsizlik ilk ölçümde filtreye **verilmez**, yalnız gerçek hatayla karşılaştırılıp yazılır. Görüntü yoksa ya da eşleşme tutmazsa son hız sürer; görüntü gelince son sağlam kareyle karşılaştırılıp aradaki fark düzeltilir.

Ayarlar ölçümden önce sabit: iç nokta eşiği 2 m, en az 12 iç nokta, eğim belirsizliği 0,7°.

## Veri

- **Benzetim:** Faz 3'ün uçuşları (0, 1, 2 numaralı), aynı kareler, aynı algılayıcı hataları, kayıtlı aynı harita eşleşmeleri. Türkiye verisi kullanılmaz.
- **Gerçek kareler:** VPAIR'in 199 karesi, yaklaşık 800 metrelik ardışık parçalara bölünür. Hareket bu karelerde hiç ölçülmedi. Pusula ve yükseklik
  hatası uçuşlardakiyle aynı dağılımdan, her parça için bir kez çekilir; eğim hatası her karede ayrıdır.

## Ölçüt 1: yalnız hareketle sapma

Sondaki hata, gidilen yolun uzunluğuna (kuş uçuşu değil) bölünür. Sınır %3 (planda yazan sayı). Benzetim ve gerçek kareler ayrı ayrı yargılanır. Plan cümlesi iki türlü okunabildiği için ikisi de ölçülür ve ikisi de aynı
sınırla yargılanır:

| # | Ne ölçülür | Sınır | Beklenti |
|---|---|---|---|
| 1a | Görüntünün kendi payı: yükseklik ve pusula hatasız, eğim hatalı | uçuşların %90'ında en çok %3 | tutar |
| 1b | Bütün algılayıcı hatalarıyla | uçuşların ortancası en çok %3 | **tutmaz** |

1b'nin tutmayacağı hesaptan belli: pusula hatasının standart sapması 4°, yani düz uçuşta yana %7; yükseklik hatası %3. Bunlar görüntünün değil,
algılayıcının hatasıdır ve tek başına görüntüyle düzelmez. Sonuç yazılırken 1a tek başına anılmaz.

1a'da eğim hatası da neredeyse kendiliğinden düşer: bir karenin eğim hatası önceki adıma eksi, sonraki adıma artı girer ve toplamda yalnız ilk ve
son kareninki kalır. Asıl sınama gerçek karelerdeki arazi yüksekliği farkıdır; onu ayırmak için gerçek karelerde hiç algılayıcı hatası olmadan da ölçülür.

## Ölçüt 2: filtre, bilmediği gürültüyle

Filtrenin ayarı değişmez. Karşılaştırma tabanı bugünkü sonuçtur (yapay hareket, bilinen gürültü). Her durum üç filtre tohumuyla koşulur, ilk 10 kare sayılmaz.

| Durum | Hareket nereden | Bozulma |
|---|---|---|
| G1 | görüntü | yok; pusula, yükseklik ve eğim hatası zaten içinde |
| G2 | görüntü | hareket hesabındaki bütün algılayıcı hataları iki kat |
| G3 | görüntü | uçuşta bir kez art arda üç kare kayıp (6 saniye): ne harita ne hareket ölçümü var |
| G4 | görüntü | G3, üstüne kayıp boyunca 6 m/s bilinmeyen rüzgâr |
| G1k | görüntü | G1, ama harekete giren eğim hatası haritadakinden bağımsız çekilir (denetim, kapıya girmez) |
| E1 | yapay | gürültü modelinin bütün sapmaları iki kat |
| E2 | yapay | 10 saniye boyunca 6 m/s rüzgâr; hareket kaynağı görmez (toplam 60 m) |

Ayrıntılar: iki kat hata, pusula sınırı uygulandıktan sonra ve kare başına gürültüyü de kapsayarak alınır. Kaybın ve rüzgârın başladığı kare, 10. kareden
sonra tohumla rastgele seçilir; rüzgârın yönü de öyle. Kareler sabit olduğu için rüzgâr yola eklenmez, aracın kendi bildiği hızdan çıkarılır: araç
gerçekte itilmiş, ama hızını itilmeden önceki gibi sanıyordur. Kayıptan sonra iki sağlam kare arası 80 m'dir ve görüntüler en çok %15 örtüşür; yani farkın
düzeltilmesi çoğu uçuşta tutmayabilir. Kaçında tuttuğu yazılır.

**Sınır (değişmemiş ve değişmiş yerlerde ayrı ayrı):** 25 m içindeki kare tabana göre en çok 10 puan düşer; emin ama yanlış kare bütün karelerin en
çok %5'i. İş, G1-G4'ün hepsi tutarsa tutmuş sayılır. E1 ve E2 aynı sınırla yargılanıp yazılır; eski hareket kaynağının ne kadar kırılgan olduğunu gösterir.

**Beklenti:** G1 ve G3 tutar. G2 sınırda: iki kat pusula hatası 16°'ye varır, filtre ise 2° standart sapma varsayıyor. E2 tutmaz.

## Tutmazsa

Nedeni ölçülür, **bir** düzeltme turu yapılır. Düzeltme 0-2 numaralı uçuşlarda seçilir, 3-8 numaralı uçuşlarda bir kez sınanır. Gerçek karelerin ayrılmış
ikinci bir bölümü yok; düzeltmeden sonraki sonuçları "görülmüş veri" diye yazılır. O da tutmazsa olumsuz
sonuç yazılır. Sınırlar değişmez.

## Bu ölçümün taşımadığı anlam

- Benzetimde art arda iki kare **aynı mozaikten** kesiliyor: aynı ışık, düz yer, yüksekliği olan bina yok. Hareket ölçümü bu yüzden gerçekten kolaydır; gerçek
  karelerdeki sonuç daha değerlidir.
- Harita araması filtrenin bulduğu yerin değil, önceden üretilmiş gürültülü konumun çevresinde yapılıyor (kayıtlı eşleşmeler kullanılıyor). Filtre çok
  saparsa gerçekte arama da kaçırırdı; burada kaçırmaz. Bu yüzden filtrenin 200 m'den çok saptığı kareler ayrıca sayılır.
- Algılayıcı hataları gerçek değil, varsayım. Gerçek karelerde bile pusula ve yükseklik hatası sonradan eklenir.
- Bu bir Python deneyidir. C++ motoruna hareket hâlâ dışarıdan veriliyor; motora taşımak ayrı iştir.

## Ölçümden önceki dış inceleme

Tasarımı ölçümden önce Gemini eleştirdi. Harita aramasının sınırı, kayıptan sonraki örtüşme, rüzgârın nasıl eklendiği ve algılayıcı hatası olmayan ölçüm
bu eleştiriyle eklendi. Eğim hatasının harita ve harekette aynı olmasını "yapay" saydı; buna katılmadım, çünkü gerçek araçta da ikisi aynı
algılayıcıdan gelir. Yine de etkisi görülsün diye G1k satırı kondu.

## Birinci ölçümün sonucu (31 Aralık 2026): iş tutmadı

`results/faz13_hareket.json`; 77 benzetim uçuşu, 11 gerçek parça. Taban, yayımlanan sonucu aynen verdi.

**Ölçüt 1.** 1b için beklentim benzetimde yanlış çıktı: tuttu, çünkü uçuşlar kıvrılıyor ve pusula hatası düz uçuştaki kadar birikmiyor.

| Sapma (yola oranı) | Benzetim | Gerçek kareler | Sınır |
|---|---|---|---|
| Algılayıcı hatasız, ortanca | %0,0<!--=faz13_hareket.json#benzetim/hatasiz/ortanca*100--> | %1,7<!--=faz13_hareket.json#gercek_kare/hatasiz/ortanca*100--> | yok |
| 1a: yalnız eğim hatalı, uçuşların %90'ı | %0,5<!--=faz13_hareket.json#benzetim/goruntu_payi/p90*100--> | %2,6<!--=faz13_hareket.json#gercek_kare/goruntu_payi/p90*100--> | %3, **tuttu** |
| 1b: bütün hatalarla, ortanca | %2,6<!--=faz13_hareket.json#benzetim/tam/ortanca*100-->, tuttu | %4,7<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100-->, **tutmadı** | %3 |

- Bugünkü yapay hareketin ortanca sapması %2,0<!--=faz13_hareket.json#benzetim/yapay_hareket/ortanca*100-->. Yani eski sonuçlar gerçek algılayıcı hatalarına göre biraz iyimserdi.
- Benzetimde görüntü neredeyse kusursuz ölçüyor; bu, iki karenin aynı mozaikten kesilmesinin sonucu. Gerçek karelerde arazi yüksekliği farkı işin içine giriyor.
- Kayıptan sonra görüntü uçuşların %87,0<!--=faz13_hareket.json#benzetim/kayiptan_sonra_eslesen*100--> kadarında yeniden eşleşti; az örtüşme beklendiği kadar sorun olmadı.

**Ölçüt 2.** Tabana göre 25 m içindeki karenin farkı (puan) ve emin ama yanlış kare:

| Durum | Fark, değişmemiş | Fark, değişmiş | Yanlış, değişmemiş | Yanlış, değişmiş | Tuttu mu |
|---|---|---|---|---|---|
| G1: görüntü | 0,5<!--=faz13_hareket.json#filtre/G1/roller/kontrol/basari_farki/deger*100--> | -4,2<!--=faz13_hareket.json#filtre/G1/roller/degismis/basari_farki/deger*100--> | %3,5<!--=faz13_hareket.json#filtre/G1/roller/kontrol/emin_ama_yanlis/deger*100--> | %3,6<!--=faz13_hareket.json#filtre/G1/roller/degismis/emin_ama_yanlis/deger*100--> | evet |
| G1k: bağımsız eğim hatası | -0,2<!--=faz13_hareket.json#filtre/G1k/roller/kontrol/basari_farki/deger*100--> | -3,6<!--=faz13_hareket.json#filtre/G1k/roller/degismis/basari_farki/deger*100--> | %4,2<!--=faz13_hareket.json#filtre/G1k/roller/kontrol/emin_ama_yanlis/deger*100--> | %3,5<!--=faz13_hareket.json#filtre/G1k/roller/degismis/emin_ama_yanlis/deger*100--> | denetim |
| G2: iki kat hata | -19,0<!--=faz13_hareket.json#filtre/G2/roller/kontrol/basari_farki/deger*100--> | -21,3<!--=faz13_hareket.json#filtre/G2/roller/degismis/basari_farki/deger*100--> | %20,5<!--=faz13_hareket.json#filtre/G2/roller/kontrol/emin_ama_yanlis/deger*100--> | %14,9<!--=faz13_hareket.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100--> | **hayır** |
| G3: 6 saniye kayıp | -5,1<!--=faz13_hareket.json#filtre/G3/roller/kontrol/basari_farki/deger*100--> | -10,3<!--=faz13_hareket.json#filtre/G3/roller/degismis/basari_farki/deger*100--> | %9,1<!--=faz13_hareket.json#filtre/G3/roller/kontrol/emin_ama_yanlis/deger*100--> | %8,6<!--=faz13_hareket.json#filtre/G3/roller/degismis/emin_ama_yanlis/deger*100--> | **hayır** |
| G4: kayıp + rüzgâr | -11,5<!--=faz13_hareket.json#filtre/G4/roller/kontrol/basari_farki/deger*100--> | -17,7<!--=faz13_hareket.json#filtre/G4/roller/degismis/basari_farki/deger*100--> | %14,0<!--=faz13_hareket.json#filtre/G4/roller/kontrol/emin_ama_yanlis/deger*100--> | %15,4<!--=faz13_hareket.json#filtre/G4/roller/degismis/emin_ama_yanlis/deger*100--> | **hayır** |
| E1: yapay, iki kat | -2,6<!--=faz13_hareket.json#filtre/E1/roller/kontrol/basari_farki/deger*100--> | -5,7<!--=faz13_hareket.json#filtre/E1/roller/degismis/basari_farki/deger*100--> | %6,6<!--=faz13_hareket.json#filtre/E1/roller/kontrol/emin_ama_yanlis/deger*100--> | %3,6<!--=faz13_hareket.json#filtre/E1/roller/degismis/emin_ama_yanlis/deger*100--> | **hayır** |
| E2: yapay, ani rüzgâr | -46,9<!--=faz13_hareket.json#filtre/E2/roller/kontrol/basari_farki/deger*100--> | -36,2<!--=faz13_hareket.json#filtre/E2/roller/degismis/basari_farki/deger*100--> | %48,9<!--=faz13_hareket.json#filtre/E2/roller/kontrol/emin_ama_yanlis/deger*100--> | %31,2<!--=faz13_hareket.json#filtre/E2/roller/degismis/emin_ama_yanlis/deger*100--> | **hayır** |

G3'ün tutacağını beklemiştim; tutmadı. G1k ile G1 arasında anlamlı fark yok: eğim hatasının iki ölçümde aynı olması sonucu şişirmiyor.

## Neden

Filtre, hareketin ne kadar belirsiz olduğunu bilmiyor. Her adımda parçacıkları yarım metre dağıtıyor; oysa bir karenin eğim hatası tek başına 1-2 m
kaydırıyor, görüntü yokken son hızla tahmin ise dönüşte ve rüzgârda çok daha fazla sapıyor. Parçacıklar dar kalınca doğru yeri gösteren harita ölçümü uzak düşüyor ve aykırı
sayılıyor. Pusula tarafında da aynısı var: filtre pusula yanlışını 2° sanıyor, uçuşlarda standart sapması 4°.

## Düzeltme (3-8 numaralı uçuşlara bakılmadan yazıldı)

1. Hareketin bildirdiği belirsizlik filtreye verilir; ayardaki adım gürültüsünden büyükse o kullanılır.
2. Görüntüyle hareket ederken filtrenin pusula ve yükseklik önseli algılayıcının kendi hata payıdır: 4° ve %3 (önce 2° ve %2).

Beş aday 0-2 numaralı uçuşlarda yan yana kondu (`results/faz13_hareket_secim.json`):

| Aday | En kötü fark (G1-G4) | En kötü yanlış | Kaç durum tuttu |
|---|---|---|---|
| Bugünkü ayar | -21,3<!--=faz13_hareket_secim.json#bugunku/en_kotu_fark*100--> | %20,5<!--=faz13_hareket_secim.json#bugunku/en_kotu_yanlis*100--> | 1<!--=faz13_hareket_secim.json#bugunku/tutan_sayisi--> |
| Yalnız belirsizlik verilir | -10,2<!--=faz13_hareket_secim.json#belirsizlik/en_kotu_fark*100--> | %5,8<!--=faz13_hareket_secim.json#belirsizlik/en_kotu_yanlis*100--> | 3<!--=faz13_hareket_secim.json#belirsizlik/tutan_sayisi--> |
| **Belirsizlik + 4° ve %3 önsel (seçilen)** | -8,6<!--=faz13_hareket_secim.json#belirsizlik_onsel/en_kotu_fark*100--> | %3,8<!--=faz13_hareket_secim.json#belirsizlik_onsel/en_kotu_yanlis*100--> | 4<!--=faz13_hareket_secim.json#belirsizlik_onsel/tutan_sayisi--> |
| Belirsizlik + 8° ve %6 önsel | -11,8<!--=faz13_hareket_secim.json#belirsizlik_genis/en_kotu_fark*100--> | %4,5<!--=faz13_hareket_secim.json#belirsizlik_genis/en_kotu_yanlis*100--> | 3<!--=faz13_hareket_secim.json#belirsizlik_genis/tutan_sayisi--> |
| Aynısı + pusula kayması adım başına 1° | -9,7<!--=faz13_hareket_secim.json#belirsizlik_genis_yuruyus/en_kotu_fark*100--> | %2,0<!--=faz13_hareket_secim.json#belirsizlik_genis_yuruyus/en_kotu_yanlis*100--> | 4<!--=faz13_hareket_secim.json#belirsizlik_genis_yuruyus/tutan_sayisi--> |

İki aday dördünü de geçti. Önseli algılayıcının kendi değerinden alan seçildi; öteki daha az yanıldı, ama önselleri iki kat
şişirilmişti ve G4'te düşüş sınırına çok yaklaşmıştı. Sınırlar aynı. Bu ayar yalnız görüntüyle hareket için; motorun ve yayımlanan sonuçların ayarı değişmedi.

Çözücünün deneme sayısı 2000'den 200'e indi (yedi kat hızlı). İlk ölçüm bu hızla yeniden hesaplandı; hiçbir oranın değeri 0,1
puandan çok değişmedi. Tablo yeniden hesaptandır.
