import { describe, expect, it } from "vitest";
import { gorunenAlan, olcekUzunlugu, sinirla, svgNokta } from "@/lib/harita";
import { baskinNeden, durumHesapla, hukumCumlesi } from "@/lib/hukum";

describe("hüküm", () => {
  it("harita sınırı küçükse güvenilir der ve o sınırı gösterir", () => {
    const d = durumHesapla({ sinir: 14, std: 30 });
    expect(d).toEqual({ hukum: "guvenilir", yaricap: 14, kaynak: "harita" });
    expect(hukumCumlesi(d).cumle).toBe("Konum 14 m içinde.");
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

describe("neden", () => {
  it("belirgin neden yoksa null verir", () => {
    expect(baskinNeden({ dokusuz: 0.3, goruntu_bozuk: 0.3 })).toBeNull();
    expect(baskinNeden({ dokusuz: 0.42, harita_degismis: 0.55 })).toBe("harita_degismis");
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
  it("ölçek çubuğu yuvarlak sayıdır", () => {
    expect([130, 60, 25, 10].map(olcekUzunlugu)).toEqual([100, 50, 20, 10]);
  });
});
