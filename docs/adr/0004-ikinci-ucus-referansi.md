# ADR 0004: İkinci uçuşun referansı ve onarım çiftleri

Tarih: 28 Aralık 2026. Onarım deneyi hiç koşulmadan yazıldı.

## Sorun

Onarım deneyinde birinci uçuş (A) eski haritayı onarır, farklı tarihli ikinci uçuş (B) onarılmış haritada ölçülür. B'nin gerçek
konumunu harita çerçevesine taşımak için B'nin kaymasını bilmek gerekir. jm-crawford-b ve us-asheville'in eski uydu haritasına göre
kayması ADR 0002 kuralını geçemiyor. Bu ikisi, elimizdeki afet bölgesi çiftlerinin yarısından fazlası.

## Karar

1. B'nin eski haritaya göre kendi ölçümü kabul kuralını geçiyorsa o kullanılır (**doğrudan**).
2. Geçmiyorsa **zincir**: B mozaiği A mozaiğine hizalanır (iki drone görüntüsü, aynı kayma aracı, 0,5 m), sonra A'nın eski haritaya
   göre kayma alanı eklenir. Her halka ADR 0002 kuralını ayrı ayrı geçmeli; toplam belirsizlik karelerin toplamının köküdür ve
   8,3 m'yi aşamaz.
3. İkisi de olmuyorsa çift dışarıda kalır.
4. Zincirin tutarlılığı, iki yolun da kullanılabildiği çiftlerde ölçülür: iki yolun verdiği konum farkı raporlanır.

## Çiftler (A → B)

| Ad | A | B | Tür |
|---|---|---|---|
| crawford | jm-crawford-a | jm-crawford-b | afet |
| asheville | us-asheville-cap | us-asheville | afet |
| canoas | br-canoas-25 | br-canoas-dogu | afet |
| ruai-ward-yeni | ke-nijiru-ward | ke-nijiru-yeni | kontrol |
| ruai-ward-chokka | ke-nijiru-ward | ke-chokka | kontrol |
| ruai-yeni-dandora3 | ke-nijiru-yeni | ke-dandora-3 | kontrol |
| dandora | ke-dandora-2026 | ke-dandora-nisan | kontrol |
| valenzuela | ph-mapulang-ekim | ph-mapulang | kontrol |

ke-chereni'nin uydu haritası olmadığı için onun çifti çıkarıldı. Çiftler 6 gruptur; grup sayısı az olduğu için sonuçlar çift çift de
verilir ve güven aralığı bölge düzeyinde geniş çıkarsa olduğu gibi yazılır.

## Kontrol çiftlerinin rolü

Aynı sensörle çekilmiş yama, hiçbir şey değişmemiş olsa bile eşleştirmeyi kolaylaştırır. Kontrol gruplarındaki kazanç bu etkiyi ölçer.
Onarımın **değişime** özgü yararı, afet çiftlerindeki kazançtan kontrol çiftlerindeki kazanç çıkarılarak okunur.

## Ek: küçük örtüşmeler (28 Aralık 2026, deney koşulmadan)

Uçuşlar kurulurken kaç kare sığdığı sayıldı (yalnız geometri; hiçbir konum ölçülmedi). Kural: birinci uçuşta en az 10 kare, ikinci
uçuşta onarılan yere düşen en az 20 kare yoksa çift dışarıda kalır.

- **valenzuela** düşer: ph-mapulang-ekim 6 hektar ve girintili, hiçbir kare mozaiğin içine sığmıyor. Yönü çevirmek çözmez, ikinci
  uçuş da aynı mozaikten çekilir.
- **canoas** düşer: iki uçuş yalnız 104 m genişlikte bir şeritte örtüşüyor, birinci uçuşa 5 kare sığıyor.

Geriye 6 çift, 4 coğrafi grup kalır; bunların **yalnız ikisi afet çifti** (crawford, asheville). Bu sayıyla afet bölgelerinin geneli
için güven aralığı verilemez. Sonuç "bu iki yerde böyle oldu" diye okunur ve çift çift yazılır.
