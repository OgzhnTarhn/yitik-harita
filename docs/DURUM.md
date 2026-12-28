# Durum

Son güncelleme: 28 Aralık 2026.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Bitti, **kapı tutmadı** | Bilinen kayma ölçülebilen haritaların %84,6'sında geri bulundu (sınır %90). 58 haritanın 49'u kullanılabilir (19 grup) |
| 3 Temel yöntemler | Sürüyor | ALIKED ilk ölçümde kapıyı geçemedi (başarı %56, sınır %70); düzeltme turu ADR 0007 |
| 4 Güven | Kod hazır | İlk sonuç alındı, düzeltme turundan sonra yeniden ölçülecek |
| 5 Onarım | Kod hazır | 6 çift; `onarim_deneyi.py ucus`, `onar`, `zehir` sırasıyla |
| 6 Motor | Kod hazır | C++ testleri geçiyor; süre ve Python eşliği ölçülecek |
| 7 Arayüz | Kod hazır | Gerçek veri paketi ve son denetim eksik |

## Sıradaki adımlar

1. `scripts/faz3_duzeltme.py` (günlük `veri/sonuc/gunluk/duzeltme.log`), sonuca göre ADR 0007 kuralını uygula.
2. Seçilen hâlle ALIKED'i yeniden koştur (`veri/faz3.sh` sırası: temiz, uçuş, ölçülemeyen, bozuk), sonra Faz 4, 5; LoFTR, RoMa,
   SIFT en son.
3. Demo: `demo/`, `docker-compose.yml` yazıldı ama derlenip denenmedi; `demo/paket` Faz 5'ten sonra üretilecek.

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Bölge hazırlığı ile ekran kartı koşularını aynı anda çalıştırma; bellek yetmiyor.
- Codex kullanılamıyor (402). Gemini ve Antigravity Claude çalışıyor.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.
