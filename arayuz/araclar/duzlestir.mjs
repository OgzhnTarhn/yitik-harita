// Windows'ta derlenen durgun cikti `__next.sayfa/__PAGE__.txt` yazar, tarayici ise `__next.sayfa.__PAGE__.txt` ister.
// Derlemeden sonra dosyalar istenen ada tasinir; Linux'ta yapilacak is yoktur.
import { existsSync, readdirSync, renameSync, rmdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

/** Verilen klasordeki `__next.*` alt klasorlerini nokta ile birlestirilmis duz dosyalara cevirir; tasinan sayiyi verir. */
export function duzlestir(kok) {
  let tasinan = 0;
  for (const ad of readdirSync(kok)) {
    const yol = join(kok, ad);
    if (!statSync(yol).isDirectory() || ad === "_next") continue;
    tasinan += duzlestir(yol);
    if (!ad.startsWith("__next.")) continue;
    for (const alt of readdirSync(yol)) {
      const hedef = join(kok, `${ad}.${alt}`);
      if (existsSync(hedef)) throw new Error(`Hedef zaten var: ${hedef}`);
      renameSync(join(yol, alt), hedef);
      tasinan += 1;
    }
    rmdirSync(yol);
  }
  return tasinan;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const n = duzlestir("out");
  if (n) console.log(`${n} dosya duz ada tasindi`);
}
