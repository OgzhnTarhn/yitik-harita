import type { Durum } from "@/lib/hukum";
import { HUKUM_ADI, hukumCumlesi } from "@/lib/hukum";
import type { Hukum as HukumTuru } from "@/lib/turler";

export function HukumSimge({ hukum, boy = 28 }: { hukum: HukumTuru; boy?: number }) {
  // Cember bicimi haritadakiyle ayni: duz, kesik, noktali
  const cizgi = { guvenilir: undefined, dikkat: "7 4", yok: "2 4" }[hukum];
  return (
    <svg className={`simge simge-${hukum}`} width={boy} height={boy} viewBox="0 0 28 28" aria-hidden="true">
      <circle cx="14" cy="14" r="12" fill="none" stroke="currentColor" strokeWidth="2.5" strokeDasharray={cizgi} />
      {hukum === "guvenilir" && <path d="M8.5 14.5l4 4 7-8" fill="none" stroke="currentColor" strokeWidth="2.5" />}
      {hukum === "dikkat" && <path d="M14 7.5v8M14 18.5v2.5" fill="none" stroke="currentColor" strokeWidth="2.8" />}
      {hukum === "yok" && <path d="M9 9l10 10M19 9L9 19" fill="none" stroke="currentColor" strokeWidth="2.5" />}
    </svg>
  );
}

/** Ekranin en buyuk ogesi: konum ne kadar guvenilir ve simdi ne yapmali. */
export function Hukum({ durum, eskiSaniye }: { durum: Durum; eskiSaniye?: number }) {
  const c = hukumCumlesi(durum);
  return (
    <section className={`hukum hukum-${durum.hukum}`} aria-labelledby="hukum-cumle">
      <p className="hukum-ad">
        <HukumSimge hukum={durum.hukum} />
        <span>{HUKUM_ADI[durum.hukum]}</span>
      </p>
      <h2 id="hukum-cumle">{c.cumle}</h2>
      <p>{eskiSaniye ? `Bu bilgi ${eskiSaniye} saniye önceye ait. Araç o zamandan beri yer değiştirdi.` : c.eylem}</p>
    </section>
  );
}
