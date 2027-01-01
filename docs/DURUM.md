# Durum

Son güncelleme: 1 Ocak 2027.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Bitti; ilk yöntemle **kapı tutmadı**, ikinciyle tuttu (2b) | İlk yöntem: bilinen kayma ölçülebilen haritaların %84,6'sında geri bulundu (sınır %90). 58 haritanın 49'u kullanılabilir (19 grup) |
| 3 Temel yöntemler | Bitti | Kapı RoMa ile tuttu (%73,5, sınır %70); sistemin kullandığı ALIKED %56'da kaldı, RoMa kare başına ~5 s (ADR 0007) |
| 4 Güven | Bitti | Sınır yöntemi ölçütü kıl payı geçti (ADR 0008). Neden modeli F1 ölçütünü geçti ama "harita değişmiş" ile "yanlış eşleşme"yi ayıramıyor (AUC 0,54); arayüz ikisini birleştiriyor (ADR 0005 eki) |
| 5 Onarım | Bitti | Kapı tuttu: başarı +20 puan, zarar %1,3. Kazanç değişime özgü değil; büyük ortak kaymada koruma eksik (ADR 0009) |
| 6 Motor | Bitti; ilk ölçümde **kapı tutmadı**, ikincide tuttu | İlk ölçüm: p95 829 ms, %7,1 kare 2 m üstü (ADR 0010). İkinci, 8 bölge: 366 ms, %3,1, bellek 2033 MB (sınır 2048), motorun yanlış güveni 227'de 1. Eski karşılaştırmayla eşlik hâlâ %7,2 (ADR 0014). Kapalı döngü: haritayla 60/60 uçuş vardı, haritasız %68; onarım fark yaratmadı |
| 7 Arayüz | Bitti, 31 Aralık'ta düzeltildi | Hata çemberi gerçek konumu içerecek biçimde yeniden hesaplanıyor, kamera ile harita yan yana, axe 0 ihlal. Canlı uçuş yeni motorla baştan sona denendi: hedefe vardı, motor p95 370 ms (DESIGN_RATIONALE eki) |
| 8 Bitiriş | Bitti | Türkiye testi bir kez koşuldu: 4 yerde %65 bulundu, %64 kabul, 377 karede 1 yanlış güven; beklenti doğrulanmadı (ADR 0011). README iki dilde |
| 9 Filtre kurtarması | Bitti, **olumsuz sonuç** | İki tur da kapalı döngüde gereksiz duruş yaptı; filtre eski ayarında kaldı (ADR 0012) |
| 12 Gerçek kare | İlk ölçüm bitti; uydu haritalı ikinci gerçek uçuş kaldı | VPAIR, tek uçuş, güncel hava fotoğrafı: 199 karenin 190'ı 25 m içinde, 0 yanlış güven. Beklenti (%30-50) tutmadı; benzetimin iyimserliğini ölçmüyor (ADR 0015) |
| 13 Görüntüden hareket | Bitti; ilk ölçümde **kapı tutmadı**, ikincide tuttu | Filtre, bilmediği hareket hatasıyla dört durumun üçünde kaldı; hareketin belirsizliği verilince 152 yeni uçuşta dördü de tuttu (en kötü -8,1 puan, yanlış %4,6). Gerçek karelerde yalnız hareketle sapma %4,7, hedef %3: tutmadı. Görülmeyen rüzgâr çözülmedi. Motorda yok (ADR 0016) |
| 2b Hizalama, ikinci yöntem | Bitti | Kapı tuttu: 58 haritanın 54'ü (%93,1, sınır %90). İki yarının uyuşması da istenince %84,5; iki sayı hep birlikte verilir (ADR 0013) |

## Sonraki işler

1 Ocak 2027'de kalan bütün işler fazlara ayrıldı. Sırayla yapılır; ölçüm gereken her fazda ölçüt önce ADR olarak yazılır. Eski gerekçeler:
[rapor/yol-haritasi.md](rapor/yol-haritasi.md).

| Faz | İş | Durum |
|---|---|---|
| 14 | Afet mi, harita yaşı mı (ADR 0017) | Bitti: afetin payı 4 yerin 3'ünde (ortalama 12 puan), yaşın payı 4 şehrin hiçbirinde |
| 15 | Sahte GPS uyarısı, son güvenilir nokta ve kalan yol (ADR 0018) | Ölçüm ve ekran bitti; C++ motorundaki kalan yol derlenip yeni kayıtlar alınacak |
| 16 | Uçuş sonu raporu, onarımı dışa aktarma, üç yol aynı ekranda, sesli uyarı | Bitti; yeni kayıtlarla son bakış kaldı |
| 17 | Aramayı iyileştirme: yerleşimli arama, dört karelik görüş, bütün haritanın kanıtı (ADR 0023) | Ölçülüyor: yeni bölgelerdeki uçuşlar bitti, uydu pencerelerinin 32 işinden 23'ü bitti. C++ kodu yazıldı, derlendi, 26 testi geçiyor; gerçek modellerle denenmedi |
| 18 | Uzun ve zor uçuş (3 km), bozulduğu nokta; "bu bölgede harita işe yaramıyor" uyarısı (ADR 0021) | Bitti: haritasız 1 km iki kümede de geçti; bölge uyarısı kabul edilmedi |
| 19 | Alçak gerçek uçuş ve eski harita (RescueNet kareleri, 2015-2018 haritaları; ADR 0022) | Ölçülüyor: yedi uçuşun hareketi bitti, konumlamanın başı yazıldı |
| 20 | Pusula düzeltmesi; arazi eğimi hatayı artırıyor mu (ADR 0020) | Bitti: filtre pusulayı zaten düzeltiyor (%63 az sapma), ek düzeltme ve yükseklik modeli gerekmedi |
| 21 | Otopilot benzetimi (ArduPilot, MAVLink; ADR 0024) | Köprü denendi ve düzeltildi (sahte konumla 1200 m, uydu kapalı); gerçek motorla 20 + 4 uçuşluk ölçüm bekliyor |
| 22 | Uçuş öncesi harita sağlığı (ADR 0025) | Kod yazıldı; benzersizlik ölçüleri için ekran kartı gerekiyor, sonra seçim ve tek ölçüm |
| 23 | Tek komutla yeni bölge (ADR 0019) | Dört ölçüt tuttu: 8 yeni bölgenin 5'i açıldı, 3'ü nedenini söyleyip durdu. Bir paket `PAKET=` ve C++ motoruyla açıldı, iki kare uçuruldu |
| 24 | Görüntüyle geri dönüş, gerçek drone kareleriyle (ADR 0026) | Bitti: dört ölçüt de tuttu, 45 dönüşte %95; motora eklenmedi |
| 25 | Yayın hazırlığı; lisans ve depoyu açma kararı kullanıcının | README kısaldı, ayrıntı `docs/rapor/sonuclar.md` dosyasında; geçmiş taraması temiz. Video ve son gözden geçirme kaldı |

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Bölge hazırlığı ile ekran kartı koşularını aynı anda çalıştırma; bellek yetmiyor.
- README ve ayrıntılı sonuçlar elle yazılmaz: `.konsey/taslak/` (git dışı) içindeki taslaklardan `veri/readme_kur.py` üretir.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.

## Kalınan yer (1 Ocak 2027, 21.00)

**Ölçümler kullanıcının isteğiyle durduruldu; o istemeden ekran kartı işi başlatma.** Biten parçalar yazılı, aynı komut kaldığı yerden sürer.

- **17:** yeni bölgelerdeki uçuşlar bitti (bugünkü %78,8, yeni %93,8; emin olup yanıldığı kare %3,5 ve %1,5). Uydu pencerelerinden eksik olanlar `faz17_olcum.py afet --arama ozet` (2) ve `--arama yerlesim` (7) ile biter; sonra `faz17_olcum.py ozet`, sonra sonuç ADR 0023'e yazılır.
- **19:** `faz19_gercek_drone.py kos --kume olcum --tur tek,yerlesim`, sonra `--kume kesif --tur yerlesim` (yazılmış olanı atlar); bitince `faz17_skor.py gercek` ve `faz19_gercek_drone.py ozet`.
- **Motor:** yerleşimli arama C++'a taşındı (`c03d7c5`); derleme uyarısız, 26 test geçiyor. Yeni arama yalnız harita klasöründe hücre tanımları varsa açılır, bugünkü haritalarda davranış aynıdır.
  Kartlı imaj yeni kodla kuruldu (`yitik-motor-gpu:yerlesim`). Ekran kartı isteyen kısım kaldı: `scripts/onnx_aktar.py --yalniz-arama`, Python ile eşlik (`scripts/motor_eslik.py`), süre ve bellek, 60 kapalı döngü uçuşu.
- **Demo ve paket tarafı:** yazıldı, 30 test geçiyor, incelemesi bitti. Farkı `.konsey/devam/yerlesim-python.patch` (git dışı). Yalnız 17'nin ölçütleri tutarsa alınır; o zaman
  `demo/paket/guven.json` da yeni aramanın kareleriyle yeniden kurulmalı (`"arama": "yerlesim"`).
- **21:** motor 8090'da açıkken her çift için `otopilot.py kos CIFT`, sonra aynısı `--dis-konum-yok --ucus 1`, en son `otopilot.py ozet`. Uçuş başına yaklaşık 3 dakika.
- **22:** `faz22_kesif.py ozellik` ekran kartı boşalınca, sonra `faz22_saglik.py sec` ve kilit commit'i, en son ölçüm.
- **25:** 19. faz bitince README'nin ilk tablosuna gerçek uçuş satırı girer; benzetim satırı çıkar. Geçmiş taraması (183 commit): anahtar, kişisel yol, e-posta, model ağırlığı yok; depo 60 MB, en büyüğü demo paketi.
