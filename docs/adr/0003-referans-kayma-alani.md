# ADR 0003: Referans tek sayı değil, kayma alanı

Tarih: 28 Aralık 2026. Faz 2 kapısının tek düzeltme turudur. Eşleştirici karşılaştırması henüz koşulmamıştı; yalnız fl-lcmc ve
fl-stonebridge'de 20'şer karelik bir deneme (SIFT ve ALIKED+LightGlue) görülmüştü. Bu karar o denemeye bakılarak verilmedi.

## Ne görüldü

İlk ölçümde kapı tutmadı: bilinen kaymalar, ölçülebilen 27 haritanın %81,5'inde 1 m içinde geri bulundu (sınır %90). Bu, hazırlığı biten ilk 32 haritanın ara sonucuydu. İki neden vardı:

1. Arama penceresi 25 m idi. Nepal'deki np-bukacho'da gerçek kayma 18-22 m; sınama kayması eklenince pencerenin dışına çıkıyordu.
2. Tepelik yerlerde kayma bölge içinde düzgün biçimde değişiyor. np-bukacho'da doğudan batıya 500 m'de 17 m. Neden: uydu görüntüsü
   arazi yüksekliğine göre düzeltilirken kalan hata. Tek bir sayı bu bölgelerde yanlış referanstır.

## Karar

- Arama penceresi 45 m.
- Güçlü bloklara RANSAC ile kayma alanı uydurulur: sabit, ya da konuma göre doğrusal. Doğrusal alan ancak en az 6 blokta ve sabit
  alandan en az 2 fazla blokta uzlaşırsa seçilir. Yer boyunca değişim en çok 0,05 m/m.
- ADR 0002'deki kabul kuralı (en az 3 blok, güçlü blokların en az yarısı, u_ref ≤ 8,3 m) aynen durur.
- Kapı sayısı yeniden ölçülür ve tutmasa da olduğu gibi yazılır; başka düzeltme turu yapılmaz.

Kare başına gerçek konum, bu alanla harita çerçevesine taşınır.
