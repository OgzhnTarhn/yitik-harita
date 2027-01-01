# ADR 0026: Görüntüyle geri dönüş

1 Ocak 2027. Yedi ölçüm uçuşunun görüntüsüne bakılmadan **önce** yazıldı. Ayarlar yalnız iki keşif uçuşunda (ADR 0022) seçildi.

## Neden

Harita hiç işe yaramazsa ve uydu konumu yoksa araç yalnız görüntüden ölçtüğü hareketle gider; sapması yolla büyür. Ama geldiği yeri birkaç dakika önce kendisi
görmüştü. Giderken gördüğü kareleri saklayıp dönüşte onları tanırsa sapma büyümez. Warren ve ark. ([2018](https://arxiv.org/abs/1809.05757)) bunu 450 m'lik yolda, gidilen
yolun üstünden dönerek gösterdi.

## Ne yapılıyor

1. **İz.** Gidişte her kare, görüntüden ölçülen hareketin gösterdiği yere bırakılır. İz gerçek yerinden sapabilir; başı başlangıç noktasıdır, bu yeterli.
2. **Dönüş.** Konuma en yakın üç iz karesiyle eşleşme aranır (ALIKED ve LightGlue, uçuşta zaten kullanılanlar). En az 150 ortak nokta veren ve tahminden çok
   uzak olmayan eşleşme konumu ize göre düzeltir.
3. **Yer belirsizse** (belirsizlik 10 m'yi geçince) 12 kareye kadar bakılır. Dönüş virajında kareler ortak yer görmediği için bu gerekli.

Harita ve GPS kullanılmaz. Kod: `src/yitik/donus.py`.

## Veri

RescueNet'in gerçek drone kareleri (ADR 0022). Uçuşlar tarama uçuşudur: araç bir şeridi gider, yaklaşık 30 m yandaki şeritten ters yönde döner. Her **gidiş ve ters yönlü
dönüş şeridi** bir dönüş sayılır. Dönüş şeridi başlangıcın en çok 60 m yanından geçmiyorsa yarım kalmıştır, sayılmaz. Böylece keşifte 13, ölçümde 45 dönüş var.

Bu, aynı yolun üstünden dönmekten zordur: araç ters yöne bakar ve karelerin yalnız bir kısmı ortaktır. Pusula ve yükseklik hatası yapay eklenir (ADR 0022'deki gibi).

| Koşul | |
|---|---|
| Temiz | Bütün kareler gelir |
| Kesinti | Dönüş şeridinin 4. karesinden başlayarak 10 kare (yaklaşık 180 m) görüntü yok; araç son hızla gittiğini varsayar |

Her koşulda iki yol karşılaştırılır: **iz** ve **yalnız hareket**. Hata, başlangıca en yakın geçilen karede gerçek yerden uzaklıktır.

## Ölçüt

| | Ölçüt |
|---|---|
| Eve varış, temiz | Dönüşlerin en az %90'ında hata en çok 25 m |
| Eve varış, kesinti | Dönüşlerin en az %80'inde hata en çok 25 m |
| İzin yararı | Kesintide ortanca hata, yalnız hareketin en çok yarısı |
| Yanlış düzeltme | Kabul edilen düzeltmelerin en çok %1'i gerçekten 25 m'den çok şaşar |

Oranlar önce uçuş içinde, sonra uçuşlar arasında ortalanır. Bir kez ölçülür.

**Geliştirmede görülen.** 13 dönüşün temiz koşulda 13'ü, kesintide 12'si 25 m içinde. Yalnız hareket temiz koşulda da çoğu zaman yeterli: gidişte ve dönüşte pusula ve
yükseklik yanlışı birbirini götürüyor. İzin asıl yararı kesintide ve virajda bekleniyor.

## Sınırları

- En uzun gidiş-dönüş yaklaşık 2 km; gidiş ile dönüş arasında dakikalar var, saatler değil. Işık ve gölge neredeyse aynıdır.
- Gerçek konum drone'un GPS'idir. Keşif uçuşlarının birinde ters yöne giden karelerin arasında 13-15 m sabit fark görüldü; GPS'in geç yazması olabilir, nedeni
  kesin değil. Bu fark hataya eklenir.
- Ürüne (C++ motoru, ekran) girmedi; önce işe yarayıp yaramadığı ölçülüyor. Dönüş yolunda engelden kaçınma yoktur.
