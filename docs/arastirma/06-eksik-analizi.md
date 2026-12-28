# Eksik analizi: bu projeye sert itirazlar (28 Aralık 2026)

Her itiraz için bir karar var: **kabul** (kapsam değişti), **önlem** (deney bunu ölçecek) ya da **sınır** (çözülemiyor, açıkça
yazılacak). Kaynaklar 01-04 numaralı araştırma dosyalarında.

## 1. "Eski harita konum bulmayı bozuyor, bunu zaten biliyoruz."

Doğru. OrthoSLAM gerçek uçuşta, 2611.37888 uydu görüntüsüyle ölçmüş. **Kabul:** "ne kadar bozuluyor" artık ana iddia değil,
kurulumun doğru çalıştığını gösteren ilk adım. Ana iddia onarımın yararı ve zararı ile yanlış güvenin ölçümü.

## 2. "Drone ile haritayı güncellemek de yeni değil."

Doğru. Wing patenti bunu istemlerine yazmış, kara araçlarında harita bakımı yazını geniş. **Kabul:** yeni diye sunmuyoruz.
Katkı, yanlış konumla yapılan onarımın verdiği zararı ve kapıların bu zararı ne kadar önlediğini ölçmek.

## 3. "Elinizde drone karesi yok, mozaik var."

Doğru ve en ağır itiraz bu. Mozaikten üretilen karede eğik bakış, bina yan yüzleri, hareket bulanıklığı ve mercek bozulması tam
yok. **Sınır + önlem:** her yerde "gerçek afet alanından drone mozaiği, benzetilmiş kamera" yazılacak. Ayrıca ham kareleri olan
bir uçuşta aynı yöntem hem ham kareyle hem mozaikten üretilen kareyle denenip aradaki fark ölçülecek.

## 4. "Bozulma harita değiştiği için değil, sensör, mevsim ve ışık farkı yüzünden olabilir."

Haklı. **Önlem:** aynı kare iki haritayla denenir: afet öncesi Maxar ve afetten birkaç gün sonraki Maxar. İkisi de aynı tür uydu
görüntüsü. İki sonuç arasındaki fark, sensör farkından büyük ölçüde arınmış harita eskimesi etkisidir. Ayrıca afet yaşamamış
kontrol bölgeleri var.

## 5. "Referans konumunuz da hatalı; ölçtüğünüz şey mozaik kayması olabilir."

Haklı. Drone mozaiklerinde ortalama 2,46 m, uç değerde 8,4 m kayma bildirilmiş. **Önlem:** kayma, sınanan eşleştiricilerin hiçbiri
kullanılmadan ölçülür; ölçüm aracı bilinen kayma eklenerek sınanır. Ana hata eşiği 25 m, yani kaymadan çok büyük. Eşiğe referans
belirsizliğinden yakın kareler ayrıca raporlanır.

## 6. "Sekiz Türkiye bölgesiyle istatistik yapılmaz."

Doğru. Üstelik beşi Antakya'da ve birbirine komşu; bağımsız grup sayısı dört. **Kabul:** Türkiye sonucu garanti değil,
betimleyici sonuçtur. Kalibrasyon Türkiye dışındaki 21 coğrafi grupta yapılır.

## 7. "Conformal garanti, harita değişince geçersizdir."

Doğru. Garanti, yeni bölgenin kalibrasyon bölgelerine benzemesini ister. **Kabul:** "garanti" yerine "ölçülmüş kapsama" denir.
Kontrol bölgelerinden afet bölgelerine ve diğer ülkelerden Türkiye'ye geçişte kapsamanın ne kadar bozulduğu asıl sonuçtur.

## 8. "Bir bölgeyi dışarıda bırakınca kapsama zaten tutar; bu başarı değildir."

Doğru, yöntemin aritmetiği bunu sağlıyor. **Kabul:** kapsama tek başına başarı sayılmaz. Sınırın genişliği, en kötü bölge ve
geçiş denemesi birlikte raporlanır. Kapı ölçütü sınırın işe yarar genişlikte olmasını da ister.

## 9. "Öğrenilmiş güven modeli, eşleşme sayısından iyi olmayacak."

Olası: koksalan/gnss-denied-nav tam bunu bulmuş (10, 12 ve 11 kötü konum). **Önlem:** eşleşme sayısı ve elle yazılmış basit kural
temel yöntemdir. Öğrenilmiş model ancak bölge dışarıda bırakılarak belirgin iyi çıkarsa seçilir. Çıkmazsa basit kural kalır.

## 10. "Neden ayrımı için doğru etiketiniz yok."

Haklı; kimse "bu kare harita eski olduğu için başarısız" diye etiket vermiyor. **Önlem:** etiket karşı-olgusal deneyle kurulur.
Kare eski haritada başarısız, güncel haritada başarılıysa neden haritadır. Bozulmuş karede başarısız, temiz karede başarılıysa
neden görüntüdür. İkisi de değilse ve doku azsa neden arazidir. Etiketin kendisi de kusurludur ve böyle yazılır.

## 11. "İkinci uçuş aynı mozaikten kesilirse onarım kusursuz görünür."

Doğru. **Önlem:** ana onarım sonucu yalnız aynı yerin **farklı tarihli iki uçuşundan** gelir. Aynı mozaikle yapılan deneme ayrı
satırda ve "iyimser" etiketiyle verilir.

## 12. "Onarımı sadece kendi yarattığınız yanlışlarla sınıyorsunuz."

Kısmen haklı. **Önlem:** iki tür zehirlenme ölçülür: sistemin kendi ürettiği yanlış konumlar ve elle eklenen kaymalar (10, 25,
50 m, yanlış yer, bütün uçuşa ortak kayma). Ortak kayma en zor olanıdır çünkü gözlemler kendi içinde tutarlı kalır.

## 13. "Görsel odometriniz gerçek değil."

Doğru. Mozaikten üretilen karelerle gerçek odometri sınanamaz. **Sınır + önlem:** odometri kayma oranı yazından alınan bir gürültü
modelidir; birkaç kayma oranı denenir. Ham kareli uçuşta gerçek ardışık kareyle bir denetim yapılır.

## 14. "Uydu haritası yerine ortofoto ya da bina haritası kullanılsa sorun kalmaz."

Belki. Afet bölgelerinde güncel ortofoto çoğu zaman yok, vektör haritadaki bina da yıkılmış olabilir. **Sınır:** yalnız optik uydu
haritası inceleniyor; başka harita türleri için iddia yok.

## 15. "Bu bir ürün mü, araştırma mı?"

Araştırma. Gerçek uçuş yok, gömülü cihaz yok. **Sınır:** README'nin başında yazılacak. Hız yalnız ölçülen bilgisayar için verilir.

## 16. "Afet görüntüsü kullanmak etik mi?"

Görüntüler açık lisanslı ve kurtarma amacıyla paylaşılmış. **Önlem:** kişi, plaka, tekil ev öne çıkarılmaz; demo örneği
Türkiye'den seçilmez; silah ya da hedefleme işlevi eklenmez.

## Bu analizin değiştirdiği şeyler

| Önceki plan | Yeni plan |
|---|---|
| Geliştirme verisi CRASAR + NAIP (221 GB, ABD) | OpenAerialMap + Maxar çiftleri: 33 mozaik, 21 grup, 7 ülke, birkaç GB. Saklı testle aynı veri türü |
| Yalnız afet öncesi harita | Aynı kare için afet öncesi **ve** afet sonrası uydu haritası |
| Aynı mozaikten ikinci uçuş | Farklı tarihli ikinci uçuş |
| Hata garantisi | Ölçülmüş kapsama ve ne zaman bozulduğu |
| Ana soru: ne kadar bozuluyor | Ana soru: onarım yarar mı, zarar mı verir; yanlış güven ne kadar |
