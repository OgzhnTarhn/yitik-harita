# ADR 0015: Gerçek kamera karesiyle ilk ölçüm (VPAIR)

31 Aralık 2026. Bu dosya ölçümden **önce** yazıldı.

## Neden

Bugüne kadarki bütün kareler drone mozaiklerinden benzetilmiş kamerayla kesildi. Yer düz sayıldı; hareket bulanıklığı, lens ve yan yatan
bina yok. Benzetimin ne kadar iyimser olduğu bilinmiyor.

## Veri

[VPAIR örnek paketi](https://zenodo.org/records/6473989), CC BY 4.0: hafif bir uçaktan Ekim 2020'de çekilmiş 200 ardışık kare, konumları ve aynı
konumlardan üretilmiş referans görüntüleri (Bonn'un güneyi, yaklaşık 9 km'lik tek uçuş). Kareler geliştirmede hiç kullanılmadı.

- **Harita**, referans görüntülerinden kurulur: her biri kendi derinlik dosyasıyla yere oturtulur ve tek bir mozaikte birleştirilir. Harita
  yaz görüntüsü, uçuş sonbahar.
- **Kamera ölçeği**, ardışık referans görüntülerinin birbirine göre kaymasından hesaplandı: 758 piksel, iki eksende de aynı. Uçuş karelerinin
  sonucuna bakılmadı.

## Nasıl ölçülür

- Sistem **olduğu gibi** kullanılır: ALIKED, 5 aday, 300 m arama, aynı eşikler. Güven paketi 19 geliştirme grubunun hepsiyle eğitilir,
  Türkiye testindeki gibi. Bu veriye göre hiçbir ayar yapılmaz.
- Ölçüm gürültüsü benzetimdekiyle aynı üretilir: başlangıç en çok 200 m uzak, pusula ±10°, yükseklik ±%5, eğim 0,7°. Eğimin kendisi gerçektir.
- Yükseklik farkı (300 m, benzetimde 80-120 m) yalnız kamera modeli ve ölçülen yükseklikle karşılanır.
- Konumu verilmiş 199 kare **bir kez** ölçülür (200. karenin konumu pakette yok). Eğim ve yön işaretleri, ölçümden önce beş karede gerçek konumla karşılaştırılarak doğrulanır; doğrulanmazsa ölçülmez.

**Doğrulama sonucu (ölçümden önce).** En çok yatan, en çok öne eğilen, ilk, orta ve son kare gerçek konumlarında haritayla karşılaştırıldı. Paketin
eğim tanımı bizimkinden yalnız yatış açısının işaretinde ayrılıyor. O düzeltilince beş karenin hepsi 3,3 m'den yakına oturdu; diğer yedi biçim en az
bir karede 42 m'den çok kaydı.

## Yazılacaklar ve beklenti

Başarı eşiği konmadı; bu bir kapı değil, benzetimin sınaması. Yazılacaklar: 25 m içinde bulunan kare, kabul edilen kare, güvenip yanıldığı kare,
kaybın nedeni (arama, eşleştirme, seçim).

| Ölçü | Benzetimde (değişmemiş yer, eski harita) | Beklenti |
|---|---|---|
| 25 m içinde bulunan kare | %55,9<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100--> | %30 ile %50 arası |
| Kabul edilen kare | %52,4<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/kontrol/25/kullanilabilirlik*100--> | %20 ile %45 arası |
| Güvenip yanıldığı kare | %1'den az | %3'ten az |

Beklentinin nedeni: mevsim farkı, kare içinde yaklaşık 80 m yükseklik farkı (sistem yeri düz sayıyor) ve benzetimden büyük yatış açıları.

## Bu ölçümün taşımadığı anlam

- Uçak 300 metreden yüksekte uçuyor; sonuç doğrudan alçak uçan bir drone'a genellenemez.
- Tek uçuş, tek yer. Kareler birbirine komşu, yani 199 bağımsız kanıt değil.
- **Harita yalnız uçuş yolunun çevresinde yaklaşık 300 m genişliğinde bir şerit.** Yanlış aday sayısı normalden az, bu yüzden arama gerçekte
  olacağından kolaydır.

## Sonuç (31 Aralık 2026): beklenti doğrulanmadı

Tek koşu, `results/faz12_vpair.json`.

| Ölçü | Beklenti | Sonuç |
|---|---|---|
| 25 m içinde bulunan kare | %30 ile %50 arası | %95,5<!--=faz12_vpair.json#kareler/basari/deger*100--> (190<!--=faz12_vpair.json#bulunan--> / 199<!--=faz12_vpair.json#kareler/kare-->) |
| Kabul edilen kare | %20 ile %45 arası | %93,5<!--=faz12_vpair.json#kareler/kabul/deger*100--> (186<!--=faz12_vpair.json#kabul_sayisi-->) |
| Güvenip yanıldığı kare | %3'ten az | 0<!--=faz12_vpair.json#yanlis_guven_sayisi--> |

- Hata ortancası 4,9<!--=faz12_vpair.json#kareler/medyan_m--> m. Kaybın nedeni: eşleştirme %4,0<!--=faz12_vpair.json#neden/esleme*100-->, arama %0,5<!--=faz12_vpair.json#neden/arama*100-->, seçim %0,0<!--=faz12_vpair.json#neden/secim*100-->.
- Bulunamayan dokuz kare: su 12<!--=faz12_vpair.json#ortu/su/kare--> karede 5, tarla 19<!--=faz12_vpair.json#ortu/tarla/kare--> karede 4. Yerleşim ve ormanda kayıp yok.
- **Sonuç fazla iyi göründüğü için sızıntı arandı, bulunmadı.** Harita başka bir çekimden: ağaçlar yazın yeşil, uçuşta sararmış. Haritanın yer bilgisi hava
  fotoğrafından geliyor. Hiçbir şey ölçmeden, yalnız başlangıç tahminiyle 25 m içinde kalma olasılığı %1,6<!--=faz12_vpair.json#yalniz_baslangic_tahmini*100-->.
- **Neden bu kadar kolay?** Üç aday var, payları ölçülmedi. Birincisi harita: makaleye göre 2019-2021 arasında çekilmiş hava fotoğrafı; bizim haritalarımız ise uydu
  görüntüsü. İkincisi yükseklik: uçak 300 m'de, benzetimde 80-120 m; kare haritayla karşılaştırılan 160 m'lik alanı neredeyse tamamen dolduruyor. Üçüncüsü dar şerit: arama
  alanında ortanca 69<!--=faz12_vpair.json#aday_havuzu_ortanca--> aday var, dolu bir alanda yaklaşık 113 olurdu.
- **Bu yüzden ölçüm asıl soruyu yanıtlamadı.** Benzetimin ne kadar iyimser olduğu hâlâ bilinmiyor. Bunun için aynı yerde uydu haritası ve alçak uçuş gerekir.
  Bilinen şu: gerçek lens, arazi yüksekliği ve 16<!--=faz12_vpair.json#en_buyuk_yatis_derece--> dereceye varan yatış yöntemi bozmadı.
