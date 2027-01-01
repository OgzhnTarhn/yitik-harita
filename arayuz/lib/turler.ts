// Arayuzun okudugu verinin sozlesmesi. Ureten: scripts/arayuz_verisi.py ve scripts/demo_sunucu.py
export type Nokta = [number, number]; // harita metresi: [dogu, kuzey]

export type Neden = "harita_uyusmuyor" | "harita_degismis" | "dokusuz" | "goruntu_bozuk" | "yanlis_eslesme";

/** Uydu konumunun haritadan bulunan konumla karsilastirmasi; arac GPS'i kullanmaz (ADR 0018) */
export interface Gps {
  konum: Nokta;
  fark: number; // m
  uyari: boolean;
  etkin: boolean; // false: konum bu denetim icin fazla belirsiz
}

export interface Adim {
  no: number;
  /** Benzetimde bilinen gercek konum; gercek ucusta olmaz */
  gercek: Nokta;
  /** Filtrenin tahmini ve belirsizligi */
  tahmin: Nokta;
  std: number;
  /** Harita olmadan konumun kullanilabilir kalacagi yol (m) */
  kalanYol?: number | null;
  gps?: Gps | null;
  yon: number; // derece, kuzeyden saat yonunde
  /** Tek karenin haritayla bulunan konumu ve %80 hata siniri; bulunamadiysa null */
  konum: Nokta | null;
  sinir: number | null;
  olasilik: number;
  eslesme: number;
  neden: Neden | null;
  nedenler: Partial<Record<Neden, number>>;
  sureMs: number | null;
  kare: string | null; // goruntu yolu
}

export interface HaritaBilgisi {
  goruntu: string;
  sinir: [number, number, number, number]; // xmin, ymin, xmax, ymax
  tarih: string; // YYYY-AA-GG
  ad: string;
}

export interface Kayit {
  id: string;
  ad: string;
  aciklama: string;
  haritaId: string;
  durum: "vardi" | "sure_bitti" | "belirsizlikte_durdu" | "goruntu_alanindan_cikti" | "durduruldu" | "motor_koptu";
  rota: Nokta[];
  adimlar: Adim[];
}

export type OnarimDurumu = "bekliyor" | "onaylandi" | "reddedildi" | "geri_alindi";

export interface Onarim {
  id: string;
  alanHa: number;
  kose: [number, number, number, number]; // harita metresi
  kareSayisi: number;
  ucusTarihi: string;
  enKotuSinir: number; // bu alani yazan karelerin en buyuk hata siniri (m)
  uyum: number; // eski haritayla uyum, 0-1; dusukse degisim belirgin
  durum: OnarimDurumu;
  zaman: string | null; // son karar, ISO
}

export interface Paket {
  bolge: string;
  uyari: string;
  haritalar: Record<string, HaritaBilgisi>;
  onarimlar: Onarim[];
  kayitlar: { id: string; ad: string; aciklama: string; haritaId: string }[];
  atif: string[];
}

export type Hukum = "guvenilir" | "dikkat" | "yok";
