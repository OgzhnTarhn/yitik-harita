"use client";
import { Hata, Yukleniyor } from "@/bilesenler/Haller";
import { OnarimSimge } from "@/bilesenler/OnarimDurumu";
import { useJson, usePaket } from "@/lib/veri";

interface Olcum { ad: string; deger: number; alt?: number; ust?: number; birim: "oran" | "m" | "ms"; not?: string }
interface Soru { soru: string; cevap: string; olcumler: Olcum[]; kaynak: string }
interface Sonuclar { giris: string; sorular: Soru[]; kapilar: { ad: string; olcut: string; sonuc: string; gecti: boolean }[]; sinirlar: string[]; atif: string[] }

const ondalik = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });
const yuzde = new Intl.NumberFormat("tr-TR", { style: "percent", maximumFractionDigits: 1 });
const yaz = (v: number, b: Olcum["birim"]) => (b === "oran" ? yuzde.format(v) : `${ondalik.format(v)} ${b}`);

export default function Sayfa() {
  const s = useJson<Sonuclar>("/veri/sonuclar.json");
  const p = usePaket();
  return (
    <>
      <div className="sayfa-basi">
        <h1>Sonuçlar</h1>
        {s.hal === "hazir" && <p>{s.veri.giris}</p>}
      </div>
      {s.hal === "yukleniyor" && <Yukleniyor ne="Ölçümler" />}
      {s.hal === "hata" && <Hata baslik="Ölçümler yüklenemedi" yenile={s.yenile}>Sonuç dosyasına ulaşılamadı. Yeniden yükleyin.</Hata>}
      {s.hal === "hazir" && (
        <div className="dar">
          {s.veri.sorular.map((q) => (
            <section key={q.soru} className="soru">
              <h2>{q.soru}</h2>
              <p className="cevap">{q.cevap}</p>
              <Olcumler o={q.olcumler} />
              <p className="kucuk">Kaynak: <code>{q.kaynak}</code></p>
            </section>
          ))}
          <section className="soru">
            <h2>Önceden yazılmış ölçütler</h2>
            <div className="tablo-kabi" tabIndex={0} role="region" aria-label="Ölçütler">
              <table>
                <thead><tr><th scope="col">Bölüm</th><th scope="col">Ölçüt</th><th scope="col">Ölçülen</th><th scope="col">Sonuç</th></tr></thead>
                <tbody>{s.veri.kapilar.map((k) => <tr key={k.ad}><th scope="row">{k.ad}</th><td>{k.olcut}</td><td>{k.sonuc}</td><td><span className="durum-satiri"><OnarimSimge durum={k.gecti ? "onaylandi" : "reddedildi"} /><strong>{k.gecti ? "Tuttu" : "Tutmadı"}</strong></span></td></tr>)}</tbody>
              </table>
            </div>
          </section>
          <section className="soru"><h2>Sınırlar</h2><ul>{s.veri.sinirlar.map((x) => <li key={x}>{x}</li>)}</ul></section>
          {p.hal === "hazir" && (
            <section className="soru"><h2>Bu demodaki görüntüler</h2><p>{p.veri.bolge}</p><ul>{p.veri.atif.map((x) => <li key={x}>{x}</li>)}</ul></section>
          )}
          <section className="soru"><h2>Ölçümlerdeki görüntüler</h2><ul>{s.veri.atif.map((x) => <li key={x}>{x}</li>)}</ul></section>
        </div>
      )}
    </>
  );
}

function Olcumler({ o }: { o: Olcum[] }) {
  if (!o.length) return null;
  return (
    <dl className="olcumler">
      {o.map((m) => {
        const oran = m.birim === "oran";
        return (
          <div key={m.ad}>
            <dt>{m.ad}</dt>
            <dd>
              {oran && (
                <svg viewBox="0 0 200 16" preserveAspectRatio="none" aria-hidden="true">
                  <line x1="0" x2="200" y1="8" y2="8" className="eksen" />
                  {m.alt !== undefined && m.ust !== undefined && <rect x={200 * m.alt} width={Math.max(1, 200 * (m.ust - m.alt))} y="5" height="6" className="aralik" />}
                  <rect x={200 * m.deger - 1.500} width="3" y="1" height="14" className="deger" />
                </svg>
              )}
              <strong>{yaz(m.deger, m.birim)}</strong>
              <span className="kucuk">{m.alt !== undefined && m.ust !== undefined ? `%95 aralık ${yaz(m.alt, m.birim)} ile ${yaz(m.ust, m.birim)}` : m.not ?? ""}</span>
            </dd>
          </div>
        );
      })}
    </dl>
  );
}
