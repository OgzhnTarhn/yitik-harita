# 6. Haritayı onarmak ve zehirlememek

Kod: `src/yitik/onarim.py`, `src/yitik/cizge.py`, `scripts/onarim_deneyi.py`.

## Fikir ve tehlikesi

Drone eski haritayla uçarken yeni görüntü toplar. Bu görüntüyü haritaya yazarsak sonraki uçuş daha kolay konum bulur. Ama görüntü
**yanlış yere** yazılırsa sonraki uçuş yanlış yerde, üstelik emin biçimde konum bulur. Buna harita zehirlenmesi denir.

## Uçuşu toptan düzeltmek: poz çizgesi

Uçuş bitince bütün konumlar birlikte çözülür. Düğümler kare konumlarıdır. İki tür bağ vardır: ardışık kareler arası odometri ve
haritadan gelen konum ölçümü. En aza indirilen toplam:

    Σ ‖x_{i+1} − x_i − a·u_i‖²/σ_o² + Σ ρ(‖x_i − z_i‖/σ_z)

`a`, uçuş boyu sabit ölçek ve yön hatasıdır. `ρ` sağlam kayıptır (Geman-McClure): küçük hatada kare gibi büyür, büyük hatada
doyar. Yanlış ölçüm bu yüzden yolu çekemez. Çözüm üç köşegenli bir doğrusal sistemdir, kare sayısıyla doğru orantılı sürede biter.

`ρ` dışbükey değildir ve kötü başlangıçta yanlış çukura düşebilir. Bu yüzden önce neredeyse dışbükey bir sürümle başlanır, sonra
yavaş yavaş gerçek `ρ`'ya geçilir (GNC).

## Üç kapı

Bir kare haritaya ancak şu üçünü geçerse yazılır:

1. **Hata sınırı:** konumun PL değeri 25 m'nin altında.
2. **Hareketle tutarlılık:** çevredeki ölçümler odometriyle uyuşuyor.
3. **Çevreyle uyum:** kare yere serilince, değişmemiş yerlerde eski haritayla kayma yöntemiyle uyuşuyor. Bu denetim konumu bulan
   ağdan bağımsızdır.

Eski harita hiçbir zaman silinmez. Her yama kaynağını, tarihini ve güvenini taşır; geri alınabilir.

## Yarar ve zarar aynı karede sayılır

İkinci uçuş farklı tarihlidir. Aynı kareler eski ve onarılmış haritayla ayrı ayrı konumlanır. Eskide emin-yanlış olmayan kare
onarılmışta emin-yanlış oluyorsa bu **zarardır**. Yalnız ortalama başarıya bakmak bu zararı gizler.

## Kendini sına

1. Neden ilk uçuşun kendi kareleriyle ölçülmüyor? (Harita aynı görüntüden yapıldığı için kolayca eşleşir; başarı döngüsel olur.)
2. Bütün kareler aynı yönde 10 m kayıksa hangi kapı yakalar? (Hareketle tutarlılık yakalayamaz, çünkü kareler birbiriyle uyumludur;
   yalnız çevreyle uyum yakalar.)
