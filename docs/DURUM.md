# Durum

Son güncelleme: 28 Aralık 2026.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Bitti, **kapı tutmadı** | Bilinen kayma ölçülebilen haritaların %84,6'sında geri bulundu (sınır %90). 58 haritanın 49'u kullanılabilir (19 grup) |
| 3 Temel yöntemler | Sürüyor | `scripts/tek_kare.py` koşuları |

## Çalışan / yarım işler

- Faz 3 koşuları: `sh veri/faz3.sh` (biten bölge atlanır, günlükler `veri/sonuc/gunluk`), sonra `scripts/faz3_ozet.py`.
- `scripts/onnx_aktar.py`: ALIKED tamam, LightGlue ve DINO aktarımı deneniyor.
- `scripts/onarim_deneyi.py`: yazıldı, henüz koşulmadı.

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Bölge hazırlığı ile ekran kartı koşularını aynı anda çalıştırma; bellek yetmiyor.
- Codex kullanılamıyor (402). Gemini ve Antigravity Claude çalışıyor.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.
