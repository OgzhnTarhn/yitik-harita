"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { HukumSimge } from "@/bilesenler/Hukum";
import { Serit } from "@/bilesenler/Serit";
import { UcusEkrani } from "@/bilesenler/UcusEkrani";
import { durumHesapla, metre } from "@/lib/hukum";
import type { Kayit, Paket } from "@/lib/turler";
import { useKayitlar, usePaket } from "@/lib/veri";

const HIZLAR = [1, 2, 4];
const BOS: Paket["kayitlar"] = [];

export default function Kayitlar() {
  const p = usePaket();
  const [id, setId] = useState<string | null>(null);
  const [i, setI] = useState(0); // kare no ortaktir: ucus degisince ayni anda kalinir
  const liste = p.hal === "hazir" ? p.veri.kayitlar : BOS;
  const secili = id ?? liste[0]?.id ?? null;
  const { kayitlar, yenile } = useKayitlar(liste);
  const k = secili ? kayitlar[secili] : undefined;
  return (
    <>
      <div className="sayfa-basi">
        <h1>Kayıtlar</h1>
        {liste.length > 0 && (
          <fieldset className="secim">
            <legend className="gizli">Aynı rota, farklı harita. Yanında o andaki hata çemberi yazar.</legend>
            {liste.map((q) => (
              <label key={q.id}>
                <input type="radio" name="ucus" value={q.id} checked={q.id === secili} onChange={() => setId(q.id)} />
                <span>{q.ad}</span>
                <OAnki kayit={kayitlar[q.id]} i={i} />
              </label>
            ))}
          </fieldset>
        )}
        {liste.length > 0 && <p>{liste.find((q) => q.id === secili)?.aciklama}</p>}
      </div>
      {p.hal === "yukleniyor" && <Yukleniyor ne="Kayıt listesi" />}
      {p.hal === "hata" && <Hata baslik="Kayıt listesi yüklenemedi" yenile={p.yenile}>Liste dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>}
      {p.hal === "hazir" && liste.length === 0 && (
        <div className="hal"><h2>Kayıtlı uçuş yok</h2><p>Bu bölge için kaydedilmiş uçuş bulunmuyor. Görev ekranından canlı uçuş başlatabilirsiniz.</p></div>
      )}
      {secili && !k && <Yukleniyor ne="Uçuş" />}
      {secili && k === "hata" && <Hata baslik="Bu uçuş açılamadı" yenile={() => yenile(secili)}>Kayıt dosyası okunamadı. Yeniden yükleyin ya da başka bir uçuş seçin.</Hata>}
      {p.hal === "hazir" && k && k !== "hata" && <Oynatici kayit={k} paket={p.veri} i={i} setI={setI} digerleri={liste.flatMap((q) => { const d = kayitlar[q.id]; return q.id !== secili && d && d !== "hata" && d.haritaId !== k.haritaId ? [d] : []; })} />}
    </>
  );
}

/** Secenegin yaninda ayni andaki cember: haritalar arasindaki fark tiklamadan gorunur. */
function OAnki({ kayit, i }: { kayit?: Kayit | "hata"; i: number }) {
  const a = kayit && kayit !== "hata" ? kayit.adimlar[Math.min(i, kayit.adimlar.length - 1)] : undefined;
  if (!a) return null;
  const d = durumHesapla(a);
  return <span className="o-anki"><HukumSimge hukum={d.hukum} boy={18} />{metre(Math.ceil(d.yaricap))}</span>;
}

interface OynaticiProps {
  kayit: Kayit;
  paket: Paket;
  i: number;
  setI: (f: (x: number) => number) => void;
  digerleri: Kayit[]; // ayni rotada, baska haritayla
}

function Oynatici({ kayit, paket, i: istenen, setI, digerleri }: OynaticiProps) {
  const [oynuyor, setOynuyor] = useState(false);
  const [hiz, setHiz] = useState(2);
  const [gercek, setGercek] = useState(false);
  const [birlikte, setBirlikte] = useState(false);
  const son = kayit.adimlar.length - 1;
  const i = Math.max(0, Math.min(son, istenen));
  useEffect(() => {
    if (!oynuyor) return;
    const z = setInterval(() => setI((x) => Math.min(son, x + 1)), 1000 / hiz);
    return () => clearInterval(z);
  }, [oynuyor, hiz, son, setI]);
  useEffect(() => { if (i >= son) setOynuyor(false); }, [i, son]);
  const git = useCallback((x: number) => { setOynuyor(false); setI(() => Math.max(0, Math.min(son, x))); }, [son, setI]);
  const haritasiz = kayit.haritaId === "odometri";
  const harita = paket.haritalar[haritasiz ? "eski" : kayit.haritaId];
  if (!harita || son < 0) return <Hata baslik="Bu uçuş boş">Kayıtta hiç kare yok. Listeden başka bir uçuş seçin.</Hata>;
  return (
    <UcusEkrani harita={harita} rota={kayit.rota} adimlar={kayit.adimlar} secili={i} baslik="Kayıt haritası" gercekGoster={gercek} haritasiz={haritasiz}
      izAdi={kayit.ad} digerleri={birlikte ? digerleri.map((d) => ({ ad: d.ad, iz: d.adimlar.slice(0, i + 1).map((a) => a.tahmin) })) : undefined}
      alt={
        <>
          <Serit adimlar={kayit.adimlar} secili={i} sec={git} digerleri={birlikte ? digerleri : undefined} />
          <div className="oynatma" role="group" aria-label="Oynatma">
            <button type="button" className="dugme ana" onClick={() => { if (i >= son) setI(() => 0); setOynuyor(!oynuyor); }}>
              {oynuyor ? "Duraklat" : i >= son ? "Baştan oynat" : "Oynat"}
            </button>
            <button type="button" className="dugme" onClick={() => git(i - 1)} disabled={i === 0}>Önceki kare</button>
            <button type="button" className="dugme" onClick={() => git(i + 1)} disabled={i === son}>Sonraki kare</button>
            <label className="secici"><span>Hız</span>
              <select value={hiz} onChange={(o) => setHiz(Number(o.target.value))}>{HIZLAR.map((h) => <option key={h} value={h}>{h} kat</option>)}</select>
            </label>
            <label className="kutucuk"><input type="checkbox" checked={gercek} onChange={(o) => setGercek(o.target.checked)} />Gerçek yolu göster</label>
            {digerleri.length > 0 && <label className="kutucuk"><input type="checkbox" checked={birlikte} onChange={(o) => setBirlikte(o.target.checked)} />Öbür uçuşları da göster</label>}
            <Link href={`/rapor/?kayit=${kayit.id}`}>Uçuş raporu</Link>
          </div>
        </>
      } />
  );
}
