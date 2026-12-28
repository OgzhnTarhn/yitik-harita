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

## Ek 2: düşen çiftlerin yerine Canoas 28 Mayıs uçuşu (28 Aralık 2026)

Aynı kural koşu sırasında iki çift daha düşürdü: **crawford** (iki uçuş dar bir şeritte örtüşüyor, onarılan yere 0 kare düşüyor) ve
**ruai-ward-yeni** (5 kare). Afet tarafında yalnız asheville kaldı.

OpenAerialMap'te elimizdeki 20 değişmiş bölgenin hepsi için tekrar uçuş arandı. Örtüşmesi yeterli ve renkli tek aday, Canoas'ın
28 Mayıs 2024 uçuşu (CC-BY 4.0): 25 ve 26 Mayıs uçuşlarının alanını kaplıyor. İki çift eklendi:

| Ad | A | B | Tür |
|---|---|---|---|
| canoas-25-28 | br-canoas-25 | ikinci/br-canoas-28 | afet |
| canoas-dogu-28 | br-canoas-dogu | ikinci/br-canoas-28 | afet |

- Bu karar yazıldığında onarılmış haritayla alınmış hiçbir sonuç görülmemişti. Görülen tek sayı, asheville'in **onarımsız** ölçümüdür
  (25 m başarı 0,38).
- Yeni uçuş yalnız bu deneyde kullanılır. Faz 3 ve Faz 4 tablolarındaki bölge kümesi değişmez.
- İki çift aynı coğrafi gruptandır ve tek grup sayılır. Uçuşların arası 2-3 gündür; Asheville'deki altı aylık arayla aynı şey değildir.
- Kabul ölçütleri, yama kapısı ve sabitler aynıdır. Yeni çiftler kural ya da referans koşulunu geçemezse onlar da düşer.
