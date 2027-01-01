# ADR 0025: Uçuştan önce harita sağlığı

1 Ocak 2027. Bu dosya ölçümden **önce** yazıldı.

## Soru

Uçuştan önce, yalnız uydu haritasına bakarak "burada konum bulunur", "burada bulunmaz" denebilir mi? Yerler arası fark çok büyük: aynı sistem bir mahallede
karelerin %90'ını, başka birinde %10'unu buluyor. Operatör bunu uçmadan önce görebilirse yolunu ona göre çizer.

Haritaya bakarak bilinemeyecek şey de var: afetin neyi değiştirdiği. Bu yüzden çok yüksek bir isabet beklenmiyor.

## Yöntem

Haritanın her noktası için 130 m'lik parçadan iki tür ölçü çıkarılır:

1. **Doku:** kenar, köşe, ince ve kalın ayrıntı, renk, tekrar eden desen, koyu ve düz alan oranı (14 sayı).
2. **Benzersizlik:** parça, haritanın 300 m çevresinde kendisi dışındaki yerlere ne kadar benziyor (ADR 0023'teki yerleşim skoruyla). Benzeri çok olan yer karışır.

Bunlardan "tek kare 25 m içinde bulunur" olasılığını veren bir model geliştirme yerlerinde eğitilir. Model türü ve ölçüler, yeri dışarıda bırakan çapraz
doğrulamayla seçilir, sonra kilitlenir.

Geliştirme keşfi (yalnız doku): yeri dışarıda bırakınca AUC 0,75; tek başına köşe sayısı da 0,75.

## Ölçüm

Ayarlarda hiç kullanılmamış iki küme, bir kez:

- ADR 0017'deki uydu-uydu mahalleleri (afetten önceki ve eski tarihli haritalar),
- ADR 0019'da açılan beş yeni bölge.

Başarı, bugün yayında olan sistemin o karedeki sonucudur.

| | Ölçüt |
|---|---|
| Ayırma | İki kümede birlikte, her yer eşit ağırlıkla, AUC en az 0,70 |
| Yararlı mı | "Zayıf" denen alanlardaki başarı, "iyi" denen alanlardakinden en az 15 puan düşük |

Tutmazsa arayüze konmaz. Tutarsa Görev ekranına, yol çizilmeden önce açılan bir harita katmanı olarak eklenir; iki renk ve yazıyla (iyi, zayıf), sayı
vermeden.

**Beklenti.** Doku ölçüleri yerler arasında çalışıyor ama yeni iki küme farklı algılayıcılardan; 0,70 civarında, ucu ucuna bir sonuç bekleniyor.
