import Link from "next/link";
import { baskinNeden, NEDENLER, yuzde } from "@/lib/hukum";
import type { Adim, Neden } from "@/lib/turler";

/** Sistem neden emin degil: tek baskin neden, oneri ve istenirse butun olasiliklar. */
export function Nedenler({ adim, guvenli, haritasiz }: { adim: Adim; guvenli: boolean; haritasiz?: boolean }) {
  if (haritasiz)
    return (
      <section className="blok" aria-labelledby="neden-baslik">
        <h3 id="neden-baslik">Neden emin değil</h3>
        <p>Bu uçuşta harita kullanılmıyor. Konum yalnız hareketten hesaplanıyor, bu yüzden hata uçuş boyunca birikiyor.</p>
      </section>
    );
  if (guvenli)
    return (
      <section className="blok" aria-labelledby="neden-baslik">
        <h3 id="neden-baslik">Kare haritayla uyuşuyor</h3>
        <p>{adim.eslesme} ortak nokta bulundu.</p>
      </section>
    );
  const neden = baskinNeden(adim.nedenler);
  const sirali = (Object.entries(adim.nedenler) as [Neden, number][]).sort((a, b) => b[1] - a[1]);
  return (
    <section className="blok" aria-labelledby="neden-baslik">
      <h3 id="neden-baslik">Neden emin değil</h3>
      {neden ? (
        <>
          <p className="neden-ad">{NEDENLER[neden].ad}</p>
          <p>{NEDENLER[neden].aciklama}</p>
          <p>{NEDENLER[neden].oneri}</p>
          {(neden === "harita_degismis" || neden === "harita_uyusmuyor") && (
            <p>
              <Link href="/degisim/">Değişim ekranını açın</Link>
            </p>
          )}
        </>
      ) : (
        <p>Tek bir neden öne çıkmıyor. Bu karede {adim.eslesme} ortak nokta bulundu, güvenmek için az.</p>
      )}
      {sirali.length > 0 && (
        <details>
          <summary>Bütün olasılıklar</summary>
          <dl className="olasiliklar">
            {sirali.map(([ad, p]) => (
              <div key={ad}>
                <dt>{NEDENLER[ad].ad}</dt>
                <dd>{yuzde(p)}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
    </section>
  );
}
