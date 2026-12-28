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
6. **Referans tek sayı değil, kayma alanı (ADR 0003).** Tepelik bölgelerde uydu ile uçuş arasındaki kayma yer boyunca değişiyor.
7. **Faz 2 kapısı tutmadı, ölçüt değişmedi.** Sınır %90'dı; ölçülebilen 52 haritanın %84,6'sı, bütün 58 haritanın %75,9'u dört sınama
   kaymasında da 1 m içinde kaldı. Tek düzeltme turu (geniş pencere, doğrusal alan) oranı belirgin değiştirmedi. Karar: kapsam
   daraltıldı; ADR 0002 kuralını geçen 49 harita (19 grup) ana değerlendirmede, geçemeyen 9'u dışarıda. Dışarıda kalanların çoğu
   en çok değişen (sel çamuru) ya da en dik yerler; bu, sonuçları **iyimser** yönde etkiler ve sınırlar bölümünde yazılır.
8. **Yazarlar arasında `orkestra` yerine konsey yazarları (Gemini) kullanıldı.** EVREN anahtarı aynı anda kullanıcının başka
   oturumunda çalışıyordu; aynı kotayı bölüşmemek için. İş bölümü ve doğrulama değişmedi.
9. **Torch ana bağımlılık değil.** Demo ve CI ONNX ile çalışır; torch yalnız `model` grubunda (ölçüm ve model aktarımı).
