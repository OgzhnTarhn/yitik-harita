"use client";
import Link from "next/link";
import { useMemo, useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { Harita } from "@/bilesenler/Harita";
import { alanAdi, DURUM_ADI, OnarimSimge } from "@/bilesenler/OnarimDurumu";
import { metre, tarih, yuzde } from "@/lib/hukum";
import type { Nokta, OnarimDurumu, Paket } from "@/lib/turler";
import { useKararlar, usePaket } from "@/lib/veri";

const hektar = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });

export default function Degisim() {
  const p = usePaket();
  return (
    <>
      <div className="sayfa-basi">
        <h1>Değişim</h1>
        <p>Önceki uçuşun güvenilir kareleri bu alanlarda haritadan farklı bir yer gördü. Onayladığınız alan bir sonraki uçuşta kullanılır; eski harita silinmez.</p>
      </div>
      {p.hal === "yukleniyor" && <Yukleniyor ne="Değişim haritası" />}
      {p.hal === "hata" && <Hata baslik="Değişim haritası yüklenemedi" yenile={p.yenile}>Bölge dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>}
      {p.hal === "hazir" && <Govde paket={p.veri} />}
    </>
  );
}

function Govde({ paket }: { paket: Paket }) {
  const { onarimlar, bagli, kararVer } = useKararlar(paket.onarimlar);
  const [seciliId, setSecili] = useState<string | null>(null);
  const [kesim, setKesim] = useState(50);
  const [mesaj, setMesaj] = useState<{ metin: string; geri?: () => void } | null>(null);
  const secili = onarimlar.find((o) => o.id === seciliId) ?? onarimlar.find((o) => o.durum === "bekliyor") ?? onarimlar[0];
  const eski = paket.haritalar.eski;
  const yeni = paket.haritalar.yeni;
  const odak = useMemo(() => {
    if (!secili || !eski) return null;
    const [x0, y0, x1, y1] = secili.kose;
    const pay = Math.max(x1 - x0, y1 - y0) * 1.9;
    const olcek = Math.max(1, Math.min(6, (eski.sinir[2] - eski.sinir[0]) / pay));
    return { merkez: [(x0 + x1) / 2, (y0 + y1) / 2] as Nokta, olcek };
  }, [secili, eski]);
  if (!eski || !yeni) return <Hata baslik="Karşılaştırılacak görüntü yok">Bu bölgenin yeni görüntüsü pakette bulunmuyor.</Hata>;
  if (!secili) return <div className="hal"><h2>Değişen alan bulunmadı</h2><p>Önceki uçuşun gördüğü her yer haritayla uyuştu. Yapmanız gereken bir şey yok.</p></div>;

  const bekleyen = onarimlar.filter((o) => o.durum === "bekliyor");
  const siradaki = bekleyen.find((o) => o.id !== secili.id);
  const uygula = async (id: string, durum: OnarimDurumu, once: OnarimDurumu) => {
    setSecili(id); // karardan sonra ayni alanda kalinir: ikinci tik baska bir alani onaylamaz
    const oldu = await kararVer(id, durum);
    if (!oldu) return setMesaj({ metin: "Karar motora iletilemedi, hiçbir şey değişmedi. Bağlantıyı denetleyip yeniden deneyin." });
    const ne = { onaylandi: "onaylandı", reddedildi: "reddedildi", bekliyor: "yeniden karar bekliyor", geri_alindi: "geri alındı" }[durum];
    setMesaj({ metin: `${alanAdi(id)} ${ne}.`, geri: durum === "reddedildi" ? () => void uygula(id, once, durum) : undefined });
  };
  return (
    <div className="ucus">
      <aside className="ucus-yan" aria-label="Değişen alanlar" tabIndex={0}>
        <section className="blok karar" aria-labelledby="secili-ad">
          <h2 id="secili-ad">{alanAdi(secili.id)}</h2>
          <p className="durum-satiri"><OnarimSimge durum={secili.durum} />{DURUM_ADI[secili.durum]}</p>
          <dl className="olasiliklar">
            <div><dt>Büyüklük</dt><dd>{hektar.format(secili.alanHa)} hektar</dd></div>
            <div><dt>Eski haritayla uyum</dt><dd>{yuzde(secili.uyum)}</dd></div>
            <div><dt>Alanı gören kare</dt><dd>{secili.kareSayisi}</dd></div>
            <div><dt>En büyük konum hatası sınırı</dt><dd>{metre(secili.enKotuSinir)}</dd></div>
          </dl>
          {secili.kareSayisi < 3 && <p className="not-uyari"><strong>Az kare:</strong> Bu alanı yalnız {secili.kareSayisi} kare gördü. Emin değilseniz reddedin.</p>}
          <div className="dugmeler">
            {secili.durum !== "bekliyor" && siradaki && <button type="button" className="dugme ana" onClick={() => { setSecili(siradaki.id); setMesaj(null); }}>Sıradaki: {alanAdi(siradaki.id)}</button>}
            {secili.durum !== "onaylandi" && <button type="button" className={secili.durum === "bekliyor" ? "dugme ana" : "dugme"} onClick={() => void uygula(secili.id, "onaylandi", secili.durum)}>Onarımı onayla</button>}
            {secili.durum === "bekliyor" && <button type="button" className="dugme" onClick={() => void uygula(secili.id, "reddedildi", secili.durum)}>Onarımı reddet</button>}
            {secili.durum === "onaylandi" && <button type="button" className="dugme" onClick={() => void uygula(secili.id, "geri_alindi", secili.durum)}>Onarımı geri al</button>}
          </div>
          <div role="status" className="bildirim">
            {mesaj && <p>{mesaj.metin} {mesaj.geri && <button type="button" className="dugme sade" onClick={mesaj.geri}>Reddi geri al</button>}</p>}
          </div>
          {!bagli && <p className="kucuk">Motor bağlı değil. Kararlarınız yalnız bu tarayıcıda saklanır.</p>}
        </section>
        <section aria-labelledby="alanlar-ad">
          <h2 id="alanlar-ad">Bütün alanlar</h2>
          <p className="kucuk">
            {bekleyen.length > 0 ? `${onarimlar.length} alanın ${bekleyen.length} tanesi karar bekliyor.` : "Bütün alanlara karar verildi."}{" "}
            {onarimlar.some((o) => o.durum === "onaylandi") && <Link href="/">Onarılmış haritayla uçun</Link>}
          </p>
          <ul className="alanlar">
            {onarimlar.map((o) => (
              <li key={o.id}>
                <button type="button" aria-pressed={o.id === secili.id} onClick={() => { setSecili(o.id); setMesaj(null); }}>
                  <strong>{alanAdi(o.id)}</strong><span>{hektar.format(o.alanHa)} hektar</span>
                  <span className="durum-satiri"><OnarimSimge durum={o.durum} />{DURUM_ADI[o.durum]}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
        <section className="blok" aria-labelledby="aktar-ad">
          <h2 id="aktar-ad">Başka programda açın</h2>
          {bagli ? (
            <ul className="dosyalar">
              <li><a href="/api/disa-aktar/degisen-alanlar.geojson" download>Alan sınırları ve kararlar (GeoJSON)</a></li>
              {onarimlar.some((o) => o.durum === "onaylandi") ? (
                <>
                  <li><a href="/api/disa-aktar/onarim.tif" download>Onaylanan drone görüntüsü (GeoTIFF)</a></li>
                  <li><a href="/api/disa-aktar/onarim.json" download>Görüntünün künyesi (JSON)</a></li>
                </>
              ) : <li className="kucuk">Görüntü dosyası bir alan onaylanınca hazırlanır.</li>}
            </ul>
          ) : <p className="kucuk">Dosyaları demo sunucusu hazırlar; şu an bağlı değil.</p>}
        </section>
      </aside>
      <div className="ucus-harita">
        <Harita harita={eski} baslik="Eski ve yeni görüntü" ustGoruntu={{ goruntu: yeni.goruntu, kesim }} onarimlar={onarimlar}
          seciliOnarim={secili.id} baslangicOdak={odak} />
        <div className="karsilastir">
          <input type="range" min={0} max={100} step={5} value={kesim} onChange={(o) => setKesim(Number(o.target.value))}
            aria-label="Yeni görüntünün kapladığı pay" aria-valuetext={`Soldan yüzde ${kesim} yeni görüntü`} />
          <p><span>Solda yeni: {tarih(yeni.tarih)}</span><span>Sağda eski: {tarih(eski.tarih)}</span></p>
        </div>
      </div>
    </div>
  );
}
