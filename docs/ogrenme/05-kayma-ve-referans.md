# 5. Doğru cevabı nereden biliyoruz?

Kod: `src/yitik/kayma.py`, `src/yitik/referans.py`; karar kayıtları ADR 0002, 0003 ve 0004.

## Sorun

Drone mozaiği ile uydu haritası aynı koordinat sisteminde olsa da birbirine göre birkaç metre kayıktır. Bu kayma düzeltilmezse
"hata" diye haritanın kendi hatasını ölçeriz. Ama kaymayı, sınadığımız eşleştiriciyle ölçersek kendi kendimize not vermiş oluruz.
Bu yüzden bağımsız, öğrenilmemiş bir yöntem kullanılır.

## Faz bilgisiyle kayma ölçmek

İki görüntüden birini diğerinin üstünde kaydırıp en iyi uyumu aramak pahalıdır. Fourier dönüşümü bunu tek seferde yapar:

    uyum(kayma) = TersFourier( eşlenik(F(A)) · F(B) )

En yüksek tepe kaymayı verir. Parlaklık yerine **kenar yönü** kullanılır, çünkü mevsim ve ışık parlaklığı değiştirir, yolun yönünü
değiştirmez. Açı ikiyle çarpılır (`z²/|z|`); böylece aydınlıktan karanlığa ve karanlıktan aydınlığa geçen aynı kenar aynı sayılır.

Güven ölçüsü: en yüksek tepenin, 3 m'den uzaktaki ikinci tepeye oranı.

## Neden tek bir kayma yetmedi?

Büyük bölgelerde kayma sabit değildir; uydu görüntüsü arazide yer yer farklı esner. Bu yüzden 200 m'lik bloklarda ölçülür ve yumuşak
bir kayma alanı kurulur (ADR 0003).

## Kendini sına

1. Bu ölçüm yanlışsa ne olur? (Bütün hatalara eklenir. Bu yüzden haritaya yapay kayma verilip geri bulunuyor mu diye sınandı ve
   kalan belirsizlik `u_ref` olarak yazıldı.)
2. Afet görmüş bölgede ne değişir? (Değişen bloklar uyuşmaz; kayma yalnız değişmeyen bloklardan bulunur.)
