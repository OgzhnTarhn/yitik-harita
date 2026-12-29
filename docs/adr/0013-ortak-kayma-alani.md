# ADR 0013: Harita hizalamada ikinci tur, ortak kayma alanı

Tarih: 30 Aralık 2026. 58 haritanın tam koşusundan önce yazıldı. ADR 0003 bu kapı için tek düzeltme turu tanımıştı ve kapı tutmamıştı.
Kullanıcı tutmayan hedeflerin yeniden denenmesini istedi. Bu yüzden yeni bir yöntemle ikinci tur açılıyor; ilk sonuç silinmiyor.

## Neden tutmamıştı

Eski yöntem her bloktan tek bir tepe seçiyor, sonra bloklar arasında uzlaşma arıyor. Dokusu zayıf ya da çok değişmiş haritada
tepeler birkaç metrelik kaymada bile yer değiştiriyor. Az blokta sabit ile eğimli alan arasında da sıçrama oluyor.

## Yeni yöntem

Blok başına tepe seçilmiyor. Eğimli tek bir kayma alanı, bütün blokların bağıntı yüzeylerinin toplamını en büyütecek biçimde
uyduruluyor (`src/yitik/ortak_kayma.py`). Eğime yumuşak bir ceza var, sabit alana geçiş sıçraması yok.

## Ölçüt

1. **Kapı aynı:** 1, 3, 5 ve 10 m'lik bilinen kaymanın dördü de en çok 1 m hatayla geri bulunmalı. Haritaların en az %90'ında, yani 58
   haritanın en az 53'ünde. Ölçülemeyen harita da paydada kalır.
2. **Yanında sıkı sayı da yazılır.** Bilinen kayma sınaması yalnız tutarlılığı ölçer: yanlış yere oturan bir yöntem de harita
   kaydırılınca aynı yanlışla kayabilir. Bu yüzden bloklar iki yarıya ayrılıp bağımsız çözülür. Farkın %90'lık değeri 8,3 m'yi aşan ya
   da ölçülemeyen harita sıkı sayıda geçmiş sayılmaz. Kapı tutup sıkı sayı %90'ın altında kalırsa ikisi yan yana yazılır.
3. Eski yöntemin kullanılabilir saydığı haritalarda iki alanın farkı da yazılır.

## Sınırlar

- Yöntem, hangi haritalarda kalındığı bilinerek tasarlandı ve bu yazılmadan önce 19 haritada denendi. Ayrı bir sınama kümesi yok.
  Ayar değerleri taranmadı, ilk seçilen değerler kaldı.
- Yayımlanan konum sonuçları eski referansla hesaplandı ve öyle kalır. Yeni alan onları değiştirmez.
- Türkiye verisi kullanılmaz. Başka tur yapılmaz.

## Sonuç: kapı tuttu, sıkı sayı %90'ın altında kaldı

| | Harita | Oran |
|---|---|---|
| Bilinen kaymanın dördü de en çok 1 m hatayla bulundu (kapı, sınır %90) | 54<!--=faz2_hizalama_ortak.json#kapi/gecen_harita--> / 58<!--=faz2_hizalama_ortak.json#kapi/harita_sayisi--> | **%93,1<!--=faz2_hizalama_ortak.json#kapi/gecen_oran*100-->** |
| Üstüne, bağımsız iki yarı da uyuştu (sıkı sayı) | 49<!--=faz2_hizalama_ortak.json#kapi/gecen_ve_yarilari_uyusan_harita--> / 58<!--=faz2_hizalama_ortak.json#kapi/harita_sayisi--> | %84,5<!--=faz2_hizalama_ortak.json#kapi/gecen_ve_yarilari_uyusan_oran*100--> |

- Eski yöntemin kullanılabilir saydığı haritalarda iki alanın farkı ortanca 0,5<!--=faz2_hizalama_ortak.json#kapi/eskiden_fark_medyan_m--> m, en çok 4,2<!--=faz2_hizalama_ortak.json#kapi/eskiden_fark_en_buyuk_m--> m.
- **Kapıda kalan dört harita:** br-cruzeiro-a (çok eski), fl-stonebridge, jm-crawford-b (eski), np-bukacho (eski).
- **Kapıyı geçip sıkı sayıda kalan beş harita:** br-cruzeiro-1'in iki haritasında yalnız 5 blok var, yarılar çözülemiyor. jm-crawford-b
  (güncel), np-bukacho (çok eski) ve np-lamatar'da yarılar 11-13 m ayrılıyor. Bu haritalarda yöntem tutarlı ama doğruluğu gösterilmiş değil.
- Bu yüzden sonuç "haritaların %93'ü 1 m doğrulukla hizalandı" diye **anlatılmaz**. Doğru cümle: bilinen kayma, haritaların %93'ünde 1 m
  içinde geri bulundu.
