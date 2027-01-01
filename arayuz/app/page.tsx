"use client";
import Link from "next/link";
import { useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { Harita } from "@/bilesenler/Harita";
import { Serit } from "@/bilesenler/Serit";
import { UcusEkrani } from "@/bilesenler/UcusEkrani";
import { GUVEN_SINIRI_M, metre, tarih } from "@/lib/hukum";
import type { Kayit, Paket } from "@/lib/turler";
import { type Canli, type GpsSecimi, useCanli, useKararlar, useKayit, useMotor, usePaket } from "@/lib/veri";

const GPS_SECENEKLERI: [GpsSecimi, string, string][] = [
  ["yok", "Yok", "Uydu konumu kesik"],
  ["dogru", "Var", "Birkaç metre hatayla doğru"],
  ["kayan", "Var ama kayıyor", "20 saniye sonra gerçek yerden uzaklaşmaya başlar"],
];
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
        {c.hal === "bitti" && <YeniUcus paket={paket} c={c} />}
      </>
    );
  }
  if (c.hal === "ucuyor") return <Yukleniyor ne="İlk konum" />;
  return <Hazirlik paket={paket} c={c} />;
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

/** Ucus oncesi: secilen harita ve rota gorunur; motor kapaliysa kayitli ucusa yol gosterilir. */
function Hazirlik({ paket, c }: { paket: Paket; c: Canli }) {
  const [sec, setSec] = useState("eski");
  const ornek = useKayit(paket.kayitlar[0]?.id ?? null); // canli ucus ayni rotayi izler
  const harita = paket.haritalar[sec] ?? paket.haritalar.eski;
  return (
    <div className="ucus">
      <section className="ucus-yan" aria-label="Uçuş hazırlığı">
        <Baslat paket={paket} c={c} sec={sec} setSec={setSec} basarisiz={c.hal === "bitti"} />
      </section>
      <div className="ucus-harita">
        {harita && <Harita harita={harita} baslik="Uçuş rotası" rota={ornek.hal === "hazir" ? ornek.veri.rota : undefined} />}
      </div>
    </div>
  );
}

function YeniUcus({ paket, c }: { paket: Paket; c: Canli }) {
  const [sec, setSec] = useState("eski");
  return <div className="yeni-ucus"><Baslat paket={paket} c={c} sec={sec} setSec={setSec} /></div>;
}

function Baslat({ paket, c, sec, setSec, basarisiz }: {
  paket: Paket; c: Canli; sec: string; setSec: (id: string) => void; basarisiz?: boolean;
}) {
  const bagli = c.hal !== "kopuk";
  const { motor, yenile } = useMotor(bagli);
  const { onarimlar } = useKararlar(paket.onarimlar);
  const [hata, setHata] = useState<string | null>(null);
  const [bekle, setBekle] = useState(false);
  const [gps, setGps] = useState<GpsSecimi>("yok");
  const onayli = onarimlar.filter((o) => o.durum === "onaylandi").length;
  if (!bagli || motor === "kapali")
    return (
      <div className="baslat">
        <h2>Canlı uçuş şu an kapalı</h2>
        <p>{paket.bolge}. Konum motoru yanıt vermiyor. Motoru başlatıp yeniden denetleyin ya da bu rotada kaydedilmiş uçuşları izleyin.</p>
        <div className="dugmeler">
          <Link className="dugme ana" href="/kayit/">Kayıtlı uçuşu izle</Link>
          <button type="button" className="dugme" onClick={bagli ? yenile : c.yenidenBaglan}>Motoru yeniden denetle</button>
        </div>
      </div>
    );
  const secenek = Object.entries(paket.haritalar).filter(([id]) => id !== "yeni");
  return (
    <form className="baslat"
      onSubmit={(o) => {
        o.preventDefault();
        setBekle(true);
        setHata(null);
        void c.baslat(sec, gps).then((h) => { setHata(h); setBekle(false); if (h) yenile(); });
      }}>
      <h2>Yeni uçuş</h2>
      <p>{paket.bolge}. Araç yolunu yalnız kameraya ve seçtiğiniz haritaya göre bulur; uydu konumunu kullanmaz.</p>
      <fieldset>
        <legend>Araç hangi haritayı kullansın?</legend>
        {secenek.map(([id, h]) => {
          const kapali = id === "onarilmis" && onayli === 0;
          return (
            <label key={id} className="secenek">
              <input type="radio" name="harita" value={id} checked={sec === id} disabled={kapali} onChange={() => setSec(id)} />
              <span>
                <strong>{h.ad}</strong><br />
                {id !== "onarilmis" ? tarih(h.tarih) : kapali ? "Henüz onaylanmış onarım yok" : `${onayli} onarım, ${tarih(h.tarih)}`}
              </span>
            </label>
          );
        })}
      </fieldset>
      <fieldset>
        <legend>Karşılaştırmak için uydu konumu (benzetim)</legend>
        {GPS_SECENEKLERI.map(([id, ad, aciklama]) => (
          <label key={id} className="secenek">
            <input type="radio" name="gps" value={id} checked={gps === id} onChange={() => setGps(id)} />
            <span><strong>{ad}</strong><br />{aciklama}</span>
          </label>
        ))}
      </fieldset>
      {onayli === 0 && <p><Link href="/degisim/">Değişen alanlara bakıp onarım onaylayın</Link></p>}
      {hata && <p className="alan-hata" role="alert">{hata}</p>}
      {!hata && !bekle && basarisiz && (
        <p className="alan-hata" role="alert">Son uçuş ilk konumu alamadan bitti. Yeniden başlatın; yine olursa motorun günlüğüne bakın.</p>
      )}
      <button type="submit" className="dugme ana" disabled={bekle || !sec || motor === "soruluyor"}>
        {bekle ? "Başlatılıyor…" : motor === "soruluyor" ? "Motor denetleniyor…" : "Uçuşu başlat"}
      </button>
    </form>
  );
}
