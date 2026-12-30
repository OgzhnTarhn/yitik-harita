import type { OnarimDurumu } from "@/lib/turler";

export const DURUM_ADI: Record<OnarimDurumu, string> = {
  bekliyor: "Karar bekliyor", onaylandi: "Onaylandı", reddedildi: "Reddedildi", geri_alindi: "Geri alındı",
};
/** "o7" -> "7": ekranda alan numarasi, veride kimlik */
export const alanNo = (id: string) => id.replace(/^\D+/, "") || id;
export const alanAdi = (id: string) => `Alan ${alanNo(id)}`;

const CIZIM: Record<OnarimDurumu, string> = {
  bekliyor: "M10 5v5l3 2", onaylandi: "M5.5 10.5l3 3 6-7", reddedildi: "M6.5 6.5l7 7M13.5 6.5l-7 7", geri_alindi: "M13.5 13c1-4-2-6-7-5.500M9 5L6 7.700l3 2.800",
};
export function OnarimSimge({ durum }: { durum: OnarimDurumu }) {
  return (
    <svg className={`simge onarim-${durum}`} width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="8.500" fill="none" stroke="currentColor" strokeWidth="1.500" strokeDasharray={durum === "bekliyor" ? "3 2.500" : undefined} />
      <path d={CIZIM[durum]} fill="none" stroke="currentColor" strokeWidth="2" />
    </svg>
  );
}
