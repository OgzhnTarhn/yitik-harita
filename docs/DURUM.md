# Durum

Son güncelleme: 29 Aralık 2026.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Bitti, **kapı tutmadı** | Bilinen kayma ölçülebilen haritaların %84,6'sında geri bulundu (sınır %90). 58 haritanın 49'u kullanılabilir (19 grup) |
| 3 Temel yöntemler | Sürüyor | Kapıyı ne ALIKED (%56) ne LoFTR (%64) geçebildi, sınır %70. Son hüküm RoMa ile (KARARLAR 18) |
| 4 Güven | Bitti | Sınır yöntemi ölçütü kıl payı geçti (ADR 0008). Neden modeli F1 ölçütünü geçti ama "harita değişmiş" ile "yanlış eşleşme"yi ayıramıyor (AUC 0,54); arayüz ikisini birleştiriyor (ADR 0005 eki) |
| 5 Onarım | Bitti | Kapı tuttu: başarı +20 puan, zarar %1,3. Kazanç değişime özgü değil; büyük ortak kaymada koruma eksik (ADR 0009) |
| 6 Motor | Bitti, **kapı tutmadı** | Bellek ve ortanca fark tuttu; hız (p95 829 ms, sınır 500) ve eşlik (%7,1 kare 2 m üstü, sınır %5) tutmadı (ADR 0010). Kapalı döngü: haritayla 60/60 uçuş vardı, haritasız %68; onarım fark yaratmadı |
| 7 Arayüz | Kod hazır | Canoas paketi kuruldu, gerçek veriyle denetim sürüyor |
| 8 Bitiriş | Sürüyor | Türkiye testi hazır, koşulmadı (ADR 0011); 7 bölge hizalandı |

## Sıradaki adımlar

1. RoMa yalnız kontrol bölgelerinde ve eski haritada (KARARLAR 27), sonra `faz3_ozet.py` ve ADR 0007 hükmü.
2. Demo: `docker compose up --build` denemesi; arayüzün gerçek veriyle denetimi.
3. Etiket, sonra `scripts/sakli_turkiye.py olc` (bir kez).
4. Son inceleme, README (`veri/readme_kur.py`), temiz klon denemesi.

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Bölge hazırlığı ile ekran kartı koşularını aynı anda çalıştırma; bellek yetmiyor.
- Codex kullanılamıyor (402). Gemini ve Antigravity Claude çalışıyor.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.
