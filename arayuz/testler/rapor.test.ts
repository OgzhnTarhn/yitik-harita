// Rapordaki sayilar: kayittan ayri bir yolla yeniden hesaplanip karsilastirilir.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { raporCsv, raporOzeti } from "@/lib/rapor";
import { oturmus, sesOlayi } from "@/lib/ses";
import type { Kayit } from "@/lib/turler";

const klasor = join(import.meta.dirname, "../../demo/paket/kayit");
const kayitlar = readdirSync(klasor).map((d) => JSON.parse(readFileSync(join(klasor, d), "utf8")) as Kayit);

describe("uçuş raporu", () => {
  it.each(kayitlar.map((k) => [k.id, k] as const))("%s: özet, CSV satırlarından yeniden hesaplanınca aynı", (_, k) => {
    const [baslik, ...satirlar] = raporCsv(k).trim().split("\r\n").map((s) => s.split(","));
    const sutun = (ad: string) => satirlar.map((s) => s[baslik!.indexOf(ad)]!);
    const r = raporOzeti(k)!;
    expect(satirlar.every((s) => s.length === baslik!.length)).toBe(true);
    expect(r.kare).toBe(satirlar.length);
    expect(r.eslesen).toBe(sutun("haritayla_eslesti").filter((v) => v === "1").length);
    for (const h of ["guvenilir", "dikkat", "yok"] as const) expect(r.hukumler[h]).toBe(sutun("hukum").filter((v) => v === h).length);
    const cember = sutun("hata_cemberi_m").map(Number);
    expect(r.enBuyuk.yaricap).toBeCloseTo(Math.max(...cember), 1);
    expect(cember[r.enBuyuk.kare - 1]).toBeCloseTo(r.enBuyuk.yaricap, 1);
    const fark = satirlar.map((s, i) => Math.hypot(
      Number(sutun("gercek_dogu_m")[i]) - Number(sutun("tahmin_dogu_m")[i]), Number(sutun("gercek_kuzey_m")[i]) - Number(sutun("tahmin_kuzey_m")[i])));
    expect(r.fark.enBuyuk).toBeCloseTo(Math.max(...fark), 1);
    expect(r.fark.son).toBeCloseTo(fark.at(-1)!, 1);
    expect(r.fark.cemberde).toBe(k.adimlar.filter((a) => Math.hypot(a.gercek[0] - a.tahmin[0], a.gercek[1] - a.tahmin[1])
      <= Math.max(a.sinir !== null && a.sinir <= 25 ? a.sinir : 0, 2 * a.std, 1)).length);
    expect(r.nedenler.reduce((t, n) => t + n.kare, 0)).toBe(r.kare - r.eslesen);
    expect(r.gps?.uyari ?? 0).toBe(sutun("gps_uyari").filter((v) => v === "1").length);
  });
  it("boş uçuşta rapor yok", () => expect(raporOzeti({ rota: [], adimlar: [] })).toBeNull());
});

describe("sesli uyarı", () => {
  const ucus = (std: number[], gps: boolean[] = []) =>
    std.map((s, i) => ({ sinir: null, std: s, gps: { konum: [0, 0] as [number, number], fark: 0, etkin: true, uyari: gps[i] ?? false } }));
  const sesler = (a: ReturnType<typeof ucus>) => a.map((_, i) => sesOlayi(a, i));
  it("tek karelik gidip gelmede susar", () => {
    expect(sesler(ucus([5, 20, 5, 20, 5, 20, 5])).every((s) => s === null)).toBe(true);
  });
  it("iki kare süren değişimde bir kez çalar", () => {
    expect(sesler(ucus([5, 5, 20, 20, 20, 5, 5, 5]))).toEqual([null, null, null, "kotulesti", null, null, "duzeldi", null]);
  });
  it("GPS uyuşmazlığı da haber verilir", () => {
    expect(sesler(ucus([5, 5, 5, 5], [false, false, true, true]))[3]).toBe("kotulesti");
  });
  it("oturmuş durum son çift karedir", () => expect(oturmus(["a", "a", "b", "c"], 3)).toBe("a"));
});
