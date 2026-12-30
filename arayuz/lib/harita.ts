// Harita metresi ile ekran (SVG) arasinda donusum: SVG'de y asagi oldugu icin kuzey ters cevrilir.
import type { HaritaBilgisi, Nokta } from "./turler";

export type Sinir = HaritaBilgisi["sinir"];
export interface Gorunum {
  x: number;
  y: number;
  olcek: number; // 1 = butun harita sigar
}
export const EN_AZ_OLCEK = 1;
export const EN_COK_OLCEK = 12;

export const svgNokta = (s: Sinir, [e, n]: Nokta): Nokta => [e - s[0], s[3] - n];
export const boyut = (s: Sinir): Nokta => [s[2] - s[0], s[3] - s[1]];

/** Gorunumu haritanin icinde tutar; merkez x,y SVG metresidir. */
export function sinirla(g: Gorunum, s: Sinir, oran: number): Gorunum {
  const olcek = Math.min(EN_COK_OLCEK, Math.max(EN_AZ_OLCEK, g.olcek));
  const [w, h] = gorunenAlan(s, olcek, oran);
  const [W, H] = boyut(s);
  const kis = (v: number, yari: number, tum: number) => (yari * 2 >= tum ? tum / 2 : Math.min(tum - yari, Math.max(yari, v)));
  return { olcek, x: kis(g.x, w / 2, W), y: kis(g.y, h / 2, H) };
}

/** Verilen olcekte gorunen alanin metre cinsinden eni ve boyu; oran = kutu eni / boyu. */
export function gorunenAlan(s: Sinir, olcek: number, oran: number): Nokta {
  const [W, H] = boyut(s);
  const en = Math.max(W, H * oran) / olcek;
  return [en, en / oran];
}

/** Rotayi kenar payiyla kutuya sigdiran gorunum; rota yoksa butun harita. */
export function rotaGorunumu(s: Sinir, rota: Nokta[] | undefined, oran: number): Gorunum {
  const [W, H] = boyut(s);
  if (!rota || rota.length < 2) return { x: W / 2, y: H / 2, olcek: EN_AZ_OLCEK };
  const n = rota.map((p) => svgNokta(s, p));
  const [x0, x1] = [Math.min(...n.map((p) => p[0])), Math.max(...n.map((p) => p[0]))];
  const [y0, y1] = [Math.min(...n.map((p) => p[1])), Math.max(...n.map((p) => p[1]))];
  const en = Math.max(x1 - x0, (y1 - y0) * oran) * 1.4;
  return sinirla({ x: (x0 + x1) / 2, y: (y0 + y1) / 2, olcek: gorunenAlan(s, 1, oran)[0] / en }, s, oran);
}

/** Olcek cubugu icin okunakli uzunluk: 1, 2 ya da 5'in 10'lu kati. */
export function olcekUzunlugu(metre: number): number {
  const taban = 10 ** Math.floor(Math.log10(metre));
  return [5, 2, 1].map((k) => k * taban).find((u) => u <= metre) ?? taban;
}
