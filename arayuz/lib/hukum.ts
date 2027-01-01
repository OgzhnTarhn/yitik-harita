// Operatorun gordugu hukum: tek yerde hesaplanir, butun ekranlar ayni sonucu gosterir.
import type { Adim, Hukum, Kayit, Neden } from "./turler";

export const GUVEN_SINIRI_M = 25;
export const DUR_SINIRI_M = 50;

export interface Durum {
  hukum: Hukum;
  /** Haritada cizilen cemberin yaricapi (m) */
  yaricap: number;
  /** Bu kare haritayla eslesti mi, yoksa konum onceki kareden hareketle mi yurutuluyor */
  kaynak: "harita" | "yurutme";
}

/** Kare haritada guvenilir bir yerle eslesti mi */
export const kareEslesti = (a: Pick<Adim, "sinir">) => a.sinir !== null && a.sinir <= GUVEN_SINIRI_M;

export function durumHesapla(a: Pick<Adim, "sinir" | "std">): Durum {
  // Cizilen nokta filtrenin tahminidir. Tek karenin siniri filtrenin belirsizliginden kucukse onu yazmak konumu
  // oldugundan kesin gosterir; bu yuzden ikisinin buyugu alinir.
  const yurutme = 2 * a.std;
  const haritadan = kareEslesti(a);
  const yaricap = Math.max(haritadan ? (a.sinir as number) : 0, yurutme, 1);
  const hukum: Hukum = yaricap <= GUVEN_SINIRI_M ? "guvenilir" : yaricap <= DUR_SINIRI_M ? "dikkat" : "yok";
  return { hukum, yaricap, kaynak: haritadan ? "harita" : "yurutme" };
}

export interface SonGuvenilir {
  i: number;
  /** O kareden beri gecen kare ve bulunan iz boyunca gidilen yol */
  kare: number;
  yol: number;
}

/** Haritayla eslesen ve konumu guvenilir olan son kare; hic olmadiysa null. */
export function sonGuvenilir(adimlar: Pick<Adim, "sinir" | "std" | "tahmin">[], secili: number): SonGuvenilir | null {
  let yol = 0;
  for (let i = secili; i >= 0; i--) {
    const a = adimlar[i];
    if (!a) return null;
    if (kareEslesti(a) && durumHesapla(a).hukum === "guvenilir") return { i, kare: secili - i, yol };
    const b = adimlar[i - 1];
    if (b) yol += Math.hypot(a.tahmin[0] - b.tahmin[0], a.tahmin[1] - b.tahmin[1]);
  }
  return null;
}

/** Kalan yol asagi yuvarlanir: fazla soylemek araci haritasiz birakir. */
export const kalanYolMetre = (m: number) => Math.floor(m / 50) * 50;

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

export const DURUM_CUMLESI: Record<Kayit["durum"], string> = {
  vardi: "Uçuş rotanın sonuna ulaştı.",
  sure_bitti: "Uçuş süresi doldu, rota tamamlanmadı.",
  belirsizlikte_durdu: "Belirsizlik 50 metreyi aştığı için araç durdu.",
  goruntu_alanindan_cikti: "Araç görüntüsü olan alanın dışına çıktı.",
  durduruldu: "Uçuşu siz durdurdunuz.",
  motor_koptu: "Konum motoru yanıt vermediği için uçuş kesildi. Motoru yeniden başlatıp yeni bir uçuş açın.",
};
/** "vardi" aracin kendi tahminidir; gercekte uzaktaysa oyle yazilir. */
export const durumCumlesi = (durum: Kayit["durum"], farkM: number) =>
  durum === "vardi" && farkM > GUVEN_SINIRI_M ? "Araç rotanın sonuna vardığını sandı ama varmadı." : DURUM_CUMLESI[durum];

/** Hukum cumlesindeki metre yukari yuvarlanir: kusurat kesinlik izlenimi verir, asagi yuvarlamak ise hatayi saklar. */
const enCok = (m: number) => `${tam.format(Math.ceil(m - 1e-9))} m`;

export function hukumCumlesi(d: Durum): { cumle: string; eylem: string } {
  if (d.hukum === "yok")
    return { cumle: "Konum bilinmiyor.", eylem: "Aracı durdurun ya da gözle uçurun. Haritadaki noktaya güvenmeyin." };
  if (d.hukum === "dikkat")
    return {
      cumle: `Konum ${enCok(d.yaricap)} kadar yanılabilir.`,
      eylem: "Yavaşlayın. Engellerden en az bu kadar uzak durun.",
    };
  return {
    cumle: `Konum ${enCok(d.yaricap)} içinde.`,
    eylem:
      d.kaynak === "harita"
        ? "Göreve devam edebilirsiniz."
        : "Göreve devam edebilirsiniz. Son kare haritayla eşleşmedi, konum hareketten hesaplanıyor.",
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

/** Hukumle celismeyen baslik: konum guvenilirken "neden emin degil" denmez. */
export type NedenHali = "haritasiz" | "uyustu" | "oturmadi" | "eslesmedi" | "emin_degil";
export function nedenHali(a: Pick<Adim, "sinir" | "std">, haritasiz = false): NedenHali {
  if (haritasiz) return "haritasiz";
  const guvenilir = durumHesapla(a).hukum === "guvenilir";
  if (kareEslesti(a)) return guvenilir ? "uyustu" : "oturmadi";
  return guvenilir ? "eslesmedi" : "emin_degil";
}

/** Olasiligi en yuksek nedeni verir; hicbiri belirgin degilse null (arayuz "tek neden belirgin degil" der). */
export function baskinNeden(n: Adim["nedenler"], enAz = 0.4): Neden | null {
  let en: Neden | null = null;
  for (const [ad, p] of Object.entries(n) as [Neden, number][]) if (p >= enAz && (en === null || p > (n[en] ?? 0))) en = ad;
  return en;
}
