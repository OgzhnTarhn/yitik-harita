"use client";
// Ucus boyunca hata cemberinin buyuklugu; kaydirici ayni eksene oturur.
import { DUR_SINIRI_M, durumHesapla, GUVEN_SINIRI_M, HUKUM_ADI, metre } from "@/lib/hukum";
import type { Adim } from "@/lib/turler";

const EN = 1000;
const BOY = 96;
const TAVAN = 70;

interface Props {
  adimlar: Adim[];
  secili: number;
  sec?: (i: number) => void;
  /** Ayni rotadaki obur ucuslar; haritadaki cizgi bicimleriyle ayni sirada */
  digerleri?: { ad: string; adimlar: Adim[] }[];
}

export function Serit({ adimlar, secili, sec, digerleri }: Props) {
  const n = Math.max(1, adimlar.length - 1, ...(digerleri ?? []).map((q) => q.adimlar.length - 1));
  const y = (m: number) => BOY - (Math.min(m, TAVAN) / TAVAN) * (BOY - 6);
  const d = adimlar.map(durumHesapla);
  const s = d[secili];
  return (
    <div className="serit">
      <div className="serit-baslik">
        <p id="serit-ad">Uçuş boyunca hata çemberi</p>
        <p className="sayac">Kare {secili + 1} / {adimlar.length}</p>
      </div>
      <div className="serit-govde">
        <svg viewBox={`0 0 ${EN} ${BOY}`} preserveAspectRatio="none" aria-hidden="true">
          <line x1="0" x2={EN} y1={y(GUVEN_SINIRI_M)} y2={y(GUVEN_SINIRI_M)} className="serit-sinir" />
          <line x1="0" x2={EN} y1={y(DUR_SINIRI_M)} y2={y(DUR_SINIRI_M)} className="serit-sinir" />
          {d.map((q, i) => (
            <rect key={i} x={(i / n) * (EN - 8)} width={Math.max(2, (EN / n) * 0.62)} y={y(q.yaricap)} height={BOY - y(q.yaricap)}
              className={`cubuk cubuk-${q.hukum}`} />
          ))}
          {digerleri?.map((q, i) => (
            <polyline key={q.ad} className={`diger diger-${i % 2}`} vectorEffect="non-scaling-stroke"
              points={q.adimlar.map((a, j) => `${(j / n) * (EN - 8) + 2},${y(durumHesapla(a).yaricap)}`).join(" ")} />
          ))}
          <line x1={(secili / n) * (EN - 8) + 2} x2={(secili / n) * (EN - 8) + 2} y1="0" y2={BOY} className="serit-imlec" />
        </svg>
        <span className="serit-etiket" style={{ insetBlockStart: `${(y(GUVEN_SINIRI_M) / BOY) * 100}%` }}>25 m<span className="serit-soz"> dikkat</span></span>
        <span className="serit-etiket" style={{ insetBlockStart: `${(y(DUR_SINIRI_M) / BOY) * 100}%` }}>50 m<span className="serit-soz"> dur</span></span>
      </div>
      {sec && (
        <input type="range" min={0} max={adimlar.length - 1} value={secili} onChange={(o) => sec(Number(o.target.value))}
          aria-labelledby="serit-ad"
          aria-valuetext={s ? `Kare ${secili + 1} / ${adimlar.length}. ${HUKUM_ADI[s.hukum]}, ${metre(s.yaricap)}` : undefined} />
      )}
    </div>
  );
}
