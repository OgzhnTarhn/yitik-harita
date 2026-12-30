import Link from "next/link";
import { baskinNeden, type NedenHali, nedenHali, NEDENLER, yuzde } from "@/lib/hukum";
import type { Adim, Neden } from "@/lib/turler";

const BASLIK: Record<NedenHali, string> = {
  haritasiz: "Harita kullanılmıyor",
  uyustu: "Kare haritayla uyuşuyor",
  oturmadi: "Konum henüz oturmadı",
  eslesmedi: "Son kare neden eşleşmedi",
  emin_degil: "Neden emin değil",
};

/** Hukmun gerekcesi: tek baskin neden, oneri ve istenirse butun olasiliklar. */
export function Nedenler({ adim, haritasiz }: { adim: Adim; haritasiz?: boolean }) {
  const hal = nedenHali(adim, haritasiz);
  return (
    <section className="blok" aria-labelledby="neden-baslik">
      <h3 id="neden-baslik">{BASLIK[hal]}</h3>
      {hal === "haritasiz" && <p>Konum yalnız hareketten hesaplanıyor, bu yüzden hata uçuş boyunca birikiyor.</p>}
      {hal === "uyustu" && <p>{adim.eslesme} ortak nokta bulundu.</p>}
      {hal === "oturmadi" && <p>Bu kare haritada bir yerle eşleşti ama önceki karelerle tam uyuşmuyor. Birkaç kare daha düz uçun.</p>}
      {(hal === "eslesmedi" || hal === "emin_degil") && <Eslesmeyen adim={adim} />}
    </section>
  );
}

function Eslesmeyen({ adim }: { adim: Adim }) {
  const neden = baskinNeden(adim.nedenler);
  const sirali = (Object.entries(adim.nedenler) as [Neden, number][]).sort((a, b) => b[1] - a[1]);
  return (
    <>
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
    </>
  );
}
