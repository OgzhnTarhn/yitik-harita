# Yitik Harita arayüzü: tasarım gerekçesi

Kapsam: `arayuz/` klasöründeki beş ekran (Next.js, TypeScript, durgun dışa aktarım). Hazırlanma: 28 Aralık 2026, son düzeltme: 31 Aralık 2026.

**Özet.** Arayüz, afet bölgesinde ya da uydu konumu kesilmişken drone uçuran bir operatör içindir. Operatör dizüstü bilgisayarla,
dışarıda ve stres altında çalışır. Ekrandaki en büyük öğe harita değil bir cümledir: "Konum 28 m kadar yanılabilir." Harita bu
cümlenin kanıtıdır.

**Abstract.** The interface serves a drone operator working outdoors under stress when satellite positioning is lost. Its dominant
element is one sentence stating how wrong the position may be; the map is the evidence for it.

## 1. Kullanıcı ve görevler

Kullanıcı modeli varsayımdır, gerçek operatörle görüşülmedi. Tek kişi, dizüstü (1280–1440 px), güneş altında, dikkati araçta.

| Görev | Sıklık | Akış | Başarı ölçütü |
|---|---|---|---|
| G1 Neredeyim, ne kadar güvenilir? | Sürekli | Görev ekranı → cümle → haritadaki çember | Bir bakışta, tıklama yok |
| G2 Sistem neden emin değil? | Uyarı olunca | Cümlenin altındaki neden → öneri → istenirse bütün olasılıklar | Tıklama yok; ayrıntı bir tıklama |
| G3 Harita nerede değişmiş, onarımı onaylayayım mı? | Uçuş arasında | Değişim ekranı → alan → eski ve yeni görüntü → onayla ya da reddet → geri al | En çok üç etkileşim |

## 2. Ekranlar

| Ekran | Adres | Amaç |
|---|---|---|
| Görev | `/` | Uçuş öncesi harita seçimi ve rota; canlı uçuşta hüküm, neden, harita, zaman şeridi |
| Değişim | `/degisim/` | Onarım önerilerini eski ve yeni görüntüyle karşılaştırıp karar vermek |
| Onarımlar | `/onarim/` | Neyin ne zaman onaylandığı, geri alma |
| Kayıtlar | `/kayit/` | Aynı rotayı üç haritayla, aynı anda kalarak karşılaştırmak |
| Sonuçlar | `/sonuclar/` | Ölçümler, tutmayan ölçütler ve sınırlar |

```text
+----------------------------------------------------------------+
| Yitik Harita  Görev Değişim Onarımlar Kayıtlar Sonuçlar  [tema] |
| Simülasyon. Kareler drone mozaiğinden üretildi ...              |
+----------------------+-----------------------------------------+
| Konum 28 m kadar     |                                         |
| yanılabilir.         |        harita, yol, çember              |
| Yavaşlayın. ...      |                                         |
| Neden emin değil     |                                         |
| [kamera] [haritada]  |                                         |
+----------------------+-----------------------------------------+
| zaman şeridi: güvenilir | dikkat | konum yok                    |
+----------------------------------------------------------------+
```

## 3. Tasarım sistemi

Bütün değerler `arayuz/app/degerler.css` dosyasındadır. Renkler kâğıt haritadan (pafta) gelir: soluk kâğıt, mürekkep, konum için
mavi. Eflatun, basılı haritalarda sonradan yapılan düzeltmelerin rengidir ve burada yalnız onarımı gösterir. Yazı tipi Atkinson
Hyperlegible Next'tir; benzeyen harfleri ayırt etmek için tasarlanmıştır ve uzaktan okunması kolaydır.

Kontrast `renk-ciftleri.json` içindeki 28 çift için iki temada hesaplandı, hepsi eşiği geçti. Seçilmiş çiftler:

| Çift | Açık | Koyu | Eşik |
|---|---|---|---|
| text/bg | 13,38:1 | 14,16:1 | 4,5:1 |
| text/surface | 14,83:1 | 12,42:1 | 4,5:1 |
| text-muted/surface | 7,02:1 | 7,43:1 | 4,5:1 |
| text-muted/sunken | 5,69:1 | 9,24:1 | 4,5:1 |
| primary/surface | 8,00:1 | 7,80:1 | 4,5:1 |
| on-primary/primary | 8,00:1 | 9,44:1 | 4,5:1 |
| duzeltme/duzeltme-zemin | 6,74:1 | 6,92:1 | 4,5:1 |
| danger/danger-zemin | 6,25:1 | 7,33:1 | 4,5:1 |
| warning/warning-zemin | 6,61:1 | 7,87:1 | 4,5:1 |
| success/success-zemin | 5,99:1 | 7,53:1 | 4,5:1 |
| konum/surface | 8,00:1 | 7,80:1 | 4,5:1 |
| border-strong/bg | 3,78:1 | 5,36:1 | 3:1 |
| focus/sunken | 6,49:1 | 11,76:1 | 3:1 |

Boşluk 4 px katlarıdır, gövde yazısı 17 px'tir. Tek hareket 160 ms'lik durum geçişidir ve azaltılmış hareket tercihinde kapanır.

## 4. Kararlar

| Karar | Gerekçe | İlke | Kod |
|---|---|---|---|
| Hüküm cümlesi ekranın en büyük öğesi | Stres altında sayı yorumlatmamak | Nielsen 1, 6 | `bilesenler/Hukum.tsx` |
| Cümle belirsizliği metreyle ve eylemle verir | "Güven: 0,73" operatöre ne yapacağını söylemez | ISO 9241-110, görev uygunluğu | `lib/hukum.ts` |
| Hüküm tek yerde hesaplanır | Bütün ekranlar aynı kareye aynı şeyi söyler | Nielsen 4 | `lib/hukum.ts` |
| Durum metin, simge ve renkle birlikte | Renk körlüğü, güneş altında ekran | WCAG 1.4.1 | `bilesenler/Hukum.tsx`, `Serit.tsx` |
| Neden belirgin değilse "tek bir neden öne çıkmıyor" yazar | Emin olunmayan tanıyı kesinmiş gibi göstermemek | Nielsen 1 | `lib/hukum.ts` |
| Onarım kendiliğinden uygulanmaz, geri alınabilir | Yanlış yama sonraki uçuşu yanıltır | Nielsen 3, 5 | `app/degisim/page.tsx`, `app/onarim/page.tsx` |
| Bağlantı kopunca son veri kalır, üstüne kaç saniyelik olduğu yazar | Boş ekran, eski bilgiden kötüdür; eski bilgi de yeni sanılmamalıdır | Nielsen 1 | `lib/veri.ts` |
| "Simülasyon" yazısı her ekranda durur | Gerçek uçuş sanılmasın | Dürüstlük kuralı | `bilesenler/Kabuk.tsx` |
| Çember, tek karenin sınırı ile filtrenin belirsizliğinden büyük olanıdır | Yalnız son karenin sınırı çizilince kayıtlı uçuşlarda eşleşen karelerin %42'sinde ve %67'sinde gerçek konum dışarıda kalıyordu | Nielsen 1 | `lib/hukum.ts`, `testler/paket.test.ts` |
| Kamera karesinin yanında haritadaki aynı yer, aynı yön ve ölçekte durur | Operatör sayıya inanmak zorunda kalmaz, yolları kendi gözüyle karşılaştırır | Nielsen 1, 6 | `bilesenler/KareCifti.tsx` |
| Motor kapalıysa "Uçuşu başlat" yerine kayıtlı uçuş önerilir | Çalışmayacak düğme gösterilmez | Nielsen 5, 9 | `app/page.tsx`, `lib/veri.ts` |
| Radar, neon, sürekli canlandırma yok | Dikkat dağıtır | Nielsen 8 | `app/arayuz.css` |

## 5. Erişilebilirlik

Hedef WCAG 2.1 AA'dır. Bu bir uygunluk belgesi değil, kendi denetimimizin sonucudur. Denetim render edilmiş sayfalarda axe ve
klavye testiyle yapılır; son sonuçlar bu belgenin sonundadır.

## 6. Varsayımlar

- Varsayım: operatör tek ekran ve klavye/dokunmatik yüzey kullanır.
- Varsayım: 25 m güven, 50 m durma sınırıdır (`docs/adr/0001-kabul-olcutleri.md`).

## 7. Bilinen boşluklar

- Gerçek operatörle kullanılabilirlik testi yapılmadı.
- Canlı uçuş ekran kartı istiyor; işlemcide bir kare yaklaşık 40 saniye sürüyor.

## Kaynakça

Nielsen, J. (1994). *Usability Engineering*. ISO 9241-110:2020. ISO 9241-210:2019. W3C (2018). *WCAG 2.1*.

## Ek A: bulgu ve değişiklik (31 Aralık 2026)

| Bulgu | Önem (0-4) | Değişiklik |
|---|---|---|
| Çember olduğundan kesin görünüyordu | 4 | İki belirsizlikten büyüğü çizilir; kayıtlı uçuşlarda en az 10 karenin 8'inde gerçek konumun içeride kaldığını test denetler |
| "Güvenilir" altında "Neden emin değil" yazıyordu | 3 | Başlık hükme göre seçilir: "Kare haritayla uyuşuyor", "Konum henüz oturmadı", "Son kare neden eşleşmedi", "Neden emin değil" |
| Motor kapalıyken Görev ekranı çıkmaz sokaktı | 3 | Motor uçuştan önce sorulur; ana düğme kayıtlı uçuşa gider, "Motoru yeniden denetle" ikinci düğmedir |
| Eski ve yeni görüntünün sınırı belli değildi | 3 | Sınır çizgisi, iki yanında "Yeni" ve "Eski" yazısı; kaydırıcı haritayla aynı ende |
| Karardan sonra ekran başka alana geçiyordu | 3 | Aynı alanda kalınır, "Sıradaki" düğmesiyle ilerlenir |
| Uçuş seçimi açılır menüde gizliydi | 2 | Üç seçenek yan yana, yanında o andaki çember |
| Uçuş öncesi ekranın yarısı boştu | 2 | Seçilen harita ve rota görünür |
| Telefonda başlık 230 px tutuyordu | 2 | 109 px |
| Sayfa ön yüklemeleri 404 veriyordu (Windows derlemesi) | 1 | `araclar/duzlestir.mjs` dosyaları beklenen ada taşır |

Terimler: **alan** (değişmiş yer), **onarım** (alana konan yeni görüntü), **çember** (konumun içinde olduğu düşünülen yer),
**kare** (kamera görüntüsü), **eşleşmek** (karenin haritada bulunması).

## Ek B: son denetim (31 Aralık 2026)

Yerel demo sunucusunda, Canoas paketiyle, beş ekranda yapıldı: 320, 390, 768 ve 1280 px, açık ve koyu tema.

- axe (WCAG 2.2 A ve AA): beş ekranda 0 ihlal. Kontrast (28 çift, iki tema), yatay kaydırma, dokunma hedefi ve metin büyütme
  eşikleri tutuyor.
- Denenen akışlar: kayıtlı uçuşu oynatma ve haritalar arasında geçme, onarımı onaylama, geri alma, reddetme ve reddi geri alma.
- **Canlı uçuş denendi (31 Aralık, ekran kartı, Canoas, eski harita):** 56 kare, hedefe vardı, son tahmin gerçek konumdan 0,9 m uzakta. Tek uçuştur, ölçüm değildir.
  Denemede bir kusur çıktı ve düzeltildi: "Uçuşu başlat"a basınca harita yüklenene kadar (5-10 saniye) ekran tepki vermiyordu. Sunucu artık uçuşun başladığını hemen duyuruyor,
  ekran "İlk konum" bekleme durumuna geçiyor.
- Aracın işaretleyip hata saymadıklarımız: art arda gelen menü bağlantılarını klavye tuzağı sanması, ekranda gizli başlığın
  "taşması", yan sütundan haritaya geçişi sıra hatası sayması, yüksek kontrastta ana düğmenin kenarlığını sayfayla değil kendi
  zeminiyle karşılaştırması, metin içindeki bağlantıda kenarlık araması.
