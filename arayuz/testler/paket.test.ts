// Demo paketindeki kayitli ucuslar: ekranda yazan cember gercekten tutuyor mu?
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { durumHesapla } from "@/lib/hukum";
import type { Kayit } from "@/lib/turler";

const klasor = join(import.meta.dirname, "../../demo/paket/kayit");
const kayitlar = readdirSync(klasor).map((d) => JSON.parse(readFileSync(join(klasor, d), "utf8")) as Kayit);

describe("kayıtlı uçuşlar", () => {
  it.each(kayitlar.map((k) => [k.ad, k] as const))("%s: gerçek konum en az 10 karenin 8'inde çemberin içinde", (_, k) => {
    const icinde = k.adimlar.filter((a) => Math.hypot(a.gercek[0] - a.tahmin[0], a.gercek[1] - a.tahmin[1]) <= durumHesapla(a).yaricap);
    expect(icinde.length / k.adimlar.length).toBeGreaterThanOrEqual(0.8);
  });
});
