"use client";
import Link from "next/link";
import { useState } from "react";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { alanAdi, alanNo, DURUM_ADI, OnarimSimge } from "@/bilesenler/OnarimDurumu";
import { metre, tarih } from "@/lib/hukum";
import type { Paket } from "@/lib/turler";
import { useKararlar, usePaket } from "@/lib/veri";

const zaman = new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
const hektar = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });

export default function OnarimGecmisi() {
  const p = usePaket();
  return (
    <>
      <div className="sayfa-basi">
        <h1>Onarımlar</h1>
        <p>Her onarım eski haritanın üstüne ayrı bir katman olarak konur. Geri aldığınızda o yerde eski harita yeniden görünür.</p>
      </div>
      {p.hal === "yukleniyor" && <Yukleniyor ne="Onarımlar" />}
      {p.hal === "hata" && <Hata baslik="Onarımlar yüklenemedi" yenile={p.yenile}>Bölge dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>}
      {p.hal === "hazir" && <Tablo paket={p.veri} />}
    </>
  );
}

function Tablo({ paket }: { paket: Paket }) {
  const { onarimlar, bagli, kararVer } = useKararlar(paket.onarimlar);
  const [mesaj, setMesaj] = useState("");
  const gecmis = onarimlar.filter((o) => o.durum !== "bekliyor").sort((a, b) => (b.zaman ?? "").localeCompare(a.zaman ?? ""));
  const bekleyen = onarimlar.length - gecmis.length;
  const degistir = async (id: string, durum: "onaylandi" | "geri_alindi") => {
    const oldu = await kararVer(id, durum);
    setMesaj(oldu ? `${alanAdi(id)} ${durum === "onaylandi" ? "onaylandı" : "geri alındı"}.` : "Karar motora iletilemedi, hiçbir şey değişmedi. Yeniden deneyin.");
  };
  return (
    <div className="dar">
      <p role="status" className="bildirim">{mesaj}</p>
      {!bagli && <p className="kucuk">Motor bağlı değil. Kararlarınız yalnız bu tarayıcıda saklanır.</p>}
      {bekleyen > 0 && <p><Link href="/degisim/">{bekleyen} alan karar bekliyor</Link></p>}
      {gecmis.length === 0 ? (
        <div className="hal"><h2>Henüz karar verilmedi</h2><p>Onayladığınız ya da reddettiğiniz alanlar burada sıralanır.</p>
          <Link className="dugme ana" href="/degisim/">Değişen alanlara bak</Link></div>
      ) : (
        <div className="tablo-kabi" tabIndex={0} role="region" aria-label="Onarım kararları">
          <table>
            <thead><tr><th scope="col">Alan</th><th scope="col">Durum</th><th scope="col">Karar zamanı</th><th scope="col">Kaynak uçuş</th><th scope="col" className="sayi">Büyüklük</th><th scope="col" className="sayi">Kare</th><th scope="col" className="sayi">Hata sınırı</th><th scope="col">İşlem</th></tr></thead>
            <tbody>
              {gecmis.map((o) => (
                <tr key={o.id}>
                  <th scope="row">{alanNo(o.id)}</th>
                  <td><span className="durum-satiri"><OnarimSimge durum={o.durum} />{DURUM_ADI[o.durum]}</span></td>
                  <td>{o.zaman ? zaman.format(new Date(o.zaman)) : "Bilinmiyor"}</td>
                  <td>{tarih(o.ucusTarihi)}</td>
                  <td className="sayi">{hektar.format(o.alanHa)} ha</td><td className="sayi">{o.kareSayisi}</td><td className="sayi">{metre(o.enKotuSinir)}</td>
                  <td>
                    <button type="button" className="dugme" onClick={() => void degistir(o.id, o.durum === "onaylandi" ? "geri_alindi" : "onaylandi")}
                      aria-label={`${alanAdi(o.id)}: ${o.durum === "onaylandi" ? "Onarımı geri al" : "Onarımı onayla"}`}>
                      {o.durum === "onaylandi" ? "Onarımı geri al" : "Onarımı onayla"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
