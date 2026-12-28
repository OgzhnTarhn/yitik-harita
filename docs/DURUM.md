# Durum

Son güncelleme: 28 Aralık 2026.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Sürüyor | Çekirdek modüller orkestra planı `cekirdek` |

## Çalışan / yarım işler

- Geliştirme görüntüleri: `python scripts/gelistirme_indir.py` (yarıda kalırsa aynı komut sürdürür), günlük `veri/gelistirme/indir.log`.
- Model ağırlıkları: `veri/modeller` (TORCH_HOME).

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Codex kullanılamıyor (402). Gemini ve Antigravity Claude çalışıyor.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.

## Sıradaki adım

Faz 2: ortak ızgara + referans kayması ölçümü, kayma aracının sınanması (ADR 0001 Faz 2 kapısı).
