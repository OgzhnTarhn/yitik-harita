# Plan (seçilen kapsama göre)

| Faz | İş | Çıktı |
|---|---|---|
| 2 | Ortak ızgara, referans kayması, benzetilmiş kamera, yörünge, grup ayrımı, saklı veri kilidi | `src/yitik/veri`, testler |
| 3 | DINOv2 ile aday bulma; SIFT, ALIKED+LightGlue, RoMa ile eşleme; yerçekimi hizalı 4 serbestlik dereceli konum; parçacık filtresi | Eski/güncel harita karşılaştırması |
| 4 | Güven puanları, üç hata sınırı, geçiş denemesi, neden ayrımı | Kapsama ve yanlış güven tabloları |
| 5 | Onarım katmanı, üç kapı, zehirlenme, ikinci uçuş | Yarar/zarar tabloları |
| 6 | ONNX + C++ motoru, Python eşliği, kapalı döngü benzetimi | Docker'da derlenen motor |
| 7 | Next.js arayüzü, gerçek çıktılar | Beş ekran |
| 8 | Dondurma, saklı test, inceleme, paketleme | Son rapor |

## Deney kurulumu (Faz 3-5 ortak)

- **Kare:** mozaikten iğne deliği kamera ile üretilir. İrtifa 80-120 m, eğim ±5 derece, rastgele yön, hafif bulanıklık, parlaklık ve
  JPEG. Yaklaşık 130 x 100 m yer alanı.
- **Sistemin bildiği:** pusula (±10 derece hata), eğim (±1 derece hata), irtifa (±%5 hata), 200 m'ye kadar yanlış bir ön konum.
- **Arama:** ön konum çevresinde 300 m; harita parçalarına bölünür, aday sıralaması DINOv2 ile, ilk 5 aday eşleştirilir.
- **Konum:** eğim bilgisiyle ışınlar yere düzeltilir, sonra x, y, irtifa ve yön RANSAC ile bulunur.
- **Aynı kare** hem eski hem (varsa) güncel uydu haritasıyla denenir.
