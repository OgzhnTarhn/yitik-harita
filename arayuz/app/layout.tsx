import "@fontsource-variable/atkinson-hyperlegible-next";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Kabuk } from "@/bilesenler/Kabuk";
import "./degerler.css";
import "./arayuz.css";

export const metadata: Metadata = {
  title: { default: "Görev | Yitik Harita", template: "%s | Yitik Harita" },
  description: "Uydu konumu kesildiğinde drone konumunu haritadan bulan, haritanın eskidiği yeri söyleyen araştırma yazılımı.",
};

const TEMA = `try{var t=localStorage.getItem("yitik-harita-tema")}catch(e){}document.documentElement.dataset.theme=t||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light")`;

export default function Kok({ children }: { children: ReactNode }) {
  return (
    <html lang="tr" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: TEMA }} />
      </head>
      <body><Kabuk>{children}</Kabuk></body>
    </html>
  );
}
