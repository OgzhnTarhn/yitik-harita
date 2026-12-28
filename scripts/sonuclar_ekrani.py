"""Arayuzun Sonuclar ekranini sablondan uretir; sablondaki her sayi results/ altindaki bir dosyayi gosterir.

Metin icinde rapor_sayilari.py'nin notu, olcumlerde `dosya.json#yol` kullanilir. `aralik` alani {deger, alt, ust} okur.
Kullanim: python scripts/sonuclar_ekrani.py [cikti.json]
"""

import json
import sys
from pathlib import Path

from rapor_sayilari import KOK, NOT, deger_bul, yeniden_yaz

SABLON = KOK / "demo/sonuclar_sablon.json"


def olcum(o: dict, kok: Path = KOK) -> dict:
    """Kaynak yolunu degere cevirir; `aralik` dogruysa alt ve ust sinir da okunur."""
    dosya, yol = o["kaynak"].split("#")
    c = {k: v for k, v in o.items() if k not in ("kaynak", "aralik")}
    if o.get("aralik"):
        return c | {k: deger_bul(kok, dosya, f"{yol}/{k}") for k in ("deger", "alt", "ust")}
    return c | {"deger": deger_bul(kok, dosya, yol)}


def doldur(d, kok: Path = KOK):
    """Sablonu gezer: olcumleri okur, metindeki sayilari gunceller ve kaynak notlarini siler."""
    if isinstance(d, dict):
        return {k: [olcum(o, kok) for o in v] if k == "olcumler" else doldur(v, kok) for k, v in d.items()}
    if isinstance(d, list):
        return [doldur(v, kok) for v in d]
    return NOT.sub("", yeniden_yaz(d, kok)[0]) if isinstance(d, str) else d


def main():
    cikti = Path(sys.argv[1]) if len(sys.argv) > 1 else KOK / "arayuz/public/veri/sonuclar.json"
    cikti.parent.mkdir(parents=True, exist_ok=True)
    s = doldur(json.loads(SABLON.read_text(encoding="utf8")))
    cikti.write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
