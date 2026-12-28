# Durum

Son güncelleme: 28 Aralık 2026.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Bitti, **kapı tutmadı** | Bilinen kayma ölçülebilen haritaların %84,6'sında geri bulundu (sınır %90). 58 haritanın 49'u kullanılabilir (19 grup) |
| 3 Temel yöntemler | Sürüyor | Kapıyı ne ALIKED (%56) ne LoFTR (%64) geçebildi, sınır %70. Son hüküm RoMa ile (KARARLAR 18) |
| 4 Güven | Bitti | Sınır yöntemi ölçütü kıl payı geçti (ADR 0008). Neden modeli F1 ölçütünü geçti ama "harita değişmiş" ile "yanlış eşleşme"yi ayıramıyor (AUC 0,54); arayüz ikisini birleştiriyor (ADR 0005 eki) |
| 5 Onarım | Bitti | Kapı tuttu: başarı +20 puan, zarar %1,3. Kazanç değişime özgü değil; büyük ortak kaymada koruma eksik (ADR 0009) |
| 6 Motor | Ölçülüyor | `scripts/faz6_motor.py kos`, `kos --ekran-karti`, `ozet`. Süreler makine boşken yeniden ölçülmeli |
| 7 Arayüz | Kod hazır | Gerçek veri paketi ve son denetim eksik |

## Sıradaki adımlar

1. RoMa: `sh veri/kuyruk5.sh` (biten bölgeyi atlar), sonra `faz3_ozet.py` ve ADR 0007 hükmü.
2. Faz 6 ölçümü ve kapalı döngü; ardından bağımsız inceleme.
3. Demo paketi, `demo/sonuclar_sablon.json`, compose denemesi, arayüzün gerçek veriyle denetimi.
4. Etiket, Türkiye testi (bir kez), son inceleme, README, temiz klon denemesi.

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Bölge hazırlığı ile ekran kartı koşularını aynı anda çalıştırma; bellek yetmiyor.
- Codex kullanılamıyor (402). Gemini ve Antigravity Claude çalışıyor.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.
