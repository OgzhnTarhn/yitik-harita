"use client";
import Link from "next/link";
import { useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { Serit } from "@/bilesenler/Serit";
import { UcusEkrani } from "@/bilesenler/UcusEkrani";
import { GUVEN_SINIRI_M, metre, tarih } from "@/lib/hukum";
import type { Kayit, Paket } from "@/lib/turler";
import { type Canli, useCanli, usePaket } from "@/lib/veri";

const ESKI_SAYILIR_S = 20; // motor islemcide kare basina birkac saniye surebilir

export default function Gorev() {
  const p = usePaket();
  const c = useCanli();
  return (
    <>
      <h1 className="gizli">Görev</h1>
      {p.hal === "yukleniyor" && <Yukleniyor ne="Harita" />}
      {p.hal === "hata" && <Hata baslik="Harita paketi yüklenemedi" yenile={p.yenile}>Bölge dosyasına ulaşılamadı. Dosyaların kurulu olduğunu denetleyip yeniden yükleyin.</Hata>}
      {p.hal === "hazir" && <Govde paket={p.veri} c={c} />}
    </>
  );
}

function Govde({ paket, c }: { paket: Paket; c: Canli }) {
  const k = c.kayit;
  if (c.hal === "baglaniyor") return <Yukleniyor ne="Motor bağlantısı" />;
  const harita = k && paket.haritalar[k.haritaId];
  if (k && harita && k.adimlar.length > 0) {
    const eski = c.hal === "kopuk" || (c.hal === "ucuyor" && c.sonVeriSaniye > ESKI_SAYILIR_S);
    return (
      <>
        {c.hal === "kopuk" && (
          <div className="serit-uyari" role="alert">
            <p><strong>Motor bağlantısı koptu.</strong> Haritadaki konum son bilinen konumdur.</p>
            <button type="button" className="dugme" onClick={c.yenidenBaglan}>Yeniden bağlan</button>
          </div>
        )}
        <UcusEkrani harita={harita} rota={k.rota} adimlar={k.adimlar} secili={k.adimlar.length - 1} baslik="Canlı görev haritası"
          eskiSaniye={eski ? Math.max(1, c.sonVeriSaniye) : undefined}
          alt={<Serit adimlar={k.adimlar} secili={k.adimlar.length - 1} />}
          yan={c.hal === "bitti" ? <Bitis kayit={k} /> : c.hal === "ucuyor" ? <button type="button" className="dugme" onClick={() => void c.durdur()}>Uçuşu durdur</button> : null} />
        {c.hal === "bitti" && <Baslat paket={paket} c={c} yeniden />}
      </>
    );
  }
  if (c.hal === "kopuk")
    return (
      <div className="hal">
        <h2>Motora bağlı değilsiniz</h2>
        <p>Canlı görev için konum motoru çalışmalı. Bağlantı olmadan da daha önce kaydedilmiş uçuşları izleyebilirsiniz.</p>
        <div className="dugmeler">
          <button type="button" className="dugme ana" onClick={c.yenidenBaglan}>Yeniden bağlan</button>
          <Link className="dugme" href="/kayit/">Kayıtları aç</Link>
        </div>
      </div>
    );
  if (c.hal === "ucuyor") return <Yukleniyor ne="İlk konum" />;
  return <Baslat paket={paket} c={c} basarisiz={c.hal === "bitti"} />;
}

function Bitis({ kayit }: { kayit: Kayit }) {
  const son = kayit.adimlar.at(-1);
  if (!son) return null;
  const fark = Math.hypot(son.gercek[0] - son.tahmin[0], son.gercek[1] - son.tahmin[1]);
  const ne = {
    vardi: fark > GUVEN_SINIRI_M ? "Araç rotanın sonuna vardığını sandı ama varmadı." : "Uçuş rotanın sonuna ulaştı.",
    sure_bitti: "Uçuş süresi doldu, rota tamamlanmadı.",
    belirsizlikte_durdu: "Belirsizlik 50 metreyi aştığı için araç durdu.",
    goruntu_alanindan_cikti: "Araç görüntüsü olan alanın dışına çıktı.",
    durduruldu: "Uçuşu siz durdurdunuz.",
    motor_koptu: "Konum motoru yanıt vermediği için uçuş kesildi. Motoru yeniden başlatıp yeni bir uçuş açın.",
  }[kayit.durum];
  return (
    <section className="blok" role="status">
      <h3>Uçuş bitti</h3>
      <p>{ne} Benzetimdeki gerçek konumla son tahmin arasında {metre(fark)} fark var.</p>
    </section>
  );
}

function Baslat({ paket, c, yeniden, basarisiz }: { paket: Paket; c: Canli; yeniden?: boolean; basarisiz?: boolean }) {
  const secenek = Object.entries(paket.haritalar).filter(([id]) => id !== "yeni");
  const [sec, setSec] = useState(secenek[0]?.[0] ?? "");
  const [hata, setHata] = useState<string | null>(null);
  const [bekle, setBekle] = useState(false);
  return (
    <form className={yeniden ? "baslat baslat-alt" : "baslat"}
      onSubmit={(o) => {
        o.preventDefault();
        setBekle(true);
        setHata(null);
        void c.baslat(sec).then((h) => { setHata(h); setBekle(false); });
      }}>
      <h2>{yeniden ? "Yeni uçuş" : "Henüz uçuş yok"}</h2>
      <p>Bölge: {paket.bolge}. Araç uydu konumu almaz, yolunu yalnız kameraya ve seçtiğiniz haritaya göre bulur.</p>
      <fieldset>
        <legend>Araç hangi haritayı kullansın?</legend>
        {secenek.map(([id, h]) => (
          <label key={id} className="secenek">
            <input type="radio" name="harita" value={id} checked={sec === id} onChange={() => setSec(id)} />
            <span><strong>{h.ad}</strong><br />{tarih(h.tarih)}</span>
          </label>
        ))}
      </fieldset>
      {hata && <p className="alan-hata" role="alert">{hata}</p>}
      {!hata && !bekle && basarisiz && (
        <p className="alan-hata" role="alert">Son uçuş ilk konumu alamadan bitti. Yeniden başlatın; yine olursa motorun günlüğüne bakın.</p>
      )}
      <button type="submit" className="dugme ana" disabled={bekle || !sec}>{bekle ? "Başlatılıyor…" : "Uçuşu başlat"}</button>
    </form>
  );
}
