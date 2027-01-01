import { describe, expect, it } from "vitest";
import { gorunenAlan, olcekUzunlugu, rotaGorunumu, sinirla, svgNokta } from "@/lib/harita";
import { baskinNeden, durumHesapla, hukumCumlesi, kalanYolMetre, nedenHali, sonGuvenilir } from "@/lib/hukum";

describe("hüküm", () => {
  it("harita sınırı küçükse güvenilir der ve o sınırı gösterir", () => {
    const d = durumHesapla({ sinir: 14, std: 3 });
    expect(d).toEqual({ hukum: "guvenilir", yaricap: 14, kaynak: "harita" });
    expect(hukumCumlesi(d).cumle).toBe("Konum 14 m içinde.");
  });
  it("tek karenin sınırı filtrenin belirsizliğinden küçükse büyük olanı gösterir", () => {
    expect(durumHesapla({ sinir: 1.2, std: 2.6 })).toEqual({ hukum: "guvenilir", yaricap: 5.2, kaynak: "harita" });
    expect(durumHesapla({ sinir: 14, std: 30 }).hukum).toBe("yok");
  });
  it("cümledeki metre yukarı yuvarlanır", () => {
    expect(hukumCumlesi(durumHesapla({ sinir: 1.2, std: 2.6 })).cumle).toBe("Konum 6 m içinde.");
  });
  it("harita sınırı büyükse yürütülen hesaba döner, küçük sınır uydurmaz", () => {
    expect(durumHesapla({ sinir: 80, std: 15 })).toEqual({ hukum: "dikkat", yaricap: 30, kaynak: "yurutme" });
    expect(durumHesapla({ sinir: null, std: 4 }).hukum).toBe("guvenilir");
  });
  it("belirsizlik 50 m'yi aşınca konum yok der", () => {
    const d = durumHesapla({ sinir: null, std: 26 });
    expect(d.hukum).toBe("yok");
    expect(hukumCumlesi(d).cumle).not.toMatch(/\d/);
  });
});

describe("son doğrulanan nokta ve kalan yol", () => {
  const adim = (sinir: number | null, std: number, x: number) => ({ sinir, std, tahmin: [x, 0] as [number, number] });
  it("son güvenilir eşleşmeyi ve o günden beri gidilen yolu bulur", () => {
    const a = [adim(5, 3, 0), adim(5, 3, 20), adim(null, 5, 40), adim(5, 20, 60)];
    expect(sonGuvenilir(a, 1)).toEqual({ i: 1, kare: 0, yol: 0 });
    expect(sonGuvenilir(a, 3)).toEqual({ i: 1, kare: 2, yol: 40 });
    expect(sonGuvenilir([adim(null, 3, 0)], 0)).toBeNull();
  });
  it("kalan yol aşağı yuvarlanır", () => {
    expect([649, 50, 49, 0].map(kalanYolMetre)).toEqual([600, 50, 0, 0]);
  });
});

describe("neden", () => {
  it("belirgin neden yoksa null verir", () => {
    expect(baskinNeden({ dokusuz: 0.3, goruntu_bozuk: 0.3 })).toBeNull();
    expect(baskinNeden({ dokusuz: 0.42, harita_degismis: 0.55 })).toBe("harita_degismis");
  });
});

describe("neden başlığı hükümle çelişmez", () => {
  it("konum güvenilirken 'emin değil' demez", () => {
    expect(nedenHali({ sinir: 2, std: 2 })).toBe("uyustu");
    expect(nedenHali({ sinir: null, std: 4 })).toBe("eslesmedi");
    expect(nedenHali({ sinir: null, std: 20 })).toBe("emin_degil");
    expect(nedenHali({ sinir: 5, std: 20 })).toBe("oturmadi");
    expect(nedenHali({ sinir: null, std: 4 }, true)).toBe("haritasiz");
  });
});

describe("harita dönüşümü", () => {
  const s: [number, number, number, number] = [1000, 2000, 1400, 2200];
  it("kuzey yukarıda kalır", () => {
    expect(svgNokta(s, [1000, 2200])).toEqual([0, 0]);
    expect(svgNokta(s, [1100, 2050])).toEqual([100, 150]);
  });
  it("görünüm harita dışına çıkmaz", () => {
    expect(sinirla({ x: -50, y: 9999, olcek: 4 }, s, 2)).toEqual({ x: 50, y: 175, olcek: 4 });
    expect(sinirla({ x: 0, y: 0, olcek: 0.2 }, s, 2)).toEqual({ x: 200, y: 100, olcek: 1 });
    expect(gorunenAlan(s, 1, 1)).toEqual([400, 400]);
  });
  it("rota kenar payıyla kutuya sığar, rota yoksa bütün harita görünür", () => {
    const g = rotaGorunumu(s, [[1150, 2100], [1250, 2100]], 2);
    expect([g.x, g.y]).toEqual([200, 100]);
    expect(gorunenAlan(s, g.olcek, 2)[0]).toBeCloseTo(140);
    expect(rotaGorunumu(s, undefined, 2)).toEqual({ x: 200, y: 100, olcek: 1 });
  });
  it("ölçek çubuğu yuvarlak sayıdır", () => {
    expect([130, 60, 25, 10].map(olcekUzunlugu)).toEqual([100, 50, 20, 10]);
  });
});
