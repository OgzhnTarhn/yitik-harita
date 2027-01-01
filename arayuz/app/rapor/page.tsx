"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { Harita } from "@/bilesenler/Harita";
import { Serit } from "@/bilesenler/Serit";
import { durumCumlesi, HUKUM_ADI, metre, tarih, yuzde } from "@/lib/hukum";
import { nedenAdi, raporCsv, raporOzeti } from "@/lib/rapor";
import type { Hukum, Kayit, Paket } from "@/lib/turler";
import { CANLI_KAYIT, useCanli, useKayit, usePaket } from "@/lib/veri";

export default function Rapor() {
  const [id, setId] = useState<string | null | undefined>(undefined); // undefined: adres henuz okunmadi
  useEffect(() => setId(new URLSearchParams(window.location.search).get("kayit")), []);
  const p = usePaket();
  return (
    <>
      {(id === undefined || p.hal === "yukleniyor") && <Yukleniyor ne="Rapor" />}
      {p.hal === "hata" && <Hata baslik="Rapor hazırlanamadı" yenile={p.yenile}>Bölge dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>}
      {id === null && <Hata baslik="Uçuş seçilmedi">Raporu, Kayıtlar ekranındaki “Uçuş raporu” bağlantısından açın.</Hata>}
      {id && p.hal === "hazir" && (id === CANLI_KAYIT ? <Canli paket={p.veri} /> : <Kayitli paket={p.veri} id={id} />)}
    </>
  );
}

function Kayitli({ paket, id }: { paket: Paket; id: string }) {
  const bilinen = paket.kayitlar.some((k) => k.id === id);
  const k = useKayit(bilinen ? id : null);
  if (!bilinen) return <Hata baslik="Bu uçuş bulunamadı">Kayıtlar ekranından bir uçuş seçip raporunu yeniden açın.</Hata>;
  if (k.hal === "yukleniyor") return <Yukleniyor ne="Uçuş" />;
  if (k.hal === "hata") return <Hata baslik="Uçuş kaydı okunamadı" yenile={k.yenile}>Kayıt dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>;
  return <Sayfa paket={paket} kayit={k.veri} />;
}

function Canli({ paket }: { paket: Paket }) {
  const c = useCanli();
  if (c.hal === "baglaniyor") return <Yukleniyor ne="Son uçuş" />;
  if (c.hal === "ucuyor") return <Hata baslik="Uçuş sürüyor">Rapor uçuş bitince hazırlanır. Görev ekranından izleyebilirsiniz.</Hata>;
  if (!c.kayit) return <Hata baslik="Bitmiş canlı uçuş yok">Motor yeniden başlayınca son uçuş silinir. Görev ekranından yeni bir uçuş başlatın.</Hata>;
  return <Sayfa paket={paket} kayit={c.kayit} />;
}

function Sayfa({ paket, kayit }: { paket: Paket; kayit: Kayit }) {
  const r = raporOzeti(kayit);
  const haritasiz = kayit.haritaId === "odometri";
  const harita = paket.haritalar[haritasiz ? "eski" : kayit.haritaId];
  if (!r || !harita) return <Hata baslik="Bu uçuş boş">Kayıtta hiç kare yok, rapor çıkarılamıyor.</Hata>;
  const indir = () => {
    const adres = URL.createObjectURL(new Blob(["\ufeff", raporCsv(kayit)], { type: "text/csv;charset=utf-8" }));
    const a = Object.assign(document.createElement("a"), { href: adres, download: `ucus-${kayit.id}.csv` });
    a.click();
    URL.revokeObjectURL(adres);
  };
  const buyuk = kayit.adimlar[r.enBuyuk.kare - 1];
  return (
    <article className="rapor">
      <header>
        <h1>Uçuş raporu: {kayit.ad}</h1>
        <p>{paket.bolge}. {haritasiz ? "Harita kullanılmadı." : `Kullanılan harita: ${harita.ad}, ${tarih(harita.tarih)}.`}</p>
        <div className="dugmeler yazdirma-disi">
          <button type="button" className="dugme ana" onClick={() => window.print()}>Yazdır ya da PDF kaydet</button>
          <button type="button" className="dugme" onClick={indir}>Kare kare tablo (CSV)</button>
          <Link className="dugme" href={kayit.id.startsWith("canli") ? "/" : "/kayit/"}>Uçuşa dön</Link>
        </div>
      </header>
      <section aria-labelledby="r-sonuc">
        <h2 id="r-sonuc">Sonuç</h2>
        <p>{durumCumlesi(kayit.durum, r.fark.son)} Son karede bulunan konum ile gerçek konum arasında {metre(r.fark.son)} vardı.</p>
        <dl className="rapor-olculer">
          <Olcu ad="Planlanan yol" deger={metre(r.rotaM)} />
          <Olcu ad="Haritayla eşleşen kare" deger={`${r.eslesen} / ${r.kare}`} alt={yuzde(r.eslesen / r.kare)} />
          <Olcu ad="En büyük hata çemberi" deger={metre(Math.ceil(r.enBuyuk.yaricap))} alt={`${r.enBuyuk.kare}. karede, haritada işaretli`} />
          <Olcu ad="Gerçek fark, ortanca" deger={metre(r.fark.ortanca)} alt={`en çok ${metre(r.fark.enBuyuk)}`} />
          <Olcu ad="Gerçek konum çemberin içinde" deger={`${r.fark.cemberde} / ${r.kare} kare`} alt={yuzde(r.fark.cemberde / r.kare)} />
          {r.gps && <Olcu ad="GPS uyuşmazlığı" deger={r.gps.uyari ? `${r.gps.uyari} kare` : "Yok"} alt={r.gps.ilkUyari ? `ilk uyarı ${r.gps.ilkUyari}. karede` : undefined} />}
        </dl>
      </section>
      <div className="rapor-harita">
        <Harita harita={harita} baslik="Uçuşun yolu" haritasiz={haritasiz} rota={kayit.rota} iz={kayit.adimlar.map((a) => a.tahmin)}
          gercekIz={kayit.adimlar.map((a) => a.gercek)} isaret={buyuk && { konum: buyuk.tahmin, yaricap: r.enBuyuk.yaricap, ad: "En büyük çember" }} />
        <Serit adimlar={kayit.adimlar} secili={r.enBuyuk.kare - 1} />
      </div>
      <div className="rapor-iki">
        <section aria-labelledby="r-hukum">
          <h2 id="r-hukum">Konumun durumu</h2>
          <Tablo satirlar={(["guvenilir", "dikkat", "yok"] as Hukum[]).map((h) => [HUKUM_ADI[h], r.hukumler[h]])} toplam={r.kare} />
        </section>
        <section aria-labelledby="r-neden">
          <h2 id="r-neden">Eşleşmeyen kareler</h2>
          {haritasiz ? <p>Bu uçuşta eşleştirme denenmedi.</p>
            : r.nedenler.length === 0 ? <p>Bütün kareler haritayla eşleşti.</p>
            : <Tablo satirlar={r.nedenler.map((n) => [nedenAdi(n.neden), n.kare])} toplam={r.kare} />}
        </section>
      </div>
      <footer>
        <p>Bu bir simülasyondur; kareler drone mozaiğinden üretildi, gerçek uçuş yapılmadı. Gerçek konum yalnız simülasyonda bilinir.</p>
        {paket.atif.map((a) => <p key={a}>{a}</p>)}
      </footer>
    </article>
  );
}

function Olcu({ ad, deger, alt }: { ad: string; deger: string; alt?: string }) {
  return <div><dt>{ad}</dt><dd><strong>{deger}</strong>{alt && <span>{alt}</span>}</dd></div>;
}

function Tablo({ satirlar, toplam }: { satirlar: [string, number][]; toplam: number }) {
  return (
    <dl className="olasiliklar">
      {satirlar.map(([ad, n]) => <div key={ad}><dt>{ad}</dt><dd>{n} kare, {yuzde(n / toplam)}</dd></div>)}
    </dl>
  );
}
