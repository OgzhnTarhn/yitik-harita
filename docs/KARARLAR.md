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
7. **Faz 2 kapısı ilk yöntemle tutmadı, ölçüt değişmedi** (ikinci yöntem için bkz. 35)**.** Sınır %90'dı; ölçülebilen 52 haritanın %84,6'sı, bütün 58 haritanın %75,9'u dört sınama
   kaymasında da 1 m içinde kaldı. Tek düzeltme turu (geniş pencere, doğrusal alan) oranı belirgin değiştirmedi. Karar: kapsam
   daraltıldı; ADR 0002 kuralını geçen 49 harita (19 grup) ana değerlendirmede, geçemeyen 9'u dışarıda. Dışarıda kalanların çoğu
   en çok değişen (sel çamuru) ya da en dik yerler; bu, sonuçları **iyimser** yönde etkiler ve sınırlar bölümünde yazılır.
8. **Yazarlar arasında `orkestra` yerine konsey yazarları (Gemini) kullanıldı.** EVREN anahtarı aynı anda kullanıcının başka
   oturumunda çalışıyordu; aynı kotayı bölüşmemek için. İş bölümü ve doğrulama değişmedi.
9. **Torch ana bağımlılık değil.** Demo ve CI ONNX ile çalışır; torch yalnız `model` grubunda (ölçüm ve model aktarımı).
10. **Bağımsız incelemenin bulguları Faz 4 ve 5 ölçülmeden düzeltildi (ADR 0006).** Eşit puanlı karelerin cezalandırılması, zehirleme
    karelerinin eski sınırı taşıması gibi sekiz ölçüm hatası vardı. Üç bulgu gerekçesiyle kabul edilmedi.
11. **Onarım deneyi 8 çiftten 6'ya indi (ADR 0004 eki).** valenzuela ve canoas'ta örtüşme çok küçük. Kalanın ikisi afet, dördü
    kontrol çifti; afet bölgelerinin geneli için iddia kurulamaz.
12. **Faz 3 kapısı ALIKED ile ilk ölçümde tutmadı; tek düzeltme turu yapılıyor (ADR 0007).** Medyan hata 2,4 m, başarı %56 (sınır
    %70). Seçenekler: ölçütü gevşetmek (yasak), kötü bölgeleri atmak (sonuca bakarak seçmek olur), veri hazırlığındaki kusuru
    düzeltmek. Üçüncüsü denendi: kontrast eşitleme başarıyı 8,5 puan düşürdü, 10 aday eşiğin altında kaldı; ayar değişmedi.
13. **Deney kuyruğu ALIKED öne alınarak yeniden sıralandı.** Faz 4-6 yalnız onun sonuçlarına bağlı; LoFTR, RoMa ve SIFT sonra koşar.
14. **Onarım deneyinde ölçülen 6 çift var: 3 afet, 3 kontrol (ADR 0004 ek 2).** Crawford ve ruai-ward-yeni de örtüşmeden düştü;
    Canoas'ın 28 Mayıs uçuşuyla iki afet çifti eklendi. İkisi aynı yerden olduğu için afet tarafı 2 coğrafi gruptur.
15. **Faz 3-4 sonuçlarının bağımsız incelemesi (Gemini), dokuz bulgu.** Kodda düzeltilen: değişim tablosunda her cevabı kabul eden
    eşik yerine seçilen 25 m kuralı; rol geçişinde ortak coğrafi grup; neden modelinin birleşik sorunda sınanması; ilk adımların
    dahil edildiği uçuş tablosu; eşli eski-güncel karşılaştırması; grup medyanı. Ölçütler ve hükümler değişmedi. Rapora kısıt
    olarak giren: cevapsız kare sınır ayarında sıfır hata sayıldığı için sistem az cevap verdikçe sınır daralır; sınır, referansın
    kendi belirsizliğini kapsamaz; Faz 4, Faz 3 kapısını tutturamayan eşleştiriciyle ölçülmüştür.
16. **Neden modeli "harita değişmiş" demez (ADR 0005 eki).** Bu ayrımın AUC'si şanstan ayırt edilemiyor.
17. **Onarım kapısı tuttu, ama değişime özgü yarar gösterilemedi (ADR 0009).** Kontrol çiftleri afet çiftlerinden çok kazandı.
    Varsayılan politika üç kapıdır: hata yokken "yalnız sınır"dan az kazandırır, konumu yanlış uçuşta çok daha az zarar verir.
18. **RoMa önce kontrol bölgelerinde koşar.** Bölge başına sekiz dakikayı geçtiği için sıra değişti: Faz 3 hükmü yalnız kontrol
    gruplarının eski haritasına bakar. Kapsam ve kare sayısı aynı, afet bölgeleri ardından gelir. Karar RoMa'nın hiçbir sonucu
    görülmeden verildi. LoFTR'nin hükmü o sırada belliydi: %64, sınır %70.

## 29 Aralık 2026

19. **Kapalı döngünün ölçüsü ölçümden önce yazıldı.** Altı onarım çifti, çift başına beş uçuş, aynı rotalar üç hâlde: eski harita,
    onarılmış harita (üç kapı), yalnız odometri. Varış = araç son noktaya vardığını sanıyor **ve** gerçekten en çok 25 m uzakta.
    Vardığını sanıp uzakta olmak ayrı sayılır, belirsizlikte durmak da ayrı. Bu bir kapı değildir; Faz 5'in kareler üzerindeki
    kazancının uçuşa yansıyıp yansımadığını gösterir. Aracın hareketi noktasal kütledir, otopilot benzetimi değildir.
20. **C++ motorunda ONNX bellek havuzu kapatıldı.** İşlemcide tepe bellek 5 GB'ı aşıyordu (sınır 2 GB). Bu, Faz 6 kapısının tek
    düzeltme turudur; işlemci ve ekran kartı süreleri bu ayarla ölçülür.
21. **Kapalı döngüde rota alana sığan en uzun boydur** (1200, 800, 600, 400 m). Asheville'in alanı 518×424 m olduğu için 1200 m'lik
    rota hiç kurulamadı. Karar, hiçbir uçuşun sonucu görülmeden verildi; oradaki uçuşlar 400 m, ötekiler 1200 m.
22. **Ekran kartı sürücüsü uçuş ortasında hata verirse** (`CUDA failure 999`, WSL) sunucu yeniden açılır ve o uçuş aynı tohumla
    baştan koşulur. Bitmiş uçuş yeniden koşulmaz; kaç kez olduğu sonuçla birlikte yazılır.
23. **Kapalı döngüdeki iki yanlılık, sonuçlar toplanmadan düzeltildi.** Bağımsız inceleme buldu: sunucu ilk karedeki hareketi (~20 m)
    atlıyordu, bu yalnız odometriyle uçuşu olduğundan kötü gösterirdi; ara adımlarda rüzgâr aracın tahminine sızıyordu, bu da
    hepsini olduğundan iyi gösterirdi. O ana kadar bitmiş beş uçuş silindi ve baştan koşuldu. Aynı incelemeden sunucuya girdi
    sınırları eklendi (yükseklik, eğim, görüş açısı, kare boyutu).
24. **İncelemenin kabul edilmeyen bulguları.** Filtre, hata sınırı 25 m'yi aşan ölçümü de olasılığıyla ağırlıklandırarak kullanır; bu
    Python'daki tasarımın aynısıdır. DINO küçültmesi Python ile aynıdır. Harita özelliklerini önceden hesaplamak süreyi belirgin
    düşürebilir, ama Faz 6'nın tek düzeltme turu kullanıldı; sonraki iş olarak kaldı.
25. **Kapalı döngü rotaları ilk uçuşun alanıyla sınırlandı.** İlk hâlde rota ikinci uçuşun bütün görüntüsünde kuruluyordu; Canoas'ta beş
    rotanın ikisi haritanın tamamen dışına düşüyordu. Denetim rotaların yerine bakılarak yapıldı; o sırada yalnız Asheville'in uçuşları
    bitmişti (hepsi varmıştı) ve onlar da baştan koşuldu. Rota boyu alana göre değişir (600-1200 m, Asheville'de yaklaşık 200 m).
26. **Demo bölgesi Canoas (Brezilya, 2024 sel).** İki uçuşun mozaiği de CC BY 4.0 ve rota 1200 m sürüyor; Asheville'de rota ~200 m
    kalıyordu. Uydu haritası Maxar Open Data, CC BY-NC 4.0; paket bu yüzden bütün olarak CC BY-NC 4.0 sayılır ve öyle etiketlenir.
    Üç kayıtta da aynı uçuş (1 numaralı) kullanıldı; seçim kapalı döngü sonucu bilinerek yapıldı, haritasız uçuşun nasıl yanıldığını
    göstersin diye. Oranlar demodan değil 90 uçuşluk ölçümden okunur.
27. **RoMa yalnız kontrol bölgelerinde ve eski haritada ölçülür.** Bölge başına 8 dakikadan uzun sürüyor. Faz 3 kapısı yalnız bu
    koşula bakıyor; afet bölgelerindeki karşılaştırma ALIKED + LightGlue ile zaten yapıldı.
28. **Ham kare denemesi (ODM Caliterra) yapılmadı.** Karelerde pusula ve eğim bilgisi yok, oysa boru hattı ikisini de girdi olarak
    istiyor; yönü tahmin ederek ölçmek başka bir yöntemi sınamak olurdu. Sınırlar bölümünde "gerçek kamera karesiyle denenmedi" yazar.
29. **Canlı demo ekran kartı istiyor.** Motor işlemcide kare başına ~40 saniye sürüyor. `docker compose up` kayıtlı uçuşlarla
    işlemcide de çalışır; canlı uçuş için `docker-compose.gpu.yml` eklenir.
30. **Faz 3 kapısında ortanca hata iki türlü okunur, ikisi de tutmalı.** ADR 0001 birimi "önce grup içi" diye tanımlıyor, ADR 0007 ise
    ortancayı bütün karelerin havuzundan okumuştu. Bağımsız inceleme bunu fark etti. LoFTR'de fark büyük: havuzda 3,2 m, grup
    ortalamasında 54,9 m, çünkü üç yerde her kareye cevap verip çoğunda yanılıyor. RoMa'nın dokuz grubundan yalnız biri bitmişken
    yazıldı: kapı ancak iki okuma da 15 m'nin altındaysa ve başarı %70'i geçerse tutar. Kapıya yalnız bütün kontrol bölgelerini
    ölçen eşleştirici girer.
31. **Son inceleme (Gemini, 14 bulgu).** On dördü de kabul edildi. İkisi hesapta düzeltildi (yukarıdaki madde; zehirli karelerin payı
    artık yer içinde birleştiriliyor, kapı sayıları değişmedi). Kalanı anlatımdaydı: koşullu yanlış güven, çift çift onarım sonucu,
    motorun güveninin ayrıca ölçülmediği, elenen harita sayısı ve kapıların bedeli README'ye eklendi.
32. **Faz 3 kapısı RoMa ile tuttu, sistem ALIKED ile kaldı.** RoMa daha çok kare buluyor ama kare başına yaklaşık beş saniye sürüyor.
    Eşleştirici değiştirilseydi hata sınırı, onarım ve motor baştan ölçülecekti ve motor hedefinden daha da uzaklaşacaktı. Ayrıntı ADR 0007.
33. **README incelemesi (Gemini, 10 bulgu).** Hepsi kaynaktan doğrulandı ve metne işlendi: uçuş filtresindeki yanlış güven (%3,7), ölçüme
    girmeyen ilk 200 m, 200 m'lik başlangıç varsayımı, motor karşılaştırmasının paydası, elenen çiftler ve Türkiye testinin plandan
    saptığı yerler. Türkiye verisi yeniden ölçülmedi, yalnız var olan sonuç dosyası daha açık anlatıldı.
34. **Filtre kurtarması varsayılan olmadı (ADR 0012).** İki tur denendi. İkisi de filtre ölçümünü geçti, ikisi de kapalı döngüde
    gereksiz duruş yaptı: birincide 10 uçuşta üç, ikincide 18 uçuşta bir. Birincide tek, ikincide art arda gelen üç yanlış eşleşme belirsizliği
    50 m'nin üstüne çıkardı. Kullanıcı kısa ölçüm istediği
    için kapalı döngü 60 yerine 18 uçuşta kesildi. Filtre eski ayarında; kurtarma kodda açılabilir bir ayar olarak duruyor.
35. **Hizalama kapısı ikinci yöntemle tuttu, ama iki sayı birlikte verilir (ADR 0013).** 58 haritanın 54'ü geçti. Bağımsız iki yarının da
    uyuşması istenince 49'a iniyor. Yayımlanan konum sonuçları eski referansla hesaplandı ve değiştirilmedi.
36. **Motor kapısı ikinci ölçümde tuttu, ilk ölçüm silinmedi (ADR 0014).** Süre 829 ms'den 366 ms'ye indi. Python'la eşlik aynı ayardaki Python'a göre
    ölçüldü; eski karşılaştırmayla fark hâlâ %7,2, bu yüzden iki sayı birlikte verilir. Bellek sınırın yalnız 15 MB altında: motora yeni bir şey
    eklenirse önce bellek ölçülür.
37. **Gerçek kare ölçümü beklentiden çok iyi çıktı, ama ana sonuç yapılmadı (ADR 0015).** VPAIR'de 199 karenin 190'ı 25 m içinde bulundu; beklenti
    %30-50'ydi. Harita güncel hava fotoğrafı, uçak yüksekte ve harita dar bir şerit olduğu için bu sayı uydu haritalı sonuçlarla yan yana konmaz.
    Kareler depoya ve demoya girmez.
38. **Filtre, hareketin belirsizliğini öğrendi; ayar yalnız görüntüden hareket için (ADR 0016).** İlk ölçümde eski ayar bilinmeyen hareket hatasına dayanamadı.
    Düzeltme görülmüş uçuşlarda seçildi, kilitlendi ve yeni uçuşlarda bir kez sınandı. Yayımlanan uçuş sonuçları ve C++ motoru eski ayarda kaldı: orada hareket
    hâlâ yapay. Motora taşımak ayrı iştir ve önce bellek ölçülür (karar 36).
39. **GPS uyarısı eklendi, ama motor kayıtlarındaki yanlış alarm gizlenmedi (ADR 0018).** Ayrılmış 152 uçuşta ölçütlerin hepsi tuttu. C++ motorunun 60 kaydında yanlış
    alarm %6,3 ile %5 sınırının üstünde; eşik sonradan değiştirilmedi, sayı README'de duruyor.
40. **Kaybın nedeni afet, haritanın yaşı değil (ADR 0017).** Afetin payı dört yerin üçünde görüldü, 2-4 yıllık yaşın payı dört şehrin hiçbirinde. Kareler uydudan kesildiği
    için oranlar drone sonuçlarıyla yan yana konmaz. Ana sonuç tablosu değişmedi; yalnız "ayrılamıyor" cümlesinin yanına bu deney yazıldı.
41. **Pusula düzeltmesi ve arazi yüksekliği eklenmedi (ADR 0020).** Filtre pusula hatasını konumlardan zaten öğreniyor; yönü ayrıca ölçmek %16,5 kazandırdı, şart %25'ti. Gerçek
    karelerde hata %10 eğime kadar eğimle büyümedi. İkisi de motora yeni kod ve bellek getireceği için bırakıldı.
42. **"Bu bölgede harita tutmuyor" uyarısı eklenmedi (ADR 0021).** Yalnız eşleşen kare sayısına bakan 36 kuralın hiçbiri yanlış alarmı %5'in altında tutamadı. Filtrenin
    belirsizliği de katılınca yanlış alarm kalmadı ama haritasız yolların yarısından azı yakalandı. Konum haritasız yolda iyi taşındığı için ekranda kalan yol göstergesi yeterli görüldü.
43. **Görüntüyle geri dönüş işe yaradı, araştırma kodunda kaldı (ADR 0026).** Gerçek drone karelerinde hedeflerin dördü de tuttu. Motora taşımak bellek ister (giderken görülen
    karelerin özellikleri saklanır) ve belirsizliği "ize göre" olduğu için ekranda ayrıca anlatılması gerekir; ikisi de ayrı iş.
44. **ONNX Runtime'ın kullanım bilgisi gönderimi kapatıldı.** Kütüphanenin 1.32 sürümü bu bilgiyi varsayılan olarak Microsoft'a HTTPS ile gönderiyor (kendi `Privacy.md` dosyası). İnternetsiz çalışması
    gereken bir motor dışarıya bağlanmamalı. `ORT_DISABLE_TELEMETRY` motorun ve demo sunucusunun içinde, kütüphane yüklenmeden verilir; böylece nasıl çalıştırılırsa çalıştırılsın kapalıdır.
45. **Yerleşimli arama varsayılan olmadı (ADR 0023).** Görülmemiş 21 yerde tek kare başarısını 4,1 puan artırdı, şart 5 puandı; öteki üç ölçüt tuttu. Eşik sonradan değiştirilmedi. Arama artık doğru yeri
    buluyor, zor yerlerde darboğaz eşleştirmede kaldı. C++ kodu motorda duruyor ama yayındaki haritalarda kapalı; hız, bellek ve kapalı döngü ölçümü bu yüzden yapılmadı.
