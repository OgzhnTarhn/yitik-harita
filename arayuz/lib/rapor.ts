// Ucus raporu: butun sayilar kayittan hesaplanir, elle yazilan sayi yoktur.
import { baskinNeden, durumHesapla, kareEslesti, NEDENLER } from "./hukum";
import type { Adim, Hukum, Kayit, Neden, Nokta } from "./turler";

const uzaklik = (a: Nokta, b: Nokta) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const yolBoyu = (n: Nokta[]) => n.slice(1).reduce((t, p, i) => t + uzaklik(p, n[i] as Nokta), 0);
export const gercekFark = (a: Pick<Adim, "gercek" | "tahmin">) => uzaklik(a.gercek, a.tahmin);

export interface RaporOzeti {
  kare: number;
  eslesen: number;
  hukumler: Record<Hukum, number>;
  rotaM: number;
  ucusM: number; // bulunan iz boyunca
  enBuyuk: { kare: number; yaricap: number }; // kare 1'den baslar
  /** Haritayla eslesmeyen kareler ve baskin nedenleri; belirgin neden yoksa "belirsiz" */
  nedenler: { neden: Neden | "belirsiz"; kare: number }[];
  /** Yalniz benzetimde bilinir */
  fark: { ortanca: number; enBuyuk: number; son: number; cemberde: number };
  gps: { kare: number; uyari: number; ilkUyari: number | null } | null;
}

export function raporOzeti(k: Pick<Kayit, "rota" | "adimlar">): RaporOzeti | null {
  const a = k.adimlar;
  if (a.length === 0) return null;
  const d = a.map(durumHesapla);
  const hukumler: Record<Hukum, number> = { guvenilir: 0, dikkat: 0, yok: 0 };
  for (const q of d) hukumler[q.hukum] += 1;
  const yaricap = d.map((q) => q.yaricap);
  const buyuk = yaricap.indexOf(Math.max(...yaricap));
  const sayac = new Map<Neden | "belirsiz", number>();
  for (const q of a) {
    if (kareEslesti(q)) continue;
    const n = baskinNeden(q.nedenler) ?? "belirsiz";
    sayac.set(n, (sayac.get(n) ?? 0) + 1);
  }
  const fark = a.map(gercekFark);
  const sirali = [...fark].sort((x, y) => x - y);
  const orta = Math.floor(sirali.length / 2);
  const ortanca = sirali.length % 2 ? (sirali[orta] as number) : ((sirali[orta - 1] as number) + (sirali[orta] as number)) / 2;
  const gps = a.filter((q) => q.gps);
  const ilk = a.findIndex((q) => q.gps?.uyari);
  return {
    kare: a.length,
    eslesen: a.filter(kareEslesti).length,
    hukumler,
    rotaM: yolBoyu(k.rota),
    ucusM: yolBoyu(a.map((q) => q.tahmin)),
    enBuyuk: { kare: buyuk + 1, yaricap: yaricap[buyuk] as number },
    nedenler: [...sayac].map(([neden, kare]) => ({ neden, kare })).sort((x, y) => y.kare - x.kare),
    fark: {
      ortanca,
      enBuyuk: Math.max(...fark),
      son: fark[fark.length - 1] as number,
      cemberde: fark.filter((f, i) => f <= (yaricap[i] as number)).length,
    },
    gps: gps.length ? { kare: gps.length, uyari: gps.filter((q) => q.gps?.uyari).length, ilkUyari: ilk < 0 ? null : ilk + 1 } : null,
  };
}

const CSV_BASLIK = [
  "kare", "hukum", "hata_cemberi_m", "haritayla_eslesti", "kare_siniri_m", "ortak_nokta", "neden", "tahmin_dogu_m", "tahmin_kuzey_m",
  "gercek_dogu_m", "gercek_kuzey_m", "gercek_fark_m", "haritasiz_kalan_yol_m", "gps_dogu_m", "gps_kuzey_m", "gps_fark_m", "gps_uyari",
];

/** Kare basina bir satir; ondalik ayraci nokta, alan ayraci virgul. */
export function raporCsv(k: Pick<Kayit, "adimlar">): string {
  const s = (v: number | null | undefined, b = 2) => (v === null || v === undefined ? "" : String(Number(v.toFixed(b))));
  const satirlar = k.adimlar.map((a, i) => {
    const d = durumHesapla(a);
    const n = kareEslesti(a) ? "" : (baskinNeden(a.nedenler) ?? "belirsiz");
    return [
      i + 1, d.hukum, s(d.yaricap), kareEslesti(a) ? 1 : 0, s(a.sinir), a.eslesme, n, s(a.tahmin[0]), s(a.tahmin[1]), s(a.gercek[0]),
      s(a.gercek[1]), s(gercekFark(a)), s(a.kalanYol), s(a.gps?.konum[0]), s(a.gps?.konum[1]), s(a.gps?.fark),
      a.gps ? Number(a.gps.uyari) : "",
    ].join(",");
  });
  return [CSV_BASLIK.join(","), ...satirlar].join("\r\n") + "\r\n";
}

export const nedenAdi = (n: Neden | "belirsiz") => (n === "belirsiz" ? "Belirgin bir neden yok" : NEDENLER[n].ad);
