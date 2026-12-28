# 2. Aynı yeri iki farklı görüntüde bulmak

Kod: `src/yitik/aday.py`, `src/yitik/eslestir.py`, `src/yitik/konumla.py`.

## İki adım

Harita büyüktür, kare küçüktür. Kareyi bütün haritayla karşılaştırmak hem yavaş hem yanıltıcıdır. İki adım kullanılır:

1. **Aday bulma (retrieval).** Harita 130 m'lik parçalara bölünür. Her parça ve kare, DINOv2 ağıyla 768 sayılık bir vektöre
   çevrilir. Birim uzunluğa getirilmiş iki vektörün iç çarpımı benzerliktir (kosinüs). Filtrenin gösterdiği çevrede en benzer
   parçalar aday olur; birbirine 60 m'den yakın adaylardan yalnız biri kalır.
2. **Nokta eşleştirme.** Her adayda ayrıntılı eşleşme aranır ve konum çözülür. En çok iç nokta veren aday kazanır.

## Üç eşleştirici türü

| Tür | Örnek | Nasıl çalışır | Zayıf yanı |
|---|---|---|---|
| Klasik | SIFT | Köşe benzeri noktalar bulur, çevresindeki gradyan yönlerini 128 sayıyla anlatır | Mevsim, ışık ve sensör değişince tanım değişir |
| Seçici, öğrenilmiş | ALIKED + LightGlue | Noktaları ağ bulur; dikkat (attention) katmanı iki görüntünün noktalarını birbirine bakarak eşler, eşi olmayanı eler | Dokusuz yerde nokta bulamaz |
| Yoğun | LoFTR, RoMa | Nokta seçmeden bütün pikseller için eş arar | Yavaş, belleği çok; eşi olmayan yerde de eş uydurabilir |

LightGlue'nun eleme yeteneği bu projede önemlidir: harita değişmişse doğru cevap "eş yok" olmalıdır.

## Neden önce yönü ve ölçeği düzeltiyoruz?

Pusula ve barometre ölçümüyle kare kuzeye çevrilir ve harita çözünürlüğüne getirilir. Kalan fark küçük olur; ağ da eğitildiği
türden bir görüntü çifti görür. Bu, ağı değiştirmeden kazanılan başarıdır.

## Kendini sına

1. Neden yalnız iç nokta sayısına bakıp "doğru" diyemeyiz? (Tekrar eden desen, örneğin aynı tip çatılar, yanlış yerde de tutarlı
   eşleşme verebilir.)
2. İkinci en iyi adayın iç nokta sayısı neden bilgi taşır? (İki uzak aday birbirine yakın puan alıyorsa sistem kararsızdır.)
