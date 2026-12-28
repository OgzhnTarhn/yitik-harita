# ADR 0001: Kabul ölçütleri (ölçümden önce)

Tarih: 28 Aralık 2026. Bu dosya konum bulma ölçümü yapılmadan yazıldı ve commit edildi. Sonradan gevşetilmez; değişiklik gerekirse
yeni ADR açılır ve eskisi durur.

## Tanımlar

- **Hata:** tahmin edilen ile referans yatay konum arasındaki uzaklık, haritaya göre (bölge kayması düzeltilmiş).
- **Alarm sınırı (AL):** ana 25 m; ikincil 10 ve 50 m.
- **Başarı:** hata ≤ AL. Cevap vermemek başarı değildir.
- **Kabul:** sistem cevabını güvenilir ilan etti (hata sınırı PL ≤ AL, ya da güven puanı eşiği geçti).
- **Yanlış güven (ana ölçü):** kabul edilmiş ve hata > AL; **bütün** karelere bölünür.
- **Koşullu yanlış güven:** aynı olay, yalnız kabul edilenlere bölünür.
- **Kullanılabilirlik:** kabul edilen karelerin oranı. Üçü her zaman birlikte verilir.
- **Birim:** coğrafi grup (1 km'den yakın mozaikler tek grup). Önce grup içi oran, sonra grupların ortalaması. Güven aralığı grup
  yeniden örneklemesiyle (2000 tekrar, %95).
- **Zarar (kare düzeyi):** ikinci uçuşun karesi eski haritada kabul edilmiş-yanlış değilken, onarılmış haritada kabul edilmiş-yanlış
  oluyor. Zarar oranı = böyle kareler / ikinci uçuşun bütün kareleri.
- **Yarar (kare düzeyi):** eski haritada kabul edilmiş-doğru değilken onarılmış haritada kabul edilmiş-doğru oluyor.
- **Referans belirsizliği (u_ref):** bölge kayması düzeltildikten sonra kalan bağımsız farkın %90'lık değeri.

## Kapılar

| Faz | Ölçüt |
|---|---|
| 2 | Bilinen 1, 3, 5, 10 m kaymanın geri bulunma hatası, bölgelerin en az %90'ında ≤ 1 m. Ana değerlendirmeye u_ref ≤ 8,3 m olan bölgeler girer. Geliştirme kodunun saklı veriye erişimi testle engelli |
| 3 | Afet yaşamamış gruplarda en iyi eşleştiriciyle, cevap verilen karelerde medyan hata ≤ 15 m ve başarı (25 m) ≥ %70 |
| 4 | Bölge dışarıda bırakılarak, α = 0,20: grupların ortalama sınır aşımı ≤ 0,20 **ve** en kötü grupta ≤ 0,40 **ve** afet yaşamamış gruplarda kullanılabilirlik (PL ≤ 25 m) ≥ %50. Yalnız ortalamanın tutması başarı sayılmaz, çünkü aritmetik gereği tutar |
| 5 | Farklı tarihli ikinci uçuşta: başarı artışı > 0 **ve** yanlış güven artışı ≤ 0,02 **ve** zarar oranı ≤ 0,05. Grup sayısı az olduğu için çift çift de verilir |
| 6 | Bu dizüstünde kare başına p95 ≤ 500 ms, süreç belleği ≤ 2 GB; C++ ile Python konumu arasında medyan fark ≤ 0,5 m, %95'lik fark ≤ 2 m |
| 7 | Üç görev gerçek çıktılarla uçtan uca, WCAG 2.1 AA denetiminde ciddi bulgu yok, konsolda hata yok |

## Basitliğin üstünlüğü

Öğrenilmiş güven modeli, bölge dışarıda bırakılarak, risk-kapsama eğrisi altındaki alanda eşleşme sayısını geçer **ve** grup yeniden
örneklemesinde farkın %95 aralığı sıfırı içermezse seçilir. Aksi halde eşleşme sayısı ya da elle yazılmış kural kullanılır.

## Saklı test

Türkiye verisi Faz 8'e kadar yalnız kapsama, hizalama ve değişim oranı için kullanılır. Kod etiketlendikten sonra **bir kez** ölçülür.
Dört grup olduğu için sonuç betimleyicidir, garanti değildir. Ön beklenti (hipotez): eski haritada kullanılabilirlik düşer, yanlış
güven afet yaşamamış gruplardakinden yüksektir.
