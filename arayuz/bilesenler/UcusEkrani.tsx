"use client";
// Gorev ve kayit ekranlarinin ortak govdesi: solda hukum, neden ve kamera karesi, sagda harita.
import type { ReactNode } from "react";
import { durumHesapla, GUVEN_SINIRI_M, metre } from "@/lib/hukum";
import type { Adim, HaritaBilgisi, Nokta } from "@/lib/turler";
import { Harita } from "./Harita";
import { Hukum } from "./Hukum";
import { Nedenler } from "./Nedenler";

interface Props {
  harita: HaritaBilgisi;
  rota: Nokta[];
  adimlar: Adim[];
  secili: number;
  baslik: string;
  eskiSaniye?: number;
  gercekGoster?: boolean;
  /** Konum yalniz hareketten hesaplaniyorsa; harita arka plan olarak durur */
  haritasiz?: boolean;
  alt?: ReactNode;
  yan?: ReactNode;
}

export function UcusEkrani({ harita, rota, adimlar, secili, baslik, eskiSaniye, gercekGoster, haritasiz, alt, yan }: Props) {
  const a = adimlar[secili];
  if (!a) return null;
  const d = durumHesapla(a);
  const gecmis = adimlar.slice(0, secili + 1);
  return (
    <div className="ucus">
      <aside className="ucus-yan" aria-label="Konum durumu" tabIndex={0}>
        <Hukum durum={d} eskiSaniye={eskiSaniye} />
        <Nedenler adim={a} guvenli={a.sinir !== null && a.sinir <= GUVEN_SINIRI_M} haritasiz={haritasiz} />
        {a.kare && (
          <figure className="kamera">
            {/* Kare canli veridir; Next goruntu iyilestirmesi statik ciktida kullanilmaz */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={a.kare} alt={`Aracın altından çekilen kamera karesi, ${secili + 1}. kare`} width={640} height={480} />
            <figcaption>Kamera karesi (benzetim)</figcaption>
          </figure>
        )}
        <details className="blok">
          <summary>Çember ne demek?</summary>
          <p>
            Haritayla eşleşen karelerde sistem 10 karenin 8’inde gerçek konumu çemberin içinde tutmayı hedefler. Yani küçük bir çember
            de bazen yanılır. Eşleşme yoksa çember, önceki konumdan yürütülen hesabın belirsizliğidir ve uçuş sürdükçe büyür.
          </p>
          <dl className="olasiliklar">
            <div><dt>Bu karenin hata sınırı</dt><dd>{a.sinir === null ? "Yok" : metre(a.sinir)}</dd></div>
            <div><dt>Yürütülen hesabın belirsizliği</dt><dd>{metre(2 * a.std)}</dd></div>
            <div><dt>Ortak nokta</dt><dd>{a.eslesme}</dd></div>
          </dl>
        </details>
        {yan}
      </aside>
      <div className="ucus-harita">
        <Harita harita={harita} baslik={baslik} rota={rota} iz={gecmis.map((x) => x.tahmin)} konum={a.tahmin} yon={a.yon} durum={d}
          gercekIz={gercekGoster ? gecmis.map((x) => x.gercek) : undefined} eski={Boolean(eskiSaniye)} />
        {alt}
      </div>
    </div>
  );
}
