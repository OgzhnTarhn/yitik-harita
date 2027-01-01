// Sesli uyari: yalniz durum degisince ve yeni durum en az iki kare surunce calar.
import { useCallback, useEffect, useRef, useState } from "react";
import { durumHesapla } from "./hukum";
import type { Adim } from "./turler";

export type SesOlayi = "kotulesti" | "duzeldi";

/** i. kareye kadar oturmus durum: art arda iki karede ayni olan son deger; ilk kare oldugu gibi sayilir. */
export function oturmus<T>(d: T[], i: number): T | undefined {
  for (let j = i; j > 0; j--) if (d[j] === d[j - 1]) return d[j];
  return d[0];
}

const SIRA = { guvenilir: 0, dikkat: 1, yok: 2 } as const;
const seviye = (a: Pick<Adim, "sinir" | "std">) => SIRA[durumHesapla(a).hukum];

/** Bu karede calinacak ses; GPS uyusmazligi da kotulesme sayilir. */
export function sesOlayi(adimlar: Pick<Adim, "sinir" | "std" | "gps">[], i: number): SesOlayi | null {
  if (i < 1 || i >= adimlar.length) return null;
  const fark = <T extends number>(d: T[]) => (oturmus(d, i) as number) - (oturmus(d, i - 1) as number);
  const f = [fark(adimlar.map(seviye)), fark(adimlar.map((a) => (a.gps?.uyari ? 1 : 0)))];
  if (f.some((v) => v > 0)) return "kotulesti";
  return f.some((v) => v < 0) ? "duzeldi" : null;
}

const NOTALAR: Record<SesOlayi, [number, number]> = { kotulesti: [740, 466], duzeldi: [523, 784] }; // Hz

function cal(ses: AudioContext, olay: SesOlayi) {
  NOTALAR[olay].forEach((hz, n) => {
    const t = ses.currentTime + n * 0.2;
    const [kaynak, guc] = [ses.createOscillator(), ses.createGain()];
    kaynak.frequency.value = hz;
    guc.gain.setValueAtTime(0, t);
    guc.gain.linearRampToValueAtTime(0.25, t + 0.02);
    guc.gain.linearRampToValueAtTime(0, t + 0.18);
    kaynak.connect(guc).connect(ses.destination);
    kaynak.start(t);
    kaynak.stop(t + 0.2);
  });
}

/** Basta kapali. Yalniz ucus bir kare ilerleyince calar; kaydirici ile gezerken susar. */
export function useSes(adimlar: Adim[], i: number): { acik: boolean; degistir: () => void } {
  const ses = useRef<AudioContext | null>(null);
  const onceki = useRef(i);
  const [acik, setAcik] = useState(false);
  useEffect(() => {
    const ilerledi = i === onceki.current + 1;
    onceki.current = i;
    const olay = acik && ilerledi ? sesOlayi(adimlar, i) : null;
    if (olay && ses.current) cal(ses.current, olay);
  }, [acik, adimlar, i]);
  useEffect(() => () => void ses.current?.close(), []);
  const degistir = useCallback(() => {
    // Tarayici sesi ancak kullanici dugmeye basinca acar; acilinca duyulsun diye ornek calinir
    ses.current ??= new AudioContext();
    void ses.current.resume();
    if (!acik) cal(ses.current, "duzeldi");
    setAcik(!acik);
  }, [acik]);
  return { acik, degistir };
}
