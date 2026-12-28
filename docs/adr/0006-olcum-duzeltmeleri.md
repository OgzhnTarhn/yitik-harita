# ADR 0006: Bağımsız incelemeden sonra ölçüm düzeltmeleri

Tarih: 28 Aralık 2026. Faz 4 ve Faz 5 ölçülmeden önce yazıldı. Yarım kalmış Faz 3 verisiyle özet betiklerinin çalıştığı bir kez
denenmişti; çıkan ara sayılar görüldü ve silindi, aşağıdaki kararlar onlara göre verilmedi. Kabul ölçütleri (ADR 0001) değişmedi.

## Neden

Ölçüm kodunu yazmayan bir model kodu salt okuma kipinde inceledi. Her bulgu koda bakılarak denetlendi.

## Kabul edilen düzeltmeler

| Konu | Yanlış olan | Düzeltme |
|---|---|---|
| Referans belirsizliği | `u_ref`, alanın uydurulduğu bloklarda ölçülüyordu; ADR 0001 "bağımsız fark" diyor | Her blok dışarıda bırakılarak yeniden ölçüldü (`results/faz2_capraz.json`). Hiçbir harita ve çift 8,3 m sınırını aşmadı, küme değişmedi. Raporda bu değer kullanılır |
| Risk-kapsama alanı | Eşit puanlı karelerde tam sayı olan eşleşme sayısı cezalanıyor, öğrenilmiş model kayırılıyordu | Eşit puanlar rastgele sıralanmış sayılır, beklenen alan alınır |
| Aday seçimi | Eşit iç noktada güven kodu listedeki ilk adayı, konum kodu artığı küçük olanı seçiyordu | Python ve C++'ta artığı küçük olan |
| Uçuş özeti | Medyan bütün karelerde, %95'lik değer yalnız cevaplılarda hesaplanıyordu | İkisi de cevaplı karelerde, cevap oranı yanında |
| Ölçülemeyen haritalar | Kabul eşiği aynı grubun başka haritasını görebiliyordu | Grubun dışarıda bırakılmış eşiği |
| Neden ayrımı | Yalnız güçlü tabana karşı sınanıyordu; elle kural, elenen sınıfı da tahmin ediyordu | İki taban ayrı ayrı; elenen sınıf tahmin edilmez |
| Onarım özeti | Afet ve kontrol çiftleri tek ortalamadaydı, koşullu yanlış güven yoktu | Ayrı ayrı verilir, farkları yazılır. Kapı ADR 0001'deki gibi bütün gruplarda kalır |
| Zehirleme | Yanlış kareye eski sınırı veriliyordu; geniş sınırlı kare üst üste binmede ezildiği için zarar küçük görünebilirdi | Bütün karelere 5-25 m arası rastgele sınır; zehirli kare temiz kadar emin görünür |

## Faz 5 öncesinde sabitlenen seçimler

- Güven paketi yalnız **eski harita** karelerinden, ölçülen grup dışarıda bırakılarak kurulur. Önceki taslak güncel haritayı da
  katıyordu; bu, sınırı olduğundan dar yapabilirdi.
- Onarım kapıları: hata sınırı ≤ 25 m; en az 2 tutarlı komşu ölçüm ve yol belirsizliği ≤ 5 m; çevreyle kayma ≤ 6 m, tepe oranı ≥ 1,10;
  belirsiz kare 130 m içindeki komşuların çoğunluğuna uyar. Bu sayılar akıl yürütmeyle seçildi, sonuçlara bakarak
  değiştirilmeyecek.

## Kabul edilmeyen bulgular

- *Çevre denetiminde negatif dilim:* parça, karenin serildiği alanla aynı merkezli ve en az onun kadar büyük kesildiği için başlangıç
  sırası negatif olamaz.
- *Odometri harita çerçevesine taşınmalı:* harita gerçekten yer yer esnektir ve gerçek odometri bunu bilmez. Fark bilerek duruyor.
- *Neden ayrımında grup ağırlıklı F1:* ADR 0005 ana sayıyı tanımlamıştı, değiştirilmedi.

## Kalan zayıflıklar

Bölgeler gerçekte değiştirilebilir değildir; iç içe dışarıda bırakma, konformal sınırı kuramsal olarak gevşetir. En çok değişen
yerlerde referans ölçülemediği için ana sonuçlar iyimserdir. "Görüntü bozuk" sınıfı yapay bozulmadan gelir.

## Ek: zehirleme deneyinin boyu (28 Aralık 2026, zehirleme koşulmadan)

Çift başına 14 koşul, 3 politika ve 60 kare yaklaşık 2.500 kare eder; bütün çiftler üç saati bulur. İkinci uçuş bu aşamada ilk 30
kareyle ölçülür. Koşullar ve politikalar aynı kalır. Bir koşulda aynı kareleri aynı konumla yazan iki politika aynı haritayı verdiği için bir kez
ölçülür. Bedeli: çift başına oranlar 3,3 puanlık adımlarla değişir, küçük farklar okunmaz.
