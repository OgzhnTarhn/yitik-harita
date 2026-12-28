# Veri kontrolü (28 Aralık 2026)

Bütün sayılar kaynaktan doğrudan ölçüldü. Ölçüm: `scripts/kapsama_kontrol.py`, sonuçlar: `results/faz0_kapsama/`.

## 1. Saklı test: Türkiye, Şubat 2023

Drone mozaiği ile afet öncesi Maxar görüntüsü 0,5 m ızgarada üst üste kondu. "Örtüşme", drone pikselinin afet öncesi
haritada karşılığı olan oranıdır.

| Bölge | Grup | Drone alanı | Drone piksel boyu | Afet öncesi tarih | Örtüşme | Karo bulutu |
|---|---|---:|---:|---|---:|---:|
| Defne, Elektrik Mah. | Antakya | 14,9 ha | 0,034 m | 2021-09-27, 2022-12-22 | %100 | %0 |
| Turunçlu, Armutlu | Antakya | 16,2 ha | 0,039 m | 2021-09-27, 2022-12-22 | %100 | %0 |
| Narlıca Ortaokulu | Antakya | 7,8 ha | 0,058 m | 2021-09-27, 2022-12-22 | %100 | %0 |
| Narlıca | Antakya | 14,6 ha | 0,066 m | 2021-09-27, 2022-12-22 | %75,6 | %0 |
| Hatay, Uçuş 1 | Antakya | 79,5 ha | 0,064 m | 2021-09-27, 2022-12-22 | %100 | %0 |
| Kahramanmaraş, stadyum | Kahramanmaraş | 24,7 ha | 0,038 m | 2022-07-26 | %100 | %0 |
| İslahiye | İslahiye | 179,1 ha | 0,078 m | 2022-12-27 | %100 | %0 |
| Osmaniye Merkez | Osmaniye | bkz. sonuç dosyası | 0,111 m | 2021-09-27, 2022-12-27 | bkz. sonuç dosyası | |

- **Kapı geçti:** en az 5 kullanılabilir çift gerekiyordu, 7 bölge ölçüldü ve 7'si kullanılabilir.
- Görüntüler gözle de bakıldı (yalnız kalite için). Bulut yok. Narlıca mozaiğinde aşırı parlama var. Drone ile harita arasında
  birkaç metrelik kayma gözle görülüyor; Faz 2'de bağımsız araçla ölçülecek.
- Beş Antakya mozaiği birbirine komşu. İstatistikte **dört grup** sayılır: Antakya, Kahramanmaraş, İslahiye, Osmaniye.
- Bazı bölgelerde deprem **sonrası** Maxar görüntüsü de var (8-11 Şubat 2023). "Güncel harita" karşılaştırması için kullanılabilir.

## 2. Geliştirme verisi: beklenenden iyi

İlk plan CRASAR-U-DROIDs (yaklaşık 221 GB, yalnız ABD) ve NAIP idi. OpenAerialMap'teki 10.260 drone mozaiğinin tamamı, Maxar Open
Data kataloğundaki bütün olaylarla karşılaştırıldı. Saklı testle **aynı türde** (gönüllü drone mozaiği + Maxar) çok sayıda çift çıktı.

| | Sayı |
|---|---:|
| Seçilen mozaik | 39 |
| Bağımsız coğrafi grup (1 km'den yakın olanlar tek grup) | 19 |
| Ülke | 7 (Jamaika, ABD, Brezilya, Nepal, Gambiya, Kenya, Filipinler) |
| Afet yaşamış mozaik | 20 |
| Kontrol mozaiği | 19 |

Liste: `configs/gelistirme_bolgeleri.json`. Afetler: Melissa Kasırgası (Jamaika, 2025), Ian Kasırgası (Florida, 2022), Rio Grande do
Sul seli (Brezilya, 2024), Nepal seli (2024).

**Bu verinin iki önemli üstünlüğü:**

1. Çoğu afet bölgesinde hem afet öncesi hem afetten birkaç gün sonraki Maxar görüntüsü var. Aynı drone karesi eski ve güncel
   haritayla denenebilir; böylece harita eskimesi, drone-uydu sensör farkından ayrılır.
2. Aynı yerin farklı tarihli iki drone uçuşu var (Crawford 15 ve 22 Kasım 2025, 77 ha; Asheville Ekim 2024 ve Nisan
   2025, 21 ha; Cruzeiro do Sul 24 ve 25 Mayıs 2024, 5 ha; Dandora 1 ve 3 Nisan 2026, 242 ha). Onarım deneyinde ikinci uçuş, birinci uçuşun piksellerini kullanmak zorunda kalmaz.

## 3. Lisans

- OpenAerialMap: çoğu CC BY 4.0, birkaçı CC BY-NC 4.0 ya da CC BY-SA 4.0 (dosyada bölge bölge yazılı).
- Maxar Open Data: CC BY-NC 4.0. **Projenin tamamı ticari olmayan kullanım içindir.**

## 4. Bilinen sorunlar

- Ham kare yok; kareler mozaikten üretilecek.
- Afet bölgelerinin değişim türü farklı: kasırga çatıyı alır, sel evi götürür ya da çamurla kaplar, deprem yıkar. Türkiye'de
  görülen toplu bina çökmesi geliştirme verisinde az. Bu, geçiş sınamasını zorlaştırır ve sonuçta yazılmalıdır.
- `jm-ar46` ve `jm-aw52` bölgelerinde afet öncesi harita yok; yalnız güncel haritayla kullanılabilir.
