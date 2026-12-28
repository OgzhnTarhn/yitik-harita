# Kapsam kararı

## 1. Puanlama ölçütleri (seçenekler puanlanmadan önce yazıldı, 28 Aralık 2026)

| Ölçüt | Ağırlık | 5 puan ne demek |
|---|---:|---|
| Boşluk | 25 | Aramada ölçen çalışma bulunamadı |
| Eldeki veriyle kanıtlanabilirlik | 25 | Farklı uçuş ve farklı bölgeyle, döngüsel olmadan ölçülebilir |
| Tek dizüstü bilgisayarda bitebilirlik | 15 | Büyük eğitim gerekmez, 8 GB ekran kartı yeter |
| Kestirim, geometri, C++ ve gömülü becerilerini gösterme | 20 | Kamera modeli, filtre, belirsizlik, C++ motoru doğal parça |
| Bir dakikada anlatılabilirlik | 10 | Demo tek bakışta anlaşılır |
| Olumsuz sonuçta da değerli kalma | 5 | "Çalışmadı" sonucu da bilgi verir |

Toplam 100. Her seçenek 1-5 puan alır; puan = Σ ağırlık × puan / 5.

## 2. Seçenekler

**A. Harita onarımı: yarar mı, zarar mı?** Eski haritayla konum bulma, yanlış güvenin ölçümü, neden ayrımı ve birinci uçuşun haritayı
onarması. Ana sonuç: farklı tarihli ikinci uçuşta kazanç, yanlış konumla zehirlenme ve kapıların zararı ne kadar önlediği.

**B. Yalnız hata sınırı.** Onarım yok. Çok sayıda bölgede konum hatası sınırının ne zaman tuttuğu ve harita değişince nasıl
bozulduğu. Daha derin istatistik, daha az sistem.

**C. Uçuş öncesi harita sağlık raporu (belirgin farklı).** Uçuşta konum bulmak yerine, uçmadan önce eldeki uydu haritasının hangi
bölgelerinin görsel konumlama için kullanılamaz olduğunu tahmin eden bir araç: doku, tekrar eden desen, harita yaşı, afet bilgisi.
Çıktı bir "güvenilirlik haritası" ve rota önerisi.

## 3. Boşluk tablosu (özet)

Ayrıntı ve kaynak: `arastirma/01-yakin-calismalar.md`.

| İddia | Durum |
|---|---|
| Eski harita konum bulmayı bozar | Ölçülmüş (OrthoSLAM arXiv 2612.04261 gerçek uçuşla; arXiv 2611.37888 uydu görüntüsüyle) |
| Sistem "bilmiyorum" diyebilir | Yapılmış (GeoAnchor, UASTHN) |
| Konumla ve değişimi bul | Yapılmış (ICCP 2024) |
| Drone görüntüsüyle haritayı güncelle | Fikir var (Wing patenti), deney yok |
| Gerçek afet değişiminde "emin ama yanlış" oranı | Ölçen bulunamadı |
| Hatanın nedenini ölçerek ayırma | Ölçen bulunamadı |
| Onarımın ikinci uçuşa yararı ve zehirlenme zararı | Ölçen bulunamadı |

"Bulunamadı", yapılmadığını kanıtlamaz.

## 4. Puanlar

Konsey masası kör yürütüldü: Gemini ve Antigravity Claude birbirini görmeden puanladı. Codex, hesap hatası yüzünden katılamadı.

| Ölçüt (ağırlık) | A | B | C |
|---|---:|---:|---:|
| Boşluk (25) | 4 | 3 | 3 |
| Kanıtlanabilirlik (25) | 3 | 4 | 2 |
| Tek dizüstü (15) | 4 | 5 | 5 |
| Beceriler (20) | 5 | 3 | 2 |
| Bir dakikada anlatım (10) | 4 | 2 | 4 |
| Olumsuz sonuç değeri (5) | 5 | 4 | 3 |
| **Bu projenin puanı** | **80** | **70** | **59** |
| Gemini | 87 | 72 | 64 |
| Antigravity Claude | 77 | 64 | 58 |

## 5. Karar: A, daraltılmış

**Ana soru:** Afet sonrası, drone-uydu eşlemesinin "emin ama yanlış" oranı ne; bu cevaplarla onarılan harita ikinci uçuşa yarar mı,
zarar mı verir?

Konseyden sonra değişenler:

- Onarım kapıları yediden üçe indi: hata sınırı, odometri tutarlılığı, değişmemiş çevreyle uyum.
- Hata sınırı yöntemleri üçe indi: sabit yarıçap, kare düzeyinde split conformal, bölge düzeyinde risk denetimi.
- "Zarar" sayısal olarak tanımlandı (ADR 0001).
- Neden ayrımı ikincil hedef oldu. Etiketi kusurlu olduğu için ana sonuç değil.
- Öğrenilmiş güven modeli ancak basit kuralı açık farkla geçerse kullanılır.
- "Kontrol" yerine "afet yaşamamış" denir; Dandora gibi yerlerde yavaş değişim olabilir ve bu değişim ayrıca ölçülür.
- Ham kareli bir uçuşta mozaik-ham kare farkı ölçülür.

Katılmadığım itiraz: "Crawford'daki iki uçuş da afet sonrası, onarılacak şey yok." Onarılan şey afet **öncesi** uydu haritasıdır.
Birinci uçuş onu günceller, ikinci uçuş güncel halini kullanır; iki uçuşun da afet sonrası olması gerekir.
