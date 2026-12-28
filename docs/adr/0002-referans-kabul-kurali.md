# ADR 0002: Referans kaymasının kabul kuralı

Tarih: 28 Aralık 2026. Konum bulma karşılaştırmaları koşulmadan önce yazıldı. (Yalnız kodun çalıştığını görmek için iki Florida
bölgesinde 20'şer karelik deneme yapılmıştı; o denemede bu kural etkili değildi.)

## Durum

Kayma, bölgeyi 200 m'lik bloklara bölüp her blokta faz bağıntısıyla ölçülüyor, sonra birbirine 3 m'den yakın en büyük küme alınıyor.
ADR 0001 yalnız kalan belirsizliği (u_ref ≤ 8,3 m) şart koşuyordu. İlk hazırlıkta iki sorun görüldü:

1. Çok bloklu bir bölgede 3 blok şans eseri uzlaşabilir.
2. Rio Grande do Sul'daki Cruzeiro do Sul mozaiklerinde sel tarlaları ve yolları çamurla örtmüş. Kayma ölçülemiyor.

## Karar

Bir harita ancak şu üçü sağlanırsa ana değerlendirmeye girer: en az 3 blok uzlaşıyor, uzlaşanlar güçlü blokların en az yarısı,
u_ref ≤ 8,3 m. 12'den az blok çıkan küçük bölgede blok adımı 100 m yerine 40 m olur.

## Bilinen yanlılık

Bu kural **en çok değişen yerleri dışarıda bırakır**, çünkü orada referans ölçülemiyor. Ana sonuçlar bu yüzden iyimserdir. Atılan
bölgeler sayılarıyla raporlanır. Ayrıca ikincil bir analiz yapılır: ölçülemeyen bölgede kayma sıfır sayılır ve yalnız 50 m'yi aşan
hatalar "yanlış" kabul edilir (ölçülebilen haritalarda kayma bundan çok küçük).
