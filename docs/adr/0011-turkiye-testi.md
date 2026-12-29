# 0011 Türkiye testi nasıl ölçülecek

Tarih: 29 Aralık 2026. Ölçümden önce yazıldı.

## Ne ölçülecek

Yedi mozaik, dört grup (Antakya çevresi 4, Kahramanmaraş, İslahiye, Osmaniye). Elde yalnız deprem **öncesi** haritalar var; Maxar'ın
deprem sonrası görüntüsü indirilmedi. Bu yüzden test yalnız şunu sorar: donmuş sistem, depremden önceki haritayla nasıl davranıyor?
Onarım ve güncel harita karşılaştırması Türkiye'de ölçülmez.

- Eşleştirici ALIKED + LightGlue, ayarlar geliştirmedeki gibi. Güven paketi ana tablodaki 16 geliştirme grubunun hepsiyle eğitilir; Türkiye verisi
  eğitime, ayara ya da eşik seçimine girmez.
- Tek kare: bölge başına aynı sayıda kare, 25 m başarı, kabul (hata sınırı ≤ 25 m), yanlış güven, koşullu yanlış güven.
- Uçuş: 800 m, beş yöntem; ilk 200 m yakınsama payıdır (Faz 3 ile aynı).
- Referansı ölçülemeyen harita ana tabloya girmez, ayrıca 50 m sınırıyla verilir (ADR 0002).
- Kenarı 2 km'yi aşan mozaiğin kutusunun ortasındaki 2×2 km kullanılır; bu yalnız Osmaniye'yi (31 km²) etkiler. Yer, görüntüye
  bakmadan seçildi.

- Sekizinci mozaik (narlica) hizalama aşamasında elendi: uydu görüntüsü mozaiğin %76'sını kaplıyor, geliştirme bölgelerinde
  uygulanan kural en az %90 istiyor. Karar konum bulma çalıştırılmadan, geliştirmedeki kuralla verildi.

## Beklenti

ADR 0001'deki gibi: eski haritada kullanılabilirlik düşer, yanlış güven afet yaşamamış geliştirme gruplarındakinden yüksek olur
(oradaki değerler: kullanılabilirlik 0,524, yanlış güven 0,003).

## Kurallar

- Kod etiketlenir, sonra bir kez ölçülür. `scripts/sakli_turkiye.py` etiketsiz ya da değiştirilmiş kodla ve sonuç dosyası varken çalışmaz.
- Yarıda kalan koşu, bitmiş bölgeyi yeniden ölçmeden sürer.
- Sonuç ne olursa olsun yazılır; sonrasında yöntem ya da eşik değiştirilmez.
- Dört grup olduğu için raporda aralık kullanılmaz, grup değerleri tek tek yazılır.

## Bağımsız inceleme (Gemini), ölçümden önce

On bulgunun hepsi işlendi. Önemlileri: betik artık bütün bölgeler hazır değilse, eğitim verisi 16 grup değilse ya da saklı veri içeriyorsa
başlamıyor; erişim günlüğü yarıda kalan koşunun sürmesini engellemiyor; uçuş sonucu da grup grup yazılıyor; kabul sayısı oranın yanında
duruyor (birkaç karelik paydadan çıkan yüzde yanıltmasın diye); ara sonuçlar etikete göre ayrı klasörde.

## Sonuç (29 Aralık 2026)

Etiket `turkiye-testi-oncesi`, kaynak `results/faz8_turkiye.json`. Bir kez koşuldu, yarıda kalmadı. Sonrasında yöntem ve eşik değişmedi.

| Yer | 25 m içinde bulunan kare | Kabul edilen kare | Kabul edilen / bütün kare | Güvenip yanıldığı (bütün kareler içinde) | Güvenip yanıldığı (kabul edilenler içinde) | Uçuş boyunca 25 m içinde |
|---|---|---|---|---|---|---|
| Antakya çevresi | %76,6<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/basari/deger*100--> | %76,6<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kabul/deger*100--> | 151<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kabul_sayisi--> / 197<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kare--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/yanlis_guven/deger*100--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kosullu_yanlis_guven/deger*100--> | %100,0<!--=faz8_turkiye.json#ucus/gruplar/tr-antakya/filtre_guvenli/basari_25/deger*100--> |
| İslahiye | %75,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/basari/deger*100--> | %75,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kabul/deger*100--> | 45<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kare--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/yanlis_guven/deger*100--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kosullu_yanlis_guven/deger*100--> | %100,0<!--=faz8_turkiye.json#ucus/gruplar/tr-islahiye/filtre_guvenli/basari_25/deger*100--> |
| Kahramanmaraş | %31,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/basari/deger*100--> | %25,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kabul/deger*100--> | 15<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kare--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/yanlis_guven/deger*100--> | %0,0<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kosullu_yanlis_guven/deger*100--> | %92,5<!--=faz8_turkiye.json#ucus/gruplar/tr-maras/filtre_guvenli/basari_25/deger*100--> |
| Osmaniye | %76,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/basari/deger*100--> | %78,3<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kabul/deger*100--> | 47<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kare--> | %1,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/yanlis_guven/deger*100--> | %2,1<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kosullu_yanlis_guven/deger*100--> | %100,0<!--=faz8_turkiye.json#ucus/gruplar/tr-osmaniye/filtre_guvenli/basari_25/deger*100--> |
| **Dört yerin ortalaması** | %65,0<!--=faz8_turkiye.json#tek_kare/eski/tum/basari/deger*100--> | %63,7<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul/deger*100--> | 258<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul_sayisi--> / 377<!--=faz8_turkiye.json#tek_kare/eski/tum/kare--> | %0,42<!--=faz8_turkiye.json#tek_kare/eski/tum/yanlis_guven/deger*100--> | %0,53<!--=faz8_turkiye.json#tek_kare/eski/tum/kosullu_yanlis_guven/deger*100--> | %98,1<!--=faz8_turkiye.json#ucus/tum/filtre_guvenli/basari_25/deger*100--> |

- **Beklenti doğrulanmadı.** Kabul %63,7<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul/deger*100--> (beklenen: %52,4'ün altı). Yanlış güven %0,42<!--=faz8_turkiye.json#tek_kare/eski/tum/yanlis_guven/deger*100-->, yani Osmaniye'de tek kare; %0,3'ün üstünde
  görünse de bir kareyle hüküm verilemez.
- **Zayıf yer Kahramanmaraş.** Karelerin yalnız %31,7<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/basari/deger*100-->'i bulundu, uçuşta karelerin %6,5<!--=faz8_turkiye.json#ucus/gruplar/tr-maras/filtre_guvenli/hata_50_ustu/deger*100-->'i 50 m'den çok yanıldı. Neden olduğu
  araştırılmadı: test bir kez içindi, sonuca bakıp ayar aramak onu geliştirme verisine çevirirdi.
- Bir önceki harita (Eylül 2021) iki yerde ölçülebildi: 25 m içinde %70,1<!--=faz8_turkiye.json#tek_kare/cok_eski/tum/basari/deger*100-->, kabul %68,3<!--=faz8_turkiye.json#tek_kare/cok_eski/tum/kabul/deger*100-->. Yerler farklı olduğu için üstteki tabloyla
  karşılaştırılmaz.
- Referansı ölçülemeyen tek harita (Turunçlu, 2021) 50 m sınırıyla: %73,3<!--=faz8_turkiye.json#olculemeyen/cok_eski/tum/basari/deger*100-->.
- **Plandan sapma:** "bölge başına aynı sayıda kare" tutmadı. narlica-ortaokul 8 hektardan küçük olduğu için 60 yerine 17 kare verdi ve 800 m'lik
  uçuşa sığmadı; turunclu-armutlu uçuşta 93 yerine 43 kare verdi. Kare üretme kuralı geliştirmedekiyle aynıydı, elle seçim yapılmadı.
- **Harita sanılandan az değişmişti:** yedi mozaiğin beşinde uyan pay en az 0,68. Beklentinin tutmamasının bir nedeni bu olabilir.
- **Filtre:** güvene göre ağırlık veren filtre 25 m başarısında sade filtreyle aynı çıktı; Osmaniye'de ortanca hatası daha büyüktü.
