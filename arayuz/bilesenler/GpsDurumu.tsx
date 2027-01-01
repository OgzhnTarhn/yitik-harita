import { metre } from "@/lib/hukum";
import type { Adim } from "@/lib/turler";

/** Hangisinin yanlis oldugu bilinemez; bu yuzden "GPS yanlis" denmez. */
export function GpsUyarisi({ adim }: { adim: Adim }) {
  return (
    <div role="alert">
      {adim.gps?.uyari && (
        <div className="serit-uyari">
          <p>
            <strong>GPS ile harita uyuşmuyor, aralarında {metre(adim.gps.fark)} var.</strong> Hangisinin yanlış olduğu buradan
            bilinemez. Konumu gözle doğrulamadan GPS&apos;e göre yön vermeyin.
          </p>
        </div>
      )}
    </div>
  );
}

export function GpsDurumu({ adim }: { adim: Adim }) {
  const g = adim.gps;
  if (!g || g.uyari) return null;
  return (
    <section className="blok" aria-labelledby="gps-baslik">
      <h3 id="gps-baslik">{g.etkin ? "GPS haritayla uyuşuyor" : "GPS şu an denetlenemiyor"}</h3>
      <p>
        {g.etkin
          ? `Aralarındaki fark ${metre(g.fark)}, beklenen kadar.`
          : "Haritadan bulunan konum fazla belirsiz; küçük bir GPS kayması görülemez."}
      </p>
    </section>
  );
}
