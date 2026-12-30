import { mkdirSync, mkdtempSync, readdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { duzlestir } from "../araclar/duzlestir.mjs";

describe("durgun çıktı adları", () => {
  it("iç içe klasörü tarayıcının istediği düz ada çevirir, ikinci çalıştırmada bir şey yapmaz", () => {
    const kok = mkdtempSync(join(tmpdir(), "yitik-"));
    mkdirSync(join(kok, "kayit/__next.kayit"), { recursive: true });
    writeFileSync(join(kok, "kayit/__next.kayit/__PAGE__.txt"), "x");
    expect(duzlestir(kok)).toBe(1);
    expect(readdirSync(join(kok, "kayit"))).toEqual(["__next.kayit.__PAGE__.txt"]);
    expect(duzlestir(kok)).toBe(0);
  });
});
