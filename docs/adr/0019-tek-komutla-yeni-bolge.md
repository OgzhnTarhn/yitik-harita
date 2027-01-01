# ADR 0019: Tek komutla yeni bölge

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Neden

Demo tek bir bölgeyle geliyor. Yeni bir yer eklemek için birkaç komutu elle sırayla çalıştırmak ve dosya adlarını bilmek gerekiyor; başkası bunu yapamaz.

## Karar

`scripts/bolge_ekle.py HARITA MOZAIK CIKTI` iki GeoTIFF alır ve demoda açılan bir paket yazar: ortak ızgaraya koyar, aradaki kaymayı ölçer, ilk uçuşu
mozaikten benzetip haritada konumlar, değişen alanları çıkarır. Model ve eşikler değişmez; komutun bölgeye göre ayarı yoktur.

- **Hizalama güvenilir değilse durur.** Kural bütün projedeki kuralın aynısıdır (ADR 0002); gevşetilmez. Komut nedenini söyler ve 2 koduyla biter.
- Aynı yeri göstermeyen, çok kaba, konum bilgisi olmayan ya da bulutlu görüntü de nedeni söylenerek geri çevrilir.
- **Paket tek mozaikten yapıldığını söyler.** İlk ve ikinci uçuş aynı görüntüden üretildiği için onarımın yararı bu pakette olduğundan iyi görünür;
  buradan onarım sonucu çıkarılmaz.

## Ölçüm

**Bölgeler.** Görüntüye bakılmadan, yalnız katalog bilgisiyle seçildi: OpenAerialMap'te CC BY 4.0 lisanslı drone mozaiği; piksel boyu en çok 0,3 m; kısa
kenarı en az 300 m, uzun kenarı en çok 6 km; ortasında mozaikten eski, en çok %20 bulutlu Maxar açık veri görüntüsü var; projede kullanılmış bütün
yerlerden en az 3 km uzakta; Türkiye değil. Kurala uyan mozaik sayısı 8 (bir de görüntü değil yükseklik modeli var, o sayılmadı). Hepsi ölçülür, liste
`configs/yeni_bolgeler.json`.

**Harita** mozaikten önceki en yeni tarihtir. Büyük mozaiklerde ortadaki 1,6 km'lik pencere indirilir.

## Ölçüt

| | Ölçüt |
|---|---|
| Açılan bölge | 8 bölgenin en az 4'ü, ölçüm başladıktan sonra kod değişmeden paket olur |
| Dürüst durma | Paket olmayan her bölge Python hatasıyla değil, anlaşılır bir nedenle durur |
| Açılan paket çalışır | Her paket demo sunucusunda açılır; biri C++ motoruyla da uçurulur |
| Süre | Bölge başına bu bilgisayarda en çok 10 dakika |

Bir bölge Python hatası verirse o bölge "açılmadı" sayılır; hata sonra düzeltilse de ilk sonuç yazılır.

## Yan kullanım

Hizalanan bölgeler, sonraki fazlarda (arama, uzun uçuş, harita sağlığı) **görülmemiş yer** olarak kullanılır. Hiçbir ayar bu bölgelere bakılarak
seçilmez.

## Sonuç (1 Ocak 2027)

| Ölçüt | Sonuç | |
|---|---|---|
| Açılan bölge, en az 4 | 5<!--=faz23_yeni_bolge.json#acilan--> | tuttu |
| Açılmayanlar anlaşılır nedenle durur | 3<!--=faz23_yeni_bolge.json#anlasilir_durma--> / 3, Python hatası 0<!--=faz23_yeni_bolge.json#python_hatasi--> | tuttu |
| Açılan paket demo sunucusunda açılır | 5<!--=faz23_yeni_bolge.json#sunucuda_acilan--> / 5; bütün onarımlar onaylanıp harita kuruldu | tuttu |
| Bölge başına en çok 10 dakika | en uzunu 9<!--=faz23_yeni_bolge.json#en_uzun_dk--> | tuttu |

- Duranlar: Atlanta (mozaiğe 3 kare sığıyor), Kentucky ve Jamaika'daki ikinci yer (harita mozaiğin %90'ını kaplamıyor).
- **Açılması haritanın iyi olduğunu göstermiyor.** Haiti'de 338<!--=faz23_yeni_bolge.json#bolgeler/3/kare--> karenin 8<!--=faz23_yeni_bolge.json#bolgeler/3/guvenilir--> tanesi, Marikina'da 25<!--=faz23_yeni_bolge.json#bolgeler/4/kare--> karenin 3<!--=faz23_yeni_bolge.json#bolgeler/4/guvenilir--> tanesi güvenilir bulundu; komut bunu yalnız ara
  satırda söylüyordu. Ölçümden **sonra** eklendi: karelerin yarısından azı bulunduysa komut ve ekran bunu açıkça yazar. Ölçütleri etkilemez.
- Ölçümden sonra düzeltilen ikinci şey: demo sunucusunun ortak alanında başka bir bölgenin onarım onayı kalabiliyordu, çünkü kimlikler her pakette
  `o1`'den başlıyor. Onay artık onarımın yeriyle birlikte eşleşiyor.
- Açılan paketlerden biri (Jamaika, Montego Bay) `PAKET=... docker compose up` ile, C++ motoru işlemcide çalışırken açıldı ve canlı uçuş başlatıldı. İki kare uçuruldu, ikisinde de
  konum geldi. Bu, zincirin uçtan uca çalıştığını gösterir; başarı oranı değildir.
