# ADR 0021: Uzun ve zor uçuş, "harita burada işe yaramıyor" uyarısı

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

Yayımlanan uçuşlar 800 m ve haritanın her yeri aranabiliyor. Üç şey bilinmiyor: uçuş uzayınca sistem dağılıyor mu, başlangıç yeri ne kadar yanlış
verilebilir, harita bir süre işe yaramazsa (geniş yıkım, su, orman) sistem sonra yerini yeniden bulabiliyor mu? Ayrıca operatöre "sorun tek tük karede
değil, bu bölgede harita tutmuyor" diyen bir uyarı yok.

## Uçuş

- 3 km'lik yol, 20 m'de bir kare (151 kare), eski harita. 3 km'nin sığdığı bütün geliştirme yerleri (21 yer) ve ADR 0019'daki yeni bölgelerden sığanlar.
- Kareler, hareket ve pusula hatası bir uçuşta üretilir ve bütün koşullarda aynı kalır. Değişen yalnız aşağıdaki iki şeydir:

| Koşul | Başlangıç hatası | Haritasız yol |
|---|---|---|
| temel | 5 m | yok |
| bas100, bas200 | 100 m, 200 m | yok |
| bos500, bos1000, bos1500, bos2000 | 5 m | 500, 1000, 1500, 2000 m |
| bas200_bos1000 | 200 m | 1000 m |

- Haritasız yol 600. metrede başlar. O sırada doğru yeri gösteren harita parçaları aramadan çıkarılır; sistem yanlış yerlerle eşleşmeye çalışmaya devam
  eder. Bu, haritanın silinmesinden zordur: yanlış eşleşmeler filtreyi kandırabilir.
- Hareket üretilmiştir: hız ölçeği %2, pusulada sabit hata std 4° ve yavaş kayma, karede 0,3 m gürültü. Filtre başlangıçtaki belirsizliği doğru bilir.
- Arama, kaydedilmiş bir tahminin değil **filtrenin o anda sandığı yerin** çevresinde yapılır. Filtre saparsa arama da yanlış yerde olur (ADR 0016'da eksikti).
- Güven modeli her geliştirme yerinde o yeri görmemiş olandır; yeni bölgelerde demodaki modeldir.

## Ölçüler

Bir uçuş **başarılı**: son 10 karenin ortanca hatası en çok 25 m. Oran önce yer grubunda, sonra gruplar arasında ortalanır.

**Bozulduğu nokta:** başarının %80'in altına indiği en kısa haritasız yol.

**Yeniden tutunma:** harita geri geldikten sonra hatanın 25 m'nin altına inip beş kare orada kaldığı yere kadar gidilen yol.

**Bölge uyarısı:** son N karede, en yüksek olasılığı eşiği geçen kare sayısı belli bir sayının altında kalırsa verilir. N, eşik ve sayı geliştirme yerlerinde
seçilir: yanlış alarmı en çok %5 olanlar arasında en çok yakalayan, eşitlikte en erken uyaran. Kural kilitlenir, yeni bölgelerde bir kez sınanır.

- Yakalandı: haritasız yola girdikten sonra, hata 50 m'ye varmadan uyarı geldi. Hata hiç varmazsa haritasız yol bitmeden.
- Yanlış alarm: haritasız yolu olmayan ve hatası ilk 200 m'den sonra hiç 50 m'yi geçmeyen uçuşta uyarı geldi.

## Ölçüt

| | Ölçüt | Nerede |
|---|---|---|
| Uzun uçuş | Temel koşulda uçuşların en az %80'i başarılı | geliştirme ve yeni bölgeler ayrı ayrı |
| Haritasız 1 km | Uçuşların en az %80'i başarılı | geliştirme ve yeni bölgeler ayrı ayrı |
| Bölge uyarısı, yakalama | En az %80 | yeni bölgeler |
| Bölge uyarısı, yanlış alarm | En çok %10 | yeni bölgeler |

Yeni bölgelerde 3 km'lik yol üçten az yere sığarsa uyarı "kabul edildi" denmez, yalnız geliştirme sonucu yazılır ve ekrana deneme olarak girer. Öteki koşullar
ölçüt değildir; bozulduğu noktayı göstermek içindir. Ölçüt tutmazsa bir düzeltme turu yapılır ve ilk sayı da yazılır.

**Beklenti.** Filtre pusula hatasını ilk 600 metrede öğreniyor (ADR 0020), bu yüzden 1 km sonunda sapma 200 m'lik arama alanının içinde kalmalı. Bozulma
1,5-2 km arasında bekleniyor.

## Sınırları

- Benzetimdir; kareler drone mozaiğinden kesildi, hareket üretildi. Rüzgâr yok.
- Haritasız yol yapaydır: gerçek bir yıkım alanında doğru parçalar biraz tutabilir, yanlış eşleşmelerin türü farklı olabilir.
- Uçuş başına bir yol ve bir gürültü örneği var. Yer sayısı az, aralıklar geniş olacak.

## Ek, 1 Ocak 2027: uyarı kuralının seçimi

Yeni bölgelerin uyarı sonucuna bakılmadan yazıldı. Geliştirme yerlerinin 21'ine 3 km'lik yol sığdı.

- **İlk tur:** yalnız eşleşen kare sayısına bakan 36 kuralın hiçbiri yanlış alarmı %5'in altında tutamadı. Üç yerde eşleşme seyrek olduğu hâlde konum 20 m'nin
  altında kalıyor, yani "harita tutmuyor" ile "konum bozuluyor" aynı şey değil.
- **İkinci tur (izinli tek düzeltme):** kurala filtrenin kendi belirsizliği de katıldı. 360 kuraldan ikisi yanlış alarm sınırını geçti.
- **Kilitlenen kural:** son 15 karenin hiçbirinde olasılık 0,3'e varmıyorsa ve belirsizlik en az 25 m ise uyar. Geliştirmede yakalaması düşük (sayılar
  `results/faz18_uzun_ucus.json` içinde), ölçütü geçmesi beklenmiyor. Yine de yeni bölgelerde bir kez, bu hâliyle ölçülür; başka tur yapılmaz.


## Sonuç (1 Ocak 2027)

3 km'lik yol geliştirme yerlerinin 21<!--=faz18_uzun_ucus.json#gelistirme/yer-->'ine, yeni bölgelerin 3<!--=faz18_uzun_ucus.json#yeni/yer-->'üne sığdı. Başarılı uçuş sayısı (son 10 karenin ortanca hatası en çok 25 m):

| Koşul | Geliştirme | Yeni bölgeler | Haritasız yolun sonunda ortanca hata (geliştirme) |
|---|---|---|---|
| 5 m hatayla başlar, harita hep var | 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/temel/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/temel/ucus--> | 3<!--=faz18_uzun_ucus.json#yeni/kosullar/temel/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/temel/ucus--> | - |
| 100 m hatayla başlar | 20<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas100/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas100/ucus--> | 2<!--=faz18_uzun_ucus.json#yeni/kosullar/bas100/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas100/ucus--> | - |
| 200 m hatayla başlar | 19<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200/ucus--> | 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200/ucus--> | - |
| 500 m haritasız yol | 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos500/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos500/ucus--> | 2<!--=faz18_uzun_ucus.json#yeni/kosullar/bos500/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos500/ucus--> | 8,5<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos500/bosluk_sonu_hata_ortanca_m--> m |
| 1 km haritasız yol | 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus--> | 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus--> | 15,7<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/bosluk_sonu_hata_ortanca_m--> m |
| 1,5 km haritasız yol | 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1500/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1500/ucus--> | 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1500/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1500/ucus--> | 23,5<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1500/bosluk_sonu_hata_ortanca_m--> m |
| 2 km haritasız yol | 20<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos2000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos2000/ucus--> | 2<!--=faz18_uzun_ucus.json#yeni/kosullar/bos2000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos2000/ucus--> | 19,4<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos2000/bosluk_sonu_hata_ortanca_m--> m |
| 200 m hatayla başlar, 1 km haritasız yol | 19<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200_bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200_bos1000/ucus--> | 2<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200_bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200_bos1000/ucus--> | 18,6<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200_bos1000/bosluk_sonu_hata_ortanca_m--> m |

- **Uzun uçuş ve haritasız 1 km: iki ölçüt de tuttu,** iki kümede de. Harita geri gelince ortanca uçuş ilk karede yerine oturuyor.
- **Bozulduğu haritasız yol uzunluğu bulunamadı.** Denenen en uzun boşlukta (2 km) bile geliştirmede başarı %80'in altına inmedi. Geliştirmedeki 6 başarısız uçuşun 5'i
  yanlış konumla başlayanlarda; hepsi üç yerde toplanıyor. Yeni bölgelerdeki 4 başarısız uçuşun dördü de `ht-canan`'da.
- **Bölge uyarısı kabul edilmedi.** Kilitlenen kural yeni bölgelerde haritasız yolların %45,0<!--=faz18_uzun_ucus.json#yeni/uyari/yakalama/oran/deger*100-->'ini yakaladı (ölçüt en az %80), yanlış alarmı %0,0<!--=faz18_uzun_ucus.json#yeni/uyari/alarm/oran/deger*100-->. Geliştirmede
  yakalama %35,9<!--=faz18_uzun_ucus.json#gelistirme/uyari/yakalama/oran/deger*100-->'ydı. Ekrana yeni uyarı eklenmedi; kalan yol ve belirsizlik göstergesi (ADR 0018) yerinde duruyor.
- **Neden yakalayamıyor?** Sistem haritasız yolda konumu iyi taşıyor, belirsizlik 25 m'yi ancak uzun yoldan sonra geçiyor. Yalnız eşleşmeye bakınca da eşleşmenin seyrek ama
  yeterli olduğu yerler yanlış alarm veriyor. İki durumu bu iki sinyal ayırmıyor.

Yeni bölgelerin sayısı çok az (3<!--=faz18_uzun_ucus.json#yeni/yer--> yer, koşul başına tek uçuş); oradaki oranlar kanıt değil, çelişki olmadığını gösterir.
