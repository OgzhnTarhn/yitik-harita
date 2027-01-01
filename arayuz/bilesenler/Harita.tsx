"use client";
// Harita: uydu goruntusu ustunde rota, iz, konum ve gercek olcekli hata cemberi.
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { gorunenAlan, type Gorunum, olcekUzunlugu, rotaGorunumu, sinirla, svgNokta } from "@/lib/harita";
import type { Durum } from "@/lib/hukum";
import { metre, tarih } from "@/lib/hukum";
import type { Gps, HaritaBilgisi, Nokta, Onarim } from "@/lib/turler";
import { alanNo } from "./OnarimDurumu";

export interface Yol {
  ad: string;
  iz: Nokta[];
}
/** Obur ucuslarin cizgi bicimleri: renk gormeden de ayrilir (uzun kesik, kesik nokta) */
const BICIM = ["18 9", "12 7 0.1 7"];

interface Props {
  harita: HaritaBilgisi;
  baslik: string;
  rota?: Nokta[];
  iz?: Nokta[];
  izAdi?: string; // digerleri varken secili ucusun adi
  gercekIz?: Nokta[];
  konum?: Nokta;
  yon?: number;
  durum?: Durum;
  eski?: boolean; // son bilinen konum; veri akmiyor
  gps?: Gps;
  sonNokta?: Nokta; // haritayla dogrulanan son nokta; son kare dogrulandiysa verilmez
  isaret?: { konum: Nokta; yaricap: number; ad: string }; // raporda en buyuk cember
  digerleri?: Yol[]; // ayni anda gosterilen obur ucuslar
  onarimlar?: Onarim[];
  seciliOnarim?: string | null;
  ustGoruntu?: { goruntu: string; kesim: number } | null; // karsilastirma: solun yuzdesi
  baslangicOdak?: { merkez: Nokta; olcek: number } | null;
  haritasiz?: boolean; // goruntu yalniz arka plan
}

const yol = (s: HaritaBilgisi["sinir"], n: Nokta[]) => n.map((p) => svgNokta(s, p).map((v) => v.toFixed(1)).join(",")).join(" ");

export function Harita(p: Props) {
  const kutu = useRef<HTMLDivElement>(null);
  const kimlik = useId();
  const s = p.harita.sinir;
  const [piksel, setPiksel] = useState<Nokta>([800, 600]);
  const oran = piksel[0] / piksel[1];
  const [secilen, setG] = useState<Gorunum | null>(null); // null: rotaya sigdirilir, kutu boyu degisince de
  const g = secilen ?? rotaGorunumu(s, p.rota, oran);
  const [izle, setIzle] = useState(false);
  const surukle = useRef<{ x: number; y: number; g: Gorunum } | null>(null);

  useEffect(() => {
    const el = kutu.current;
    if (!el) return;
    const o = new ResizeObserver(([k]) => {
      if (k && k.contentRect.width > 0) setPiksel([k.contentRect.width, k.contentRect.height]);
    });
    o.observe(el);
    return () => o.disconnect();
  }, []);

  const odakX = p.baslangicOdak?.merkez[0];
  const odakY = p.baslangicOdak?.merkez[1];
  const odakOlcek = p.baslangicOdak?.olcek;
  useEffect(() => {
    if (odakX === undefined || odakY === undefined || odakOlcek === undefined) return;
    const [x, y] = svgNokta(s, [odakX, odakY]);
    setG({ x, y, olcek: odakOlcek });
  }, [odakX, odakY, odakOlcek, s]);

  const merkez = izle && p.konum && g.olcek > 1 ? svgNokta(s, p.konum) : null;
  const a = sinirla(merkez ? { ...g, x: merkez[0], y: merkez[1] } : g, s, oran);
  const [en, boy] = gorunenAlan(s, a.olcek, oran);
  const mpp = en / piksel[0]; // bir ekran pikseli kac metre

  const oynat = useCallback(
    (dx: number, dy: number, k = 1) => {
      if (dx || dy) setIzle(false);
      setG(sinirla({ x: a.x + dx * en, y: a.y + dy * boy, olcek: a.olcek * k }, s, oran));
    },
    [a.x, a.y, a.olcek, en, boy, s, oran],
  );

  const tus = (o: React.KeyboardEvent) => {
    const h: Record<string, [number, number, number?]> = {
      ArrowLeft: [-0.15, 0], ArrowRight: [0.15, 0], ArrowUp: [0, -0.15], ArrowDown: [0, 0.15],
      "+": [0, 0, 1.5], "=": [0, 0, 1.5], "-": [0, 0, 1 / 1.5],
    };
    const k = h[o.key];
    if (!k) return;
    o.preventDefault();
    oynat(...k);
  };

  const cubuk = olcekUzunlugu(mpp * 120);
  const [W, H] = [s[2] - s[0], s[3] - s[1]];
  const k = p.konum && svgNokta(s, p.konum);

  return (
    <div className="harita">
      <div
        ref={kutu}
        className="harita-yuzey"
        tabIndex={0}
        role="group"
        aria-label={`${p.baslik}. Ok tuşlarıyla kaydırın, artı ve eksi ile yakınlaştırın.`}
        onKeyDown={tus}
        onPointerDown={(o) => {
          if (o.button !== 0) return;
          surukle.current = { x: o.clientX, y: o.clientY, g: a };
          o.currentTarget.setPointerCapture(o.pointerId);
        }}
        onPointerMove={(o) => {
          const b = surukle.current;
          if (!b) return;
          const dx = o.clientX - b.x;
          const dy = o.clientY - b.y;
          if (Math.abs(dx) + Math.abs(dy) < 4) return;
          setIzle(false);
          setG(sinirla({ ...b.g, x: b.g.x - dx * mpp, y: b.g.y - dy * mpp }, s, oran));
        }}
        onPointerUp={() => (surukle.current = null)}
        onPointerCancel={() => (surukle.current = null)}
      >
        <svg viewBox={`${a.x - en / 2} ${a.y - boy / 2} ${en} ${boy}`} role="img" aria-label={ozet(p)}>
          <defs>
            <pattern id={`${kimlik}-tara`} width={9 * mpp} height={9 * mpp} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <line x1="0" y1="0" x2="0" y2={9 * mpp} stroke="var(--color-duzeltme)" strokeWidth={2.5 * mpp} />
            </pattern>
            <clipPath id={`${kimlik}-kes`}>
              <rect x={a.x - en / 2} y={0} width={en * ((p.ustGoruntu?.kesim ?? 0) / 100)} height={H} />
            </clipPath>
          </defs>
          <image href={p.harita.goruntu} width={W} height={H} preserveAspectRatio="none" />
          {p.ustGoruntu && (
            <image href={p.ustGoruntu.goruntu} width={W} height={H} preserveAspectRatio="none" clipPath={`url(#${kimlik}-kes)`} />
          )}
          {p.onarimlar?.map((o) => {
            const [x, y] = svgNokta(s, [o.kose[0], o.kose[3]]);
            const secili = o.id === p.seciliOnarim;
            return (
              <g key={o.id}>
                <rect x={x} y={y} width={o.kose[2] - o.kose[0]} height={o.kose[3] - o.kose[1]}
                  fill={o.durum === "onaylandi" && !secili ? `url(#${kimlik}-tara)` : "none"} fillOpacity={0.35}
                  stroke="var(--harita-hale)" strokeWidth={(secili ? 7 : 4.5) * mpp} />
                <rect x={x} y={y} width={o.kose[2] - o.kose[0]} height={o.kose[3] - o.kose[1]} fill="none"
                  stroke="var(--color-duzeltme-harita)" strokeWidth={(secili ? 4 : 2) * mpp}
                  strokeDasharray={o.durum === "onaylandi" ? undefined : `${8 * mpp} ${5 * mpp}`} />
                <text x={x + 8 * mpp} y={y + 22 * mpp} fontSize={18 * mpp} className="harita-yazi">{alanNo(o.id)}</text>
              </g>
            );
          })}
          {p.rota && p.rota.length > 1 && (
            <>
              <polyline points={yol(s, p.rota)} className="hale" strokeWidth={5 * mpp} />
              <polyline points={yol(s, p.rota)} className="rota" strokeWidth={2 * mpp} strokeDasharray={`${2 * mpp} ${6 * mpp}`} />
              {!p.konum && <Uc s={s} n={p.rota[0]} mpp={mpp} ad="Başlangıç" bas />}
              <Uc s={s} n={p.rota[p.rota.length - 1]} mpp={mpp} ad="Hedef" />
            </>
          )}
          {p.gercekIz && p.gercekIz.length > 1 && (
            <polyline points={yol(s, p.gercekIz)} className="gercek" strokeWidth={2 * mpp} strokeDasharray={`${9 * mpp} ${4 * mpp}`} />
          )}
          {p.digerleri?.map((d, i) => d.iz.length > 1 && (
            <g key={d.ad} className={`diger diger-${i % BICIM.length}`}>
              <polyline points={yol(s, d.iz)} className="hale" strokeWidth={6 * mpp} />
              <polyline points={yol(s, d.iz)} strokeWidth={4 * mpp}
                strokeDasharray={BICIM[i % BICIM.length]!.split(" ").map((v) => Number(v) * mpp).join(" ")} />
            </g>
          ))}
          {p.isaret && <Isaret {...p.isaret} s={s} mpp={mpp} />}
          {p.iz && p.iz.length > 1 && (
            <>
              <polyline points={yol(s, p.iz)} className="hale" strokeWidth={6 * mpp} />
              <polyline points={yol(s, p.iz)} className="iz" strokeWidth={3 * mpp} />
            </>
          )}
          {p.sonNokta && <Uc s={s} n={p.sonNokta} mpp={mpp} ad="Son doğrulanan" bas />}
          {p.gps && k && <GpsIsareti k={k} g={svgNokta(s, p.gps.konum)} uyari={p.gps.uyari} mpp={mpp} />}
          {k && p.durum && (
            <g opacity={p.eski ? 0.65 : 1}>
              <circle cx={k[0]} cy={k[1]} r={p.durum.yaricap} className="hale" strokeWidth={6 * mpp} />
              <circle cx={k[0]} cy={k[1]} r={p.durum.yaricap} className={`cember cember-${p.durum.hukum}`} strokeWidth={3 * mpp}
                strokeDasharray={{ guvenilir: undefined, dikkat: `${12 * mpp} ${7 * mpp}`, yok: `${3 * mpp} ${7 * mpp}` }[p.durum.hukum]} />
              {p.durum.hukum === "yok" ? (
                <text x={k[0]} y={k[1] + 10 * mpp} fontSize={30 * mpp} textAnchor="middle" className="harita-yazi">?</text>
              ) : (
                <path d="M0,-13 L9,11 L0,5 L-9,11 Z" className="arac"
                  transform={`translate(${k[0]} ${k[1]}) rotate(${p.yon ?? 0}) scale(${mpp})`} />
              )}
            </g>
          )}
          {p.ustGoruntu && p.ustGoruntu.kesim > 0 && p.ustGoruntu.kesim < 100 && (
            <Ayrac x={a.x - en / 2 + en * (p.ustGoruntu.kesim / 100)} ust={a.y - boy / 2} alt={a.y + boy / 2} mpp={mpp} kesim={p.ustGoruntu.kesim} />
          )}
        </svg>
      </div>
      <div className="harita-dugmeler" role="group" aria-label="Harita görünümü">
        <button type="button" onClick={() => oynat(0, 0, 1.5)} aria-label="Yakınlaştır">+</button>
        <button type="button" onClick={() => oynat(0, 0, 1 / 1.5)} aria-label="Uzaklaştır">−</button>
        {p.konum && (
          <button type="button" className="genis" aria-pressed={izle && a.olcek > 1}
            onClick={() => { setIzle(true); setG({ ...a, olcek: Math.max(a.olcek, 3) }); }}>
            Aracı izle
          </button>
        )}
        <button type="button" className="genis" onClick={() => { setIzle(false); setG(p.rota ? null : { ...a, olcek: 1 }); }}>{p.rota ? "Rotayı göster" : "Tümünü göster"}</button>
      </div>
      <div className="harita-kunye">
        <span className="olcek" style={{ width: cubuk / mpp }} aria-hidden="true" />
        <span>{metre(cubuk)}</span>
        {!p.ustGoruntu && <span>{p.haritasiz ? "Görüntü yalnız arka plan" : `${p.harita.ad}, ${tarih(p.harita.tarih)}`}</span>}
        {p.digerleri && <span className="anahtar anahtar-iz">{p.izAdi}</span>}
        {p.digerleri?.map((d, i) => <span key={d.ad} className={`anahtar anahtar-diger-${i % BICIM.length}`}>{d.ad}</span>)}
        {p.gercekIz && (
          <>
            {!p.digerleri && <span className="anahtar anahtar-iz">Bulunan yol</span>}
            <span className="anahtar anahtar-gercek">Gerçek yol</span>
          </>
        )}
      </div>
    </div>
  );
}

/** Rotanin ucu: baslangic ici bos halka, hedef dolu kare. */
function Uc({ s, n, mpp, ad, bas }: { s: HaritaBilgisi["sinir"]; n?: Nokta; mpp: number; ad: string; bas?: boolean }) {
  if (!n) return null;
  const [x, y] = svgNokta(s, n);
  return (
    <g transform={`translate(${x} ${y}) scale(${mpp})`} className="uc">
      {bas ? <circle r="6" /> : <rect x="-6" y="-6" width="12" height="12" />}
      <text y="-14" fontSize="16" textAnchor="middle" className="harita-yazi">{ad}</text>
    </g>
  );
}

function Isaret({ s, konum, yaricap, ad, mpp }: { s: HaritaBilgisi["sinir"]; konum: Nokta; yaricap: number; ad: string; mpp: number }) {
  const [x, y] = svgNokta(s, konum);
  return (
    <g>
      <circle cx={x} cy={y} r={yaricap} className="hale" strokeWidth={6 * mpp} />
      <circle cx={x} cy={y} r={yaricap} className="cember cember-dikkat" strokeWidth={3 * mpp} />
      <text x={x} y={y - yaricap - 8 * mpp} fontSize={16 * mpp} textAnchor="middle" className="harita-yazi">{ad}</text>
    </g>
  );
}

/** GPS konumu: arti isareti. Haritayla uyusmuyorsa araca giden cizgi de cizilir. */
function GpsIsareti({ k, g, uyari, mpp }: { k: Nokta; g: Nokta; uyari: boolean; mpp: number }) {
  return (
    <g className="gps">
      {uyari && (
        <>
          <line x1={k[0]} y1={k[1]} x2={g[0]} y2={g[1]} className="hale" strokeWidth={6 * mpp} />
          <line x1={k[0]} y1={k[1]} x2={g[0]} y2={g[1]} strokeWidth={2.5 * mpp} strokeDasharray={`${6 * mpp} ${4 * mpp}`} />
        </>
      )}
      <g transform={`translate(${g[0]} ${g[1]}) scale(${mpp})`}>
        <path d="M-10,0H10M0,-10V10" className="hale" strokeWidth="8" />
        <path d="M-10,0H10M0,-10V10" strokeWidth="4" />
        <text x="16" y="6" fontSize="16" className="harita-yazi">GPS</text>
      </g>
    </g>
  );
}

/** Eski ve yeni goruntunun sinir cizgisi; hangi tarafin ne oldugu cizginin yaninda yazar. */
function Ayrac({ x, ust, alt, mpp, kesim }: { x: number; ust: number; alt: number; mpp: number; kesim: number }) {
  const y = alt - 52 * mpp;
  return (
    <g className="ayrac">
      <line x1={x} x2={x} y1={ust} y2={alt} className="hale" strokeWidth={6 * mpp} />
      <line x1={x} x2={x} y1={ust} y2={alt} strokeWidth={2.5 * mpp} />
      {kesim >= 10 && <text x={x - 12 * mpp} y={y} fontSize={18 * mpp} textAnchor="end" className="harita-yazi">Yeni</text>}
      {kesim <= 90 && <text x={x + 12 * mpp} y={y} fontSize={18 * mpp} className="harita-yazi">Eski</text>}
    </g>
  );
}

function ozet(p: Props): string {
  if (p.durum && p.konum) {
    const d = { guvenilir: "güvenilir", dikkat: "dikkat", yok: "konum yok" }[p.durum.hukum];
    const gps = p.gps?.uyari ? ` GPS konumu ${metre(p.gps.fark)} uzakta görünüyor.` : "";
    return `Harita. Araç konumu: ${d}, hata çemberi ${metre(p.durum.yaricap)}.${gps}`;
  }
  return p.onarimlar?.length ? `Harita. ${p.onarimlar.length} değişim alanı işaretli.` : "Harita.";
}
