# Durum

Son güncelleme: 28 Aralık 2026.

| Faz | Durum | Sonuç |
|---|---|---|
| 0 Araştırma | Bitti | 8/8 Türkiye bölgesi kullanılabilir; 39 geliştirme mozaiği (19 grup, 7 ülke) bulundu |
| 1 Kapsam | Bitti | A seçildi: onarım yarar mı zarar mı (80 puan). Ölçütler ADR 0001'de, ölçümden önce |
| 2 Veri hattı | Bitti, **kapı tutmadı** | Bilinen kayma ölçülebilen haritaların %84,6'sında geri bulundu (sınır %90). 58 haritanın 49'u kullanılabilir (19 grup) |
| 3 Temel yöntemler | Sürüyor | ALIKED kapıyı geçemedi (başarı %56, sınır %70). Düzeltme turu bir şey kazandırmadı, ayar değişmedi (ADR 0007). Son hüküm LoFTR ve RoMa ile |
| 4 Güven | Ölçüldü, inceleme bekliyor | Sınır yöntemi ölçütü kıl payı geçti (ADR 0008). Neden modeli F1 ölçütünü geçti ama "harita değişmiş" ile "yanlış eşleşme"yi ayıramıyor (AUC 0,54); arayüz ikisini birleştiriyor (ADR 0005 eki) |
| 5 Onarım | Koşuyor | Crawford, ruai-ward-yeni, canoas, valenzuela örtüşmeden düştü; Canoas 28 Mayıs uçuşu eklendi (ADR 0004 ek 2) |
| 6 Motor | Kod hazır | `scripts/faz6_motor.py hazirla` yapıldı; `kos` ve `kos --ekran-karti` ekran kartı boşalınca, sonra `ozet` |
| 7 Arayüz | Kod hazır | Gerçek veri paketi ve son denetim eksik |

## Sıradaki adımlar

1. Arkada: `veri/kuyruk1.sh` (ALIKED uçuş, ölçülemeyen, bozuk), `veri/kuyruk2.sh` (Canoas hazırlığı), `veri/kuyruk3.sh` (onarım ve
   zehirleme). Hepsi biten bölgeyi ya da çifti atlar; kesilirse aynı komutla sürer.
2. Bitince: `faz3_ucus.py`, `faz3_degisim.py`, `faz4_neden.py`, `faz5_ozet.py`. Sonra `tek_kare.py` ile LoFTR, RoMa, SIFT
   (`--roller eski guncel`) ve `faz3_ozet.py`.
3. Ekran kartı boşken Faz 6 ölçümü ve kapalı döngü.
4. Demo: `demo/`, `docker-compose.yml` yazıldı ama derlenip denenmedi; `demo/paket` ve `demo/sonuclar_sablon.json` Faz 5'ten sonra.

## Bilinmesi gerekenler

- Python: `.venv/Scripts/python.exe`. `uv run`, `uv add` sürerken kilitte bekler.
- `rasterio` ile iş parçacığı havuzu bu makinede takılıyor; bölgeleri ayrı süreçlerde çalıştır.
- Bölge hazırlığı ile ekran kartı koşularını aynı anda çalıştırma; bellek yetmiyor.
- Codex kullanılamıyor (402). Gemini ve Antigravity Claude çalışıyor.
- Saklı veri `veri/sakli/`; yalnız kapsama/hizalama için açılır.
