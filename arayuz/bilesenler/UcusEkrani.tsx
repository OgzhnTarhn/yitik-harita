"use client";
// Gorev ve kayit ekranlarinin ortak govdesi: solda hukum, neden ve kamera karesi, sagda harita.
import type { ReactNode } from "react";
import { durumHesapla, metre, sonGuvenilir } from "@/lib/hukum";
import { useSes } from "@/lib/ses";
import type { Adim, HaritaBilgisi, Nokta } from "@/lib/turler";
import { GpsDurumu, GpsUyarisi } from "./GpsDurumu";
import { Harita, type Yol } from "./Harita";
import { Hukum } from "./Hukum";
import { KalanYol } from "./KalanYol";
import { KareCifti } from "./KareCifti";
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
  izAdi?: string;
  digerleri?: Yol[];
  alt?: ReactNode;
  yan?: ReactNode;
}

export function UcusEkrani({ harita, rota, adimlar, secili, baslik, eskiSaniye, gercekGoster, haritasiz, izAdi, digerleri, alt, yan }: Props) {
  const ses = useSes(adimlar, secili);
  const a = adimlar[secili];
  if (!a) return null;
  const d = durumHesapla(a);
  const gecmis = adimlar.slice(0, secili + 1);
  const son = sonGuvenilir(adimlar, secili);
  return (
    <>
      <GpsUyarisi adim={a} />
      <div className="ucus">
        <aside className="ucus-yan" aria-label="Konum durumu" tabIndex={0}>
          <Hukum durum={d} eskiSaniye={eskiSaniye} />
          <button type="button" className="dugme sade ses" aria-pressed={ses.acik} onClick={ses.degistir}>
            {ses.acik ? "Sesli uyarı açık, kapat" : "Sesli uyarıyı aç"}
          </button>
          <Nedenler adim={a} haritasiz={haritasiz} />
          <KalanYol adim={a} son={son} />
          <GpsDurumu adim={a} />
          <KareCifti adim={a} harita={harita} no={secili + 1} haritasiz={haritasiz} />
          <details className="blok">
            <summary>Çember ne demek?</summary>
            <p>
              Gerçek konumun büyük olasılıkla içinde olduğu alan. Aşağıdaki iki sayıdan büyük olanı çizilir. Kareler haritayla
              eşleşmedikçe çember büyür. Garanti değildir: küçük bir çember de bazen yanılır.
            </p>
            <dl className="olasiliklar">
              <div><dt>Son karenin hata sınırı</dt><dd>{a.sinir === null ? "Eşleşmedi" : metre(a.sinir)}</dd></div>
              <div><dt>Bütün uçuşa göre belirsizlik</dt><dd>{metre(2 * a.std)}</dd></div>
              <div><dt>Ortak nokta</dt><dd>{a.eslesme}</dd></div>
            </dl>
          </details>
          {yan}
        </aside>
        <div className="ucus-harita">
          <Harita harita={harita} baslik={baslik} haritasiz={haritasiz} izAdi={izAdi} digerleri={digerleri} rota={rota} iz={gecmis.map((x) => x.tahmin)} konum={a.tahmin} yon={a.yon} durum={d}
            gercekIz={gercekGoster ? gecmis.map((x) => x.gercek) : undefined} eski={Boolean(eskiSaniye)}
            gps={a.gps ?? undefined} sonNokta={son && son.kare > 0 ? adimlar[son.i]?.tahmin : undefined} />
          {alt}
        </div>
      </div>
    </>
  );
}
