# Kararlar

Her satır: tarih, karar, bakılan seçenekler, neden.

## 28 Aralık 2026

1. **Geliştirme verisi CRASAR + NAIP yerine OpenAerialMap + Maxar.** Seçenekler: CRASAR (221 GB, yalnız ABD, NAIP ile farklı sensör);
   OAM + Maxar (39 mozaik, 19 grup, 7 ülke). İkincisi saklı testle aynı veri türü, çok daha küçük ve çoğu afet bölgesinde güncel
   uydu görüntüsü de var.
2. **1 km'den yakın mozaikler tek grup sayılır.** Aynı mahalledeki uçuşlar bağımsız değil. Türkiye'deki 8 mozaik böylece 4 grup olur.
3. **Saklı veri ayrı klasörde (`veri/sakli/`).** Geliştirme kodunun bu yola erişimi testle engellenecek (Faz 2).
4. **Python ortamı `.venv/Scripts/python.exe` ile çağrılır.** `uv run`, uzun süren bir `uv add` sırasında kilitte bekliyor.
5. **Konsey: Codex yerine Antigravity Claude.** Codex hesabı 402 hatası veriyor (bkz. `BENDEN-GEREKENLER.md`).
