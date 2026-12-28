// Operatorun gordugu hukum: tek yerde hesaplanir, butun ekranlar ayni sonucu gosterir.
import type { Adim, Hukum, Neden } from "./turler";

export const GUVEN_SINIRI_M = 25;
export const DUR_SINIRI_M = 50;

export interface Durum {
  hukum: Hukum;
  /** Haritada cizilen cemberin yaricapi (m) */
  yaricap: number;
  /** Cember nereden geliyor: bu karenin haritayla eslesmesi mi, onceki konumdan yuruyen hesap mi */
  kaynak: "harita" | "yurutme";
}

export function durumHesapla(a: Pick<Adim, "sinir" | "std">): Durum {
  const yurutme = 2 * a.std;
  const haritadan = a.sinir !== null && a.sinir <= GUVEN_SINIRI_M;
  const yaricap = haritadan ? Math.max(a.sinir as number, 1) : Math.max(yurutme, 1);
  const hukum: Hukum = yaricap <= GUVEN_SINIRI_M ? "guvenilir" : yaricap <= DUR_SINIRI_M ? "dikkat" : "yok";
  return { hukum, yaricap, kaynak: haritadan ? "harita" : "yurutme" };
}

const tam = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 });
const bir = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });
export const metre = (m: number) => `${(m < 10 ? bir : tam).format(m)} m`;
export const yuzde = (o: number, basamak = 0) =>
  new Intl.NumberFormat("tr-TR", { style: "percent", maximumFractionDigits: basamak }).format(o);
export const tarih = (iso: string) =>
  new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "long", year: "numeric" }).format(
    new Date(iso.length === 10 ? `${iso}T12:00:00` : iso),
  );

export const HUKUM_ADI: Record<Hukum, string> = { guvenilir: "Güvenilir", dikkat: "Dikkat", yok: "Konum yok" };

export function hukumCumlesi(d: Durum): { cumle: string; eylem: string } {
  if (d.hukum === "yok")
    return { cumle: "Konum bilinmiyor.", eylem: "Aracı durdurun ya da gözle uçurun. Haritadaki noktaya güvenmeyin." };
  if (d.hukum === "dikkat")
    return {
      cumle: `Konum ${metre(d.yaricap)} kadar yanılabilir.`,
      eylem: "Yavaşlayın. Engellerden en az bu kadar uzak durun.",
    };
  return {
    cumle: `Konum ${metre(d.yaricap)} içinde.`,
    eylem: d.kaynak === "harita" ? "Göreve devam edebilirsiniz." : "Son kare haritayla eşleşmedi, konum hesapla yürütülüyor.",
  };
}

export const NEDENLER: Record<Neden, { ad: string; aciklama: string; oneri: string }> = {
  harita_uyusmuyor: {
    ad: "Görüntü haritayla uyuşmuyor",
    aciklama: "Harita değişmiş ya da kare benzer bir yerle karışmış olabilir. Sistem ikisini ayıramıyor.",
    oneri: "Değişim ekranında bu alanın onarımına bakın. Onarım yoksa birkaç saniye düz uçun.",
  },
  harita_degismis: {
    ad: "Harita değişmiş",
    aciklama: "Kamera net görüyor ama gördüğü yer haritadakine benzemiyor.",
    oneri: "Değişim ekranında bu alanın onarımına bakın.",
  },
  dokusuz: {
    ad: "Ayırt edici iz yok",
    aciklama: "Altınızdaki yer tekdüze: su, tarla ya da orman gibi.",
    oneri: "Yol, yapı ya da kıyı görünen bir yere yönelin.",
  },
  goruntu_bozuk: {
    ad: "Görüntü bozuk",
    aciklama: "Kare bulanık, karanlık ya da çok sıkıştırılmış.",
    oneri: "Yavaşlayın ve merceği kontrol edin.",
  },
  yanlis_eslesme: {
    ad: "Benzer yerle karışıyor",
    aciklama: "Haritada bu görüntüye benzeyen birden çok yer var.",
    oneri: "Birkaç saniye düz uçun; sonraki kareler ayırt eder.",
  },
};

/** Olasiligi en yuksek nedeni verir; hicbiri belirgin degilse null (arayuz "tek neden belirgin degil" der). */
export function baskinNeden(n: Adim["nedenler"], enAz = 0.4): Neden | null {
  let en: Neden | null = null;
  for (const [ad, p] of Object.entries(n) as [Neden, number][]) if (p >= enAz && (en === null || p > (n[en] ?? 0))) en = ad;
  return en;
}
