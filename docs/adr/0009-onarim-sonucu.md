# ADR 0009: Onarımın sonucu

Tarih: 28 Aralık 2026. Kaynak: `results/faz5_onarim.json`. Ölçütler ADR 0001'de, çiftler ADR 0004'te ölçümden önce yazıldı.

## Hüküm

**Kapı tuttu.** Altı çift, dört coğrafi grup; ikinci uçuşun kareleri eski haritada ve onarılmış haritada ayrı ayrı ölçüldü.

| Ölçüt (üç kapılı onarım) | Sınır | Ölçülen | Grup aralığı (%95) |
|---|---|---|---|
| 25 m başarı artışı | > 0 | +0,204 (0,626 → 0,830) | 0,122 – 0,286 |
| Yanlış güven artışı | ≤ 0,02 | -0,001 | -0,015 – 0,013 |
| Zarar | ≤ 0,05 | 0,013 | 0,000 – 0,025 |

Çift çift bakınca biri kazanmadı: ruai-ward-chokka eski haritada zaten %100'dü.

## Bu kazanç ne değildir

- **Değişime özgü yarar gösterilemedi.** Kontrol çiftleri +0,286, afet çiftleri +0,122 kazandı; fark -0,163. Hiçbir şeyin değişmediği
  yerde de kazanç olduğuna göre, payın çoğu yeni yamanın aynı tür drone görüntüsü olmasından geliyor. Canoas'ta eski harita zaten
  %87-90 başarılı olduğu için kazanacak yer de azdı; bu, farkın bir bölümünü açıklar ama ölçülmedi.
- Afet tarafı iki yerdir (Asheville +0,133, Canoas +0,111). Genelleme yapılamaz.

## Kapıların bedeli ve karşılığı

| Politika | Başarı artışı | Zarar | 25 m kaymış %20'lik blokta zarar | Bütün uçuş 25 m kaymışsa | Bütün uçuş 50 m kaymışsa |
|---|---|---|---|---|---|
| Yalnız hata sınırı | +0,271 | 0,003 | 0,208 | 0,431 | 0,883 |
| Üç kapı | +0,204 | 0,013 | 0,000 | 0,067 | 0,284 |

Hata yokken üç kapı daha kötüdür: daha az yere yazar. Karşılığı, konumu yanlış bir uçuşun haritayı bozmasını sınırlamasıdır. Koruma tam
değildir. Çevre denetimi 30 m'ye kadar arar; 50 m'lik ortak kaymada az sayıda kare (%8) geçer ve o kadarı bile yanlış güvene yeter.

**Karar:** varsayılan üç kapı, son söz kullanıcının onayı. Arama penceresi sonuca bakıp büyütülmedi; bu, sonraki iş olarak yazıldı.

## Bağımsız inceleme (Gemini) sekiz bulgu

Düzeltilen: aynı gruptaki çiftler artık kare kare birleştiriliyor (ADR 0001 "önce grup içi oran" diyor; sayılar en çok 0,003 oynadı);
iki gruplu alt kümelerde güven aralığı yerine grup değerleri yazılıyor; yanlış güven, koşullu yanlış güven ve kullanılabilirlik her
tabloda birlikte.

Kısıt olarak kabul edilen:

- Zehirleme, gerçek konuma 1,5 m gürültü eklenerek ve bütün kareler "güvenli" sayılarak kuruldu. Gerçek bir uçuşta sağlam komşu daha
  azdır; rastgele zehirlemedeki koruma bu yüzden iyimser olabilir. Yön ve irtifa bozulmadı.
- "Kapısız" politikada da üst üste binen yerde dar sınırlı kare öne geçer. Yani hata sınırının katkısı bu tabloda olduğundan küçüktür.
- Yalnız hata sınırı ile diğerleri arasında kare seçimi yanında konum kaynağı da değişir; ikisinin payı ayrılamaz.
- ruai-yeni-dandora3'te onaran uçuş ölçülen uçuştan bir gün **sonradır**. Kontrol çifti olduğu için sensör benzerliğini yine ölçer.
- İkinci uçuşun yalnız onarılmış alanın içine düşen kareleri ölçüldü; onarımın kenarında kazanç daha az olur.
- Beş çiftte iki uçuşun arası 1-19 gündür; yalnız Asheville altı aydan uzundur.
