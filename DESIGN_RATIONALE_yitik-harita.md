# Yitik Harita arayüzü: tasarım gerekçesi

Kapsam: `arayuz/` klasöründeki beş ekran (Next.js, TypeScript, durgun dışa aktarım). Hazırlanma: 28 Aralık 2026.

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
| Görev | `/` | Canlı uçuş, hüküm, neden, harita, zaman şeridi |
| Değişim | `/degisim/` | Onarım önerilerini eski ve yeni görüntüyle karşılaştırıp karar vermek |
| Onarım geçmişi | `/onarim/` | Neyin ne zaman onaylandığı, geri alma |
| Kayıt oynatma | `/kayit/` | Aynı uçuşu farklı haritalarla yeniden izlemek |
| Sonuçlar | `/sonuclar/` | Ölçümler, tutmayan ölçütler ve sınırlar |

```text
+----------------------------------------------------------------+
| Yitik Harita   Görev  Değişim  Onarım  Kayıt  Sonuçlar   [tema] |
| Simülasyon. Kareler drone mozaiğinden üretildi ...              |
+----------------------+-----------------------------------------+
| Konum 28 m kadar     |                                         |
| yanılabilir.         |        harita, yol, çember              |
| Yavaşlayın. ...      |                                         |
| Neden emin değil     |                                         |
| [kamera karesi]      |                                         |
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

## Ek: son denetim (29 Aralık 2026)

Docker demosunda, gerçek veriyle (Canoas paketi), beş ekranda yapıldı: 320, 390, 768 ve 1280 px, açık ve koyu tema.

- axe (WCAG 2.2 A ve AA): beş ekranda 0 ihlal. Kontrast, yatay kaydırma, dokunma hedefi, odak ve metin büyütme eşikleri tutuyor.
- Üç görev baştan sona denendi: canlı uçuşta konum ve güven, emin olunmayan karede neden, onarımı onaylama, geri alma ve onarılmış
  haritayla uçma. Konsolda hata yok.
- Denemede bulunup düzeltilenler: onarılmış haritayla uçuş açılmıyordu ve ekran nedenini söylemiyordu; haritasız kayıt "hedefe
  vardı" diyordu, oysa araç 32 m uzaktaydı; demodaki görüntülerin kaynağı ekranda yazmıyordu.
- Aracın işaretleyip hata saymadıklarımız: art arda gelen menü bağlantılarını klavye tuzağı sanması, ekranda gizli başlığın
  "taşması", yan sütundan haritaya geçişi sıra hatası sayması, yüksek kontrastta ana düğmenin kenarlığını sayfayla değil kendi
  zeminiyle karşılaştırması, metin içindeki bağlantıda kenarlık araması.
