"use client";
// Veri erisimi: durgun paket (/veri) ve canli motor (/api). Motor yoksa arayuz kayitlarla calismaya devam eder.
import { useCallback, useEffect, useRef, useState } from "react";
import type { Adim, Kayit, Onarim, OnarimDurumu, Paket } from "./turler";

export type Yuk<T> = { hal: "yukleniyor" } | { hal: "hata"; yenile: () => void } | { hal: "hazir"; veri: T; yenile: () => void };

async function al<T>(adres: string, sinyal?: AbortSignal): Promise<T> {
  const c = await fetch(adres, { signal: sinyal, cache: "no-store" });
  if (!c.ok) throw new Error(`${adres}: ${c.status}`);
  return (await c.json()) as T;
}

export function useJson<T>(adres: string | null): Yuk<T> {
  const [no, setNo] = useState(0);
  const [d, setD] = useState<{ adres: string; no: number; veri?: T } | null>(null);
  const yenile = useCallback(() => setNo((n) => n + 1), []);
  useEffect(() => {
    if (!adres) return;
    const k = new AbortController();
    al<T>(adres, k.signal).then(
      (veri) => setD({ adres, no, veri }),
      () => !k.signal.aborted && setD({ adres, no }),
    );
    return () => k.abort();
  }, [adres, no]);
  if (!adres || !d || d.adres !== adres || (d.no !== no && !d.veri)) return { hal: "yukleniyor" };
  return d.veri === undefined ? { hal: "hata", yenile } : { hal: "hazir", veri: d.veri, yenile };
}

export const usePaket = () => useJson<Paket>("/veri/paket.json");
export const useKayit = (id: string | null) => useJson<Kayit>(id ? `/veri/kayit/${id}.json` : null);

/** Karsilastirilan kayitlarin hepsi birden okunur; ucus degisince ekran bosalmaz. */
export function useKayitlar(liste: Paket["kayitlar"]): { kayitlar: Record<string, Kayit | "hata">; yenile: (id: string) => void } {
  const [kayitlar, setK] = useState<Record<string, Kayit | "hata">>({});
  const yukle = useCallback(async (id: string, sinyal?: AbortSignal) => {
    const sonuc = await al<Kayit>(`/veri/kayit/${id}.json`, sinyal).catch(() => "hata" as const);
    if (!sinyal?.aborted) setK((e) => ({ ...e, [id]: sonuc }));
  }, []);
  useEffect(() => {
    const k = new AbortController();
    for (const q of liste) void yukle(q.id, k.signal);
    return () => k.abort();
  }, [liste, yukle]);
  const yenile = useCallback((id: string) => {
    setK((e) => Object.fromEntries(Object.entries(e).filter(([a]) => a !== id)));
    void yukle(id);
  }, [yukle]);
  return { kayitlar, yenile };
}

/** Konum motoru ayakta mi? Ucus baslatilmadan once sorulur ki calismayacak dugme gosterilmesin. */
export type MotorHali = "soruluyor" | "hazir" | "kapali";
export function useMotor(sor: boolean): { motor: MotorHali; yenile: () => void } {
  const [no, setNo] = useState(0);
  const [motor, setMotor] = useState<MotorHali>("soruluyor");
  useEffect(() => {
    if (!sor) return;
    const k = new AbortController();
    setMotor("soruluyor");
    al<{ motor: boolean }>("/api/saglik", k.signal).then(
      (v) => setMotor(v.motor ? "hazir" : "kapali"),
      () => !k.signal.aborted && setMotor("kapali"),
    );
    return () => k.abort();
  }, [sor, no]);
  return { motor, yenile: useCallback(() => setNo((n) => n + 1), []) };
}

/* ---- Onarim kararlari ---- */

export interface Kararlar {
  onarimlar: Onarim[];
  bagli: boolean; // false: karar motora ulasmadi, yalniz bu tarayicida
  kararVer: (id: string, durum: OnarimDurumu) => Promise<boolean>;
}
const ANAHTAR = "yitik-harita-kararlar";
type Yerel = Record<string, { durum: OnarimDurumu; zaman: string }>;

function yerelOku(): Yerel {
  try {
    return JSON.parse(localStorage.getItem(ANAHTAR) ?? "{}") as Yerel;
  } catch {
    return {};
  }
}

export function useKararlar(ilk: Onarim[]): Kararlar {
  const [onarimlar, setO] = useState(ilk);
  const [bagli, setBagli] = useState(false);
  useEffect(() => {
    const k = new AbortController();
    al<Onarim[]>("/api/onarimlar", k.signal).then(
      (v) => { setO(v); setBagli(true); },
      () => {
        if (k.signal.aborted) return;
        const y = yerelOku();
        setO(ilk.map((o) => ({ ...o, ...y[o.id] })));
      },
    );
    return () => k.abort();
  }, [ilk]);
  const kararVer = useCallback(
    async (id: string, durum: OnarimDurumu) => {
      const zaman = new Date().toISOString();
      if (bagli) {
        try {
          const c = await fetch(`/api/onarimlar/${id}`, {
            method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ durum }),
          });
          if (!c.ok) return false;
          setO((await c.json()) as Onarim[]);
          return true;
        } catch {
          return false;
        }
      }
      setO((l) => l.map((o) => (o.id === id ? { ...o, durum, zaman } : o)));
      try {
        localStorage.setItem(ANAHTAR, JSON.stringify({ ...yerelOku(), [id]: { durum, zaman } }));
      } catch {
        /* gizli pencerede saklanamaz; karar bu oturumda gecerli kalir */
      }
      return true;
    },
    [bagli],
  );
  return { onarimlar, bagli, kararVer };
}

/* ---- Canli ucus ---- */

/** Raporda son canli ucusu secen ad */
export const CANLI_KAYIT = "canli";
export type GpsSecimi = "yok" | "dogru" | "kayan";
export type CanliHal = "baglaniyor" | "kopuk" | "bos" | "ucuyor" | "bitti";
export interface Canli {
  hal: CanliHal;
  kayit: Kayit | null;
  sonVeriSaniye: number; // son adimdan beri gecen sure
  baslat: (haritaId: string, gps: GpsSecimi) => Promise<string | null>; // hata metni ya da null
  durdur: () => Promise<void>;
  yenidenBaglan: () => void;
}
type Mesaj =
  | { tur: "durum"; hal: "bos" | "ucuyor" | "bitti"; kayit: Kayit | null }
  | { tur: "adim"; adim: Adim }
  | { tur: "bitti"; durum: Kayit["durum"] };

export function useCanli(): Canli {
  const [hal, setHal] = useState<CanliHal>("baglaniyor");
  const [kayit, setKayit] = useState<Kayit | null>(null);
  const [saniye, setSaniye] = useState(0);
  const [no, setNo] = useState(0);
  const son = useRef(0);

  useEffect(() => {
    const k = new EventSource("/api/akis");
    k.onmessage = (o) => {
      const m = JSON.parse(o.data as string) as Mesaj;
      son.current = Date.now();
      setSaniye(0);
      if (m.tur === "durum") {
        setHal(m.hal);
        setKayit(m.kayit);
      } else if (m.tur === "adim") {
        setHal("ucuyor");
        setKayit((e) => (e && !e.adimlar.some((a) => a.no === m.adim.no) ? { ...e, adimlar: [...e.adimlar, m.adim] } : e));
      } else {
        setHal("bitti");
        setKayit((e) => e && { ...e, durum: m.durum });
      }
    };
    k.onerror = () => {
      k.close();
      setHal("kopuk");
    };
    return () => k.close();
  }, [no]);

  useEffect(() => {
    if (hal !== "ucuyor" && hal !== "kopuk") return;
    const z = setInterval(() => setSaniye(son.current ? Math.round((Date.now() - son.current) / 1000) : 0), 1000);
    return () => clearInterval(z);
  }, [hal]);

  const baslat = useCallback(async (haritaId: string, gps: GpsSecimi) => {
    try {
      const c = await fetch("/api/ucus", {
        method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ haritaId, gps }),
      });
      if (c.ok) return null;
      return ((await c.json()) as { hata?: string }).hata ?? "Uçuş başlatılamadı. Motorun günlüğüne bakın.";
    } catch {
      return "Motora ulaşılamadı. Bağlantıyı yenileyip yeniden deneyin.";
    }
  }, []);
  const durdur = useCallback(async () => {
    await fetch("/api/ucus", { method: "DELETE" }).catch(() => undefined);
  }, []);
  const yenidenBaglan = useCallback(() => {
    setHal("baglaniyor");
    setNo((n) => n + 1);
  }, []);
  return { hal, kayit, sonVeriSaniye: saniye, baslat, durdur, yenidenBaglan };
}
