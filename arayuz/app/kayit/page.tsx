"use client";
import { useCallback, useEffect, useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { Serit } from "@/bilesenler/Serit";
import { UcusEkrani } from "@/bilesenler/UcusEkrani";
import type { Kayit, Paket } from "@/lib/turler";
import { useKayit, usePaket } from "@/lib/veri";

const HIZLAR = [1, 2, 4];

export default function Kayitlar() {
  const p = usePaket();
  const [id, setId] = useState<string | null>(null);
  const kayitlar = p.hal === "hazir" ? p.veri.kayitlar : [];
  const secili = id ?? kayitlar[0]?.id ?? null;
  const k = useKayit(secili);
  return (
    <>
      <div className="sayfa-basi">
        <h1>Kayıtlar</h1>
        {kayitlar.length > 0 && (
          <label className="secici">
            <span>Uçuş</span>
            <select value={secili ?? ""} onChange={(o) => setId(o.target.value)}>
              {kayitlar.map((q) => <option key={q.id} value={q.id}>{q.ad}</option>)}
            </select>
          </label>
        )}
        {kayitlar.length > 0 && <p>{kayitlar.find((q) => q.id === secili)?.aciklama}</p>}
      </div>
      {p.hal === "yukleniyor" && <Yukleniyor ne="Kayıt listesi" />}
      {p.hal === "hata" && <Hata baslik="Kayıt listesi yüklenemedi" yenile={p.yenile}>Liste dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>}
      {p.hal === "hazir" && kayitlar.length === 0 && (
        <div className="hal"><h2>Kayıtlı uçuş yok</h2><p>Görev ekranından bir uçuş başlatın; bitince burada görünür.</p></div>
      )}
      {p.hal === "hazir" && secili && k.hal === "yukleniyor" && <Yukleniyor ne="Uçuş" />}
      {k.hal === "hata" && <Hata baslik="Bu uçuş açılamadı" yenile={k.yenile}>Kayıt dosyası okunamadı. Yeniden yükleyin ya da listeden başka bir uçuş seçin.</Hata>}
      {p.hal === "hazir" && k.hal === "hazir" && <Oynatici key={k.veri.id} kayit={k.veri} paket={p.veri} />}
    </>
  );
}

function Oynatici({ kayit, paket }: { kayit: Kayit; paket: Paket }) {
  const [i, setI] = useState(0);
  const [oynuyor, setOynuyor] = useState(false);
  const [hiz, setHiz] = useState(2);
  const [gercek, setGercek] = useState(false);
  const son = kayit.adimlar.length - 1;
  useEffect(() => {
    if (!oynuyor) return;
    const z = setInterval(() => setI((x) => Math.min(son, x + 1)), 1000 / hiz);
    return () => clearInterval(z);
  }, [oynuyor, hiz, son]);
  useEffect(() => { if (i >= son) setOynuyor(false); }, [i, son]);
  const git = useCallback((x: number) => { setOynuyor(false); setI(Math.max(0, Math.min(son, x))); }, [son]);
  const haritasiz = kayit.haritaId === "odometri";
  const harita = paket.haritalar[haritasiz ? "eski" : kayit.haritaId];
  if (!harita || son < 0) return <Hata baslik="Bu uçuş boş">Kayıtta hiç kare yok. Listeden başka bir uçuş seçin.</Hata>;
  return (
    <UcusEkrani harita={harita} rota={kayit.rota} adimlar={kayit.adimlar} secili={i} baslik="Kayıt haritası" gercekGoster={gercek} haritasiz={haritasiz}
      alt={
        <>
          <Serit adimlar={kayit.adimlar} secili={i} sec={git} />
          <div className="oynatma" role="group" aria-label="Oynatma">
            <button type="button" className="dugme ana" onClick={() => { if (i >= son) setI(0); setOynuyor(!oynuyor); }}>
              {oynuyor ? "Duraklat" : i >= son ? "Baştan oynat" : "Oynat"}
            </button>
            <button type="button" className="dugme" onClick={() => git(i - 1)} disabled={i === 0}>Önceki kare</button>
            <button type="button" className="dugme" onClick={() => git(i + 1)} disabled={i === son}>Sonraki kare</button>
            <label className="secici"><span>Hız</span>
              <select value={hiz} onChange={(o) => setHiz(Number(o.target.value))}>{HIZLAR.map((h) => <option key={h} value={h}>{h} kat</option>)}</select>
            </label>
            <label className="kutucuk"><input type="checkbox" checked={gercek} onChange={(o) => setGercek(o.target.checked)} />Gerçek yolu göster</label>
            <p className="sayac">Kare {i + 1} / {son + 1}</p>
          </div>
        </>
      } />
  );
}
