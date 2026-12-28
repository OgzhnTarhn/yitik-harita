"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { type ReactNode, useEffect, useState } from "react";

const SAYFALAR = [
  ["/", "Görev"],
  ["/degisim/", "Değişim"],
  ["/onarim/", "Onarım geçmişi"],
  ["/kayit/", "Kayıtlar"],
  ["/sonuclar/", "Sonuçlar"],
] as const;

export function Kabuk({ children }: { children: ReactNode }) {
  const yer = usePathname();
  const [tema, setTema] = useState<"light" | "dark" | null>(null);
  useEffect(() => setTema((document.documentElement.dataset.theme as "light" | "dark") ?? "light"), []);
  const degistir = () => {
    const y = tema === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = y;
    setTema(y);
    try {
      localStorage.setItem("yitik-harita-tema", y);
    } catch {
      /* tercih saklanamadi; oturum boyunca gecerli */
    }
  };
  return (
    <>
      <a className="atla" href="#icerik">İçeriğe atla</a>
      <header className="ust">
        <p className="ad">Yitik Harita</p>
        <nav aria-label="Ana gezinme">
          <ul>
            {SAYFALAR.map(([adres, ad]) => (
              <li key={adres}>
                <Link href={adres} aria-current={(yer === "/" ? "/" : `${yer.replace(/\/$/, "")}/`) === adres ? "page" : undefined}>{ad}</Link>
              </li>
            ))}
          </ul>
        </nav>
        <button type="button" className="dugme sade" onClick={degistir}>{tema === "dark" ? "Açık temaya geç" : "Koyu temaya geç"}</button>
      </header>
      <p className="benzetim" role="note">
        <strong>Simülasyon.</strong> Kareler drone mozaiğinden üretildi, gerçek uçuş yapılmadı.
      </p>
      <main id="icerik" tabIndex={-1}>{children}</main>
    </>
  );
}
