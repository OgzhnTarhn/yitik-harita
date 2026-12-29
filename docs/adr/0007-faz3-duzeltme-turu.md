# ADR 0007: Faz 3 kapısı ALIKED ile tutmadı, tek düzeltme turu

Tarih: 28 Aralık 2026. Aşağıdaki karar kuralı, düzeltme denemesi koşulmadan yazıldı. Kapı ölçütü (ADR 0001) değişmedi.

## Ne görüldü

Değişmemiş sayılan bölgelerde eski haritayla ALIKED + LightGlue: medyan hata 2,4 m (sınır 15 m, tuttu), 25 m içinde başarı %56
(sınır %70, **tutmadı**). Kenya, Gambiya ve Florida'da başarı %70-100; Nepal, Filipinler ve us-hoyt'ta %17-52.

Başarısız kareler, gerçek yerlerindeki haritayla yan yana konup gözle incelendi:

| Yer | Neden | Tür |
|---|---|---|
| np-lamatar | Uydu görüntüsü neredeyse siyah (60 m'lik bloklarda parlaklık sapması 8, öteki haritalarda 13-55) | Veri hazırlığımın kusuru |
| np-kharipati | Haritada bulut | Gerçek |
| us-hoyt | Haritada olmayan bir fabrika binası | Gerçek değişim; afet görmemiş ama "değişmemiş" değil |
| ph-mapulang, ph-bagong | Gri tonlu, eğik çekilmiş harita; sık ve kendini yineleyen çatı dokusu | Gerçek |

Ayrıca karelerin kabaca üçte birinde doğru yere 60 m'den yakın parça ilk beş aday arasında yok. Eksen, ölçek ya da kayma hatası
bulunmadı: drone'un kendi mozaiğinde aynı kod 1,6 m medyan hata veriyor.

## Düzeltme denemesi

Eski haritası ölçülebilen bütün geliştirme bölgelerinde, ilk 12 karede üç görüntü işlemi, ikişer aday sayısıyla (5 ve 10):

- düz: şimdiki hâl
- harita: yalnız haritada yerel kontrast eşitleme (CLAHE, 60 m ızgara, kırpma 4)
- ikisi: haritada ve karede yerel kontrast eşitleme

## Karar kuralı

Ölçü, bütün grupların 25 m başarısının grup ortalaması.

1. Görüntü işlemi, düz hâli en az 0,03 geçerse alınır. "ikisi" ancak "harita"yı da 0,02 geçerse seçilir, çünkü motora iş ekler.
2. 10 aday ancak 5 adayı en az 0,05 geçerse alınır, çünkü kare başına süreyi iki katına çıkarır.
3. Seçilen hâlle bütün Faz 3 yeniden koşulur ve kapı bir kez daha ölçülür. Tutmazsa olduğu gibi yazılır, başka tur yapılmaz.

LoFTR ve RoMa seçilen hâlle koşulur. Kapı ADR 0001'deki gibi en iyi eşleştiriciyle okunur.

Ayar geliştirme bölgelerinde seçildiği için geliştirme sonucu biraz iyimserdir. Türkiye verisine bakılmadı.

## Sonuç (28 Aralık 2026)

Kaynak: `results/faz3_duzeltme.json`, bütün gruplarda 25 m başarısının grup ortalaması.

| Hâl | 5 aday | 10 aday |
|---|---|---|
| düz | %53,2 | %57,4 (fark +4,2 puan) |
| harita | %44,7 (fark -8,5 puan) | %49,8 |
| ikisi | %41,9 (fark -11,3 puan) | %48,6 |

**Kurala göre hiçbiri alınmadı.** Kontrast eşitleme zarar verdi; np-lamatar'da da işe yaramadı. Yani "harita karanlık olduğu için
bulunamıyor" açıklamam yanlıştı, eşleştirici zaten koyu görüntüyle baş ediyor. 10 aday gerçekten yardım ediyor, ama yazılı eşiğin
(5 puan) altında ve süreyi iki katına çıkarıyor.

Ayar değişmediği için ilk ALIKED sonuçları geçerlidir. Kapının son hükmü LoFTR ve RoMa koşulunca verilir.

## Son hüküm (29 Aralık 2026)

Dokuz grup, 16 bölge, 914 kare, eski harita. Ortancanın iki okuması da yazılı; kural RoMa'nın toplu sonucu görülmeden önce yazıldı (KARARLAR 30).

| Eşleştirici | 25 m içinde | Ortanca, bütün kareler | Kare başına p95 (Python) |
|---|---|---|---|
| ALIKED + LightGlue | %55,9<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100--> | 2,40<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/medyan_hata_m--> m | 0,9<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/sure_p95_s--> s |
| LoFTR | %64,0<!--=faz3_tek_kare.json#eslestiriciler/temiz/loftr/kontrol/eski/basari_25/deger*100--> | 3,15<!--=faz3_tek_kare.json#eslestiriciler/temiz/loftr/kontrol/eski/medyan_hata_m--> m | 2,3<!--=faz3_tek_kare.json#eslestiriciler/temiz/loftr/kontrol/eski/sure_p95_s--> s |
| RoMa | %73,5<!--=faz3_tek_kare.json#eslestiriciler/temiz/roma/kontrol/eski/basari_25/deger*100--> | 2,83<!--=faz3_tek_kare.json#eslestiriciler/temiz/roma/kontrol/eski/medyan_hata_m--> m | 4,8<!--=faz3_tek_kare.json#eslestiriciler/temiz/roma/kontrol/eski/sure_p95_s--> s |

**Kapı RoMa ile tuttu.** Ortanca grup ortalamasında da 7,9<!--=faz3_tek_kare.json#kapi/medyan_grup_m--> m (sınır 15 m). Üç şey bu hükmü zayıflatır:

- Başarının %95 aralığı %61,1<!--=faz3_tek_kare.json#kapi/basari_25/alt*100--> – %86,4<!--=faz3_tek_kare.json#kapi/basari_25/ust*100-->; %70 sınırı aralığın içinde.
- Dokuz yerin dördünde başarı %60'ın altında (Nepal'de iki yer, Filipinler, Denver).
- Hata sınırı, onarım, C++ motoru ve demo ALIKED + LightGlue ile yapıldı. O eşleştirici bu kapıyı tek başına **tutmuyor**. RoMa kare başına
  yaklaşık beş kat yavaş; hedeflenen hızda uçuşta kullanılamaz ve onun için hata sınırı ayarlanmadı.
