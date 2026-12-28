"""Rapor metinlerindeki sayilari results/ altindaki JSON'larla karsilastirir ya da oradan yeniden yazar.

Metinde sayidan hemen sonra gorunmez bir kaynak notu durur:
    %84,6<!--=faz2_referans.json#kapi/oran*100-->
Kullanim: python scripts/rapor_sayilari.py [--yaz]
"""

import argparse
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
KALIP = re.compile(r"(?P<sayi>-?\d+(?:[.,]\d+)?)(?P<ek>%?)<!--=(?P<dosya>[\w.-]+)#(?P<yol>[^*>]+?)(?P<yuz>\*100)?-->")
NOT = re.compile(r"<!--.*?-->", re.S)
ONDALIK = re.compile(r"(?<![\w.,])-?\d+[.,]\d+(?![\w.,]*\d)")


def raporlar(kok: Path = KOK) -> list[Path]:
    return [
        p for p in (kok / "README.md", kok / "README.en.md", *sorted((kok / "docs/rapor").glob("*.md"))) if p.exists()
    ]


def deger_bul(kok: Path, dosya: str, yol: str) -> float:
    d = json.loads((kok / "results" / dosya).read_text(encoding="utf8"))
    parcalar = yol.split("/")
    while parcalar:
        if isinstance(d, list):
            d = d[int(parcalar.pop(0))]
            continue
        # Bazi anahtarlarin icinde "/" var ("degismis/eski"): var olan en uzun anahtar secilir
        n = next((n for n in range(len(parcalar), 0, -1) if "/".join(parcalar[:n]) in d), None)
        if n is None:
            raise KeyError(f"{dosya}#{yol}: {parcalar[0]}")
        d = d["/".join(parcalar[:n])]
        parcalar = parcalar[n:]
    return float(d)


def bicimle(deger: float, ornek: str) -> str:
    """Degeri metindeki sayinin basamak sayisi ve ondalik isaretiyle yazar."""
    m = re.search(r"[.,](\d+)$", ornek)
    s = f"{deger:.{len(m.group(1)) if m else 0}f}"
    return s.replace(".", ",") if "," in ornek else s


def yeniden_yaz(metin: str, kok: Path = KOK) -> tuple[str, list[str]]:
    """Kaynakli sayilari gunceller; uyusmayanlarin listesini de verir."""
    farklar = []

    def degistir(m: re.Match) -> str:
        yeni = bicimle(deger_bul(kok, m["dosya"], m["yol"]) * (100 if m["yuz"] else 1), m["sayi"])
        if yeni != m["sayi"]:
            farklar.append(f"{m['dosya']}#{m['yol']}: metinde {m['sayi']}, dosyada {yeni}")
        return yeni + m[0][len(m["sayi"]) :]

    return KALIP.sub(degistir, metin), farklar


def kaynaksiz(metin: str) -> list[str]:
    """Tablo satirlarinda kaynak notu tasimayan ondalikli sayilar."""
    bulunan = []
    for satir in metin.splitlines():
        if satir.startswith("|"):
            bulunan += [f"{s}: {satir[:80]}" for s in ONDALIK.findall(NOT.sub("", KALIP.sub("", satir)))]
    return bulunan


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--yaz", action="store_true", help="sayilari dosyalardan yeniden yaz")
    yaz, hata = a.parse_args().yaz, 0
    for p in raporlar():
        metin = p.read_text(encoding="utf8")
        yeni, farklar = yeniden_yaz(metin)
        if yaz and yeni != metin:
            p.write_text(yeni, encoding="utf8", newline="\n")
        for f in ([] if yaz else farklar) + [f"kaynak yok {k}" for k in kaynaksiz(metin)]:
            print(p.relative_to(KOK), f)
            hata = 1
    return hata


if __name__ == "__main__":
    sys.exit(main())
