import { kalanYolMetre, metre, type SonGuvenilir } from "@/lib/hukum";
import type { Adim } from "@/lib/turler";

/** Devam mi donus mu: harita bundan sonra hic eslesmezse konum ne kadar daha kullanilir, son saglam nokta nerede. */
export function KalanYol({ adim, son }: { adim: Adim; son: SonGuvenilir | null }) {
  if (adim.kalanYol === undefined || adim.kalanYol === null) return null;
  const kalan = kalanYolMetre(adim.kalanYol);
  return (
    <section className="blok" aria-labelledby="kalan-baslik">
      <h3 id="kalan-baslik">{kalan > 0 ? `Haritasız yaklaşık ${metre(kalan)} gidilebilir` : "Haritasız gidilecek yol kalmadı"}</h3>
      <p>
        {kalan > 0
          ? "Bundan sonra hiçbir kare eşleşmezse konum bu kadar yol sonra kullanılamaz olur."
          : "Haritaya uyan bir yer görünmeden ilerlemeyin."}
      </p>
      <p>
        {son === null
          ? "Bu uçuşta haritayla doğrulanmış bir nokta yok."
          : son.kare === 0
            ? "Konum bu karede haritayla doğrulandı."
            : `Haritayla doğrulanan son nokta ${metre(son.yol)} geride, ${son.kare} kare önce.`}
      </p>
    </section>
  );
}
