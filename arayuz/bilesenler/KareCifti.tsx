// Kanit: aracin gordugu kare ile haritada bulundugu dusunulen yer, ayni yonde ve ayni olcekte yan yana.
import { svgNokta } from "@/lib/harita";
import { durumHesapla } from "@/lib/hukum";
import type { Adim, HaritaBilgisi } from "@/lib/turler";

// Kameranin 100 m yukseklikten gordugu yer (m): scripts/tek_kare.py KAMERA, scripts/kapali_dongu.py ucus yuksekligi
const YER_EN = 130;
const YER_BOY = 97.5;

export function KareCifti({ adim, harita, no, haritasiz }: { adim: Adim; harita: HaritaBilgisi; no: number; haritasiz?: boolean }) {
  if (!adim.kare) return null;
  const s = harita.sinir;
  const [x, y] = svgNokta(s, adim.tahmin);
  const biliniyor = durumHesapla(adim).hukum !== "yok";
  return (
    <section className="cift" aria-label="Kamera ve harita karşılaştırması">
      <figure>
        {/* Kare canli veridir; Next goruntu iyilestirmesi statik ciktida kullanilmaz */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={adim.kare} alt={`Aracın altından çekilen kamera karesi, ${no}. kare`} width={640} height={480} />
        <figcaption>Kamera (benzetim)</figcaption>
      </figure>
      {!haritasiz && biliniyor && (
        <figure>
          <svg viewBox={`${-YER_EN / 2} ${-YER_BOY / 2} ${YER_EN} ${YER_BOY}`} role="img" aria-label="Haritada aracın bulunduğu hesaplanan yer, kamerayla aynı yönde">
            <g transform={`rotate(${-adim.yon}) translate(${-x} ${-y})`}>
              <image href={harita.goruntu} width={s[2] - s[0]} height={s[3] - s[1]} preserveAspectRatio="none" />
            </g>
          </svg>
          <figcaption>Haritada aynı yer</figcaption>
        </figure>
      )}
      {!haritasiz && (
        <p className="kucuk">
          {biliniyor
            ? "Yollar iki görüntüde aynı yerdeyse konum doğrudur."
            : "Konum bilinmediği için haritadaki yeri gösterilmiyor."}
        </p>
      )}
    </section>
  );
}
