"""Gercek drone kareleriyle haritasiz geri donus -> results/faz24_donus.json (olcutler: ADR 0026)

python scripts/faz24_donus.py kos --kume kesif|olcum | ozet
Bir serit gidis, 30 m yandaki ters yonlu serit donus sayilir. Harita ve GPS kullanilmaz; GPS yalniz hatayi olcer.
"""

import argparse
import json
import math
import time

import numpy as np

import faz19_gercek_drone as gd
from gercek_drone import KESIF, ucuslar
from goruntu_hareket import cift_esle, ozellik_cikar
from guven_ortak import KOK
from yitik import eslestir
from yitik.donus import AZ, DonusIzi
from yitik.hareket import SAGLAM_IC, GoruntuHareketi, hareket_olc
from yitik.kamera import Poz

ARA, SONUC = KOK / "veri/sonuc/donus", KOK / "results/faz24_donus.json"
SERIT_KARE, YON_DERECE, EV_M = 8, 25.0, 25.0
EVE_VARDI_M = 60.0  # donus seridi baslangicin yanindan gecmiyorsa yarim kalmistir, sayilmaz
KESINTI_BAS, KESINTI_KARE = 3, 10  # donuste goruntunun gelmedigi kareler: yaklasik 180 m


def seritler(gercek: np.ndarray) -> list[tuple[int, int]]:
    """Ayni yone giden ardisik kareler [ilk, son]; en az SERIT_KARE kare."""
    d = np.diff(gercek, axis=0)
    yon, cikti, bas = np.arctan2(d[:, 0], d[:, 1]), [], 0
    for i in range(1, len(yon) + 1):
        ayni = i < len(yon) and abs(math.remainder(yon[i] - yon[bas], 2 * math.pi)) <= math.radians(YON_DERECE)
        if not ayni:
            if i - bas + 1 >= SERIT_KARE:
                cikti.append((bas, i))
            bas = i
    return cikti


def donusler(gercek: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Ard arda iki serit: ikincisi ters yone gider ve birincinin 15-45 m yanindan gecer."""
    cikti, s = [], seritler(gercek)
    for (a, b), (c, d) in zip(s[:-1], s[1:], strict=True):
        u, v = gercek[b] - gercek[a], gercek[d] - gercek[c]
        yan = [np.hypot(*(gercek[a : b + 1] - gercek[i]).T).min() for i in range(c, d + 1)]
        if u @ v < -0.9 * np.hypot(*u) * np.hypot(*v) and 15 <= np.median(yan) <= 45 and c - b <= 6:
            son = c + int(np.argmin(np.hypot(*(gercek[c : d + 1] - gercek[a]).T)))  # eve en yakin gecilen kare
            if son - c >= SERIT_KARE and np.hypot(*(gercek[son] - gercek[a])) <= EVE_VARDI_M:
                cikti.append((a, b, c, son))
    return cikti


def adimlar(an: list[float], poz: list[Poz], kamera, esle, serit: tuple[int, int, int, int], bos: range) -> dict:
    """Seridin her karesi icin (yol, std); bos karelerde goruntu yoktur ve son hiz surdurulur."""
    g, cikti = GoruntuHareketi(kamera, esle, en_az_ic=SAGLAM_IC), {}
    for i in range(serit[0], serit[3] + 1):
        q = g.ilerle(None if i in bos else i, poz[i], an[i] - an[i - 1] if i > serit[0] else None)
        cikti[i] = (q.artim, q.std_m)
    return cikti


def uc(x: dict, poz: list[Poz], esle, kamera, serit: tuple[int, int, int, int], kesinti: bool) -> dict:
    a, b, c, d = serit
    bos = range(c + KESINTI_BAS, c + KESINTI_BAS + KESINTI_KARE) if kesinti else range(0)
    yol_adim = adimlar(x["an"], poz, kamera, esle, serit, bos)
    iz, yalniz = DonusIzi(x["gercek"][a]), x["gercek"][a].copy()
    satir, alinan, yanlis = [], 0, 0
    for i in range(a, d + 1):
        if i > a:
            iz.ilerle(*yol_adim[i])
            yalniz = yalniz + yol_adim[i][0]
        if i <= b:
            iz.birak(i)
            continue
        bu_kare = 0
        for q in iz.yakin() if i not in bos else ():
            j = iz.kareler[q]
            h = hareket_olc(kamera, *esle(j, i), poz[j], poz[i])
            if h is not None and iz.duzelt(q, h):
                alinan += 1
                bu_kare += 1
                yanlis += bool(np.hypot(*(h.artim - (x["gercek"][i] - x["gercek"][j]))) > EV_M)
                if bu_kare == AZ:
                    break
        hata = [round(float(np.hypot(*(p - x["gercek"][i]))), 2) for p in (iz.konum, yalniz)]
        satir.append([i, *hata, round(iz.std_m, 2)])
    yol = float(np.hypot(*np.diff(x["gercek"][a : d + 1], axis=0).T).sum())
    return {"serit": serit, "yol_m": round(yol), "satirlar": satir, "alinan": alinan, "yanlis": yanlis}


def kos(kume: str) -> None:
    e = eslestir.AlikedLightGlue()
    for ad, u in ucuslar().items():
        hedef = ARA / f"{ad}.json"
        if (ad in KESIF) != (kume == "kesif") or hedef.exists():
            continue
        bas, kareler, bellek, eslesme = time.time(), gd.olculenler(ad, u), {}, {}
        x = {"gercek": np.array([[t["e"], t["n"]] for t in kareler]), "an": [k["t"] for k in u]}
        poz = [Poz(0, 0, t["ucus_h"], t["ucus_yaw"], t["olc_pitch"], t["olc_roll"]) for t in kareler]
        kamera = gd.kamera(gd.kare_oku(u[0]), kareler[0]["odak_px"])

        def oz(i, kareler=kareler, kamera=kamera, bellek=bellek, poz=poz):
            if i not in bellek:
                bellek[i] = ozellik_cikar(e, kamera, gd.kare_oku({"ad": kareler[i]["dosya"]}), poz[i])
            return bellek[i]

        def esle(i, j, kamera=kamera, eslesme=eslesme, oz=oz):
            if (i, j) not in eslesme:
                eslesme[i, j] = np.split(cift_esle(e, kamera, oz(i), oz(j)).astype(float), 2, 1)
            return eslesme[i, j]

        r = {k: [uc(x, poz, esle, kamera, s, k == "kesinti") for s in donusler(x["gercek"])]
             for k in ("temiz", "kesinti")}  # fmt: skip
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(json.dumps(r, default=int), encoding="utf8")
        for k, v in r.items():
            for q in v:
                print(ad, k, q["serit"], q["yol_m"], "m, evde hata", q["satirlar"][-1][1], "yalniz hareket",
                      q["satirlar"][-1][2], "duzeltme", q["alinan"], "yanlis", q["yanlis"], flush=True)  # fmt: skip
        print(ad, round(time.time() - bas), "sn", flush=True)


def topla(adlar: list[str], kosul: str) -> dict:
    """Her donus bir sayi: eve varildiginda hata; oranlar once ucus icinde, sonra ucuslar arasinda ortalanir."""
    u = {ad: json.loads((ARA / f"{ad}.json").read_text(encoding="utf8"))[kosul] for ad in adlar}
    son = {ad: np.array([q["satirlar"][-1][1:3] for q in r]) for ad, r in u.items() if r}
    hepsi = np.concatenate(list(son.values()))
    alinan, yanlis = (sum(q[a] for r in u.values() for q in r) for a in ("alinan", "yanlis"))
    rng = np.random.default_rng(0)
    cekim = [np.mean([(v[rng.integers(0, len(v), len(v)), 0] <= EV_M).mean() for v in son.values()])
             for _ in range(2000)]  # fmt: skip
    iz, hareket = ({
        "evde": float(np.mean([(v[:, k] <= EV_M).mean() for v in son.values()])),
        "hata_ortanca_m": float(np.median(hepsi[:, k])), "hata_p90_m": float(np.percentile(hepsi[:, k], 90)),
        "hata_en_buyuk_m": float(hepsi[:, k].max()),
    } for k in (0, 1))  # fmt: skip
    iz |= {"evde_alt": float(np.percentile(cekim, 2.5)), "evde_ust": float(np.percentile(cekim, 97.5))}
    yol = float(np.median([q["yol_m"] for r in u.values() for q in r]))
    return {"ucus": len(son), "donus": len(hepsi), "yol_ortanca_m": yol,
            "iz": iz, "yalniz_hareket": hareket, "duzeltme": alinan, "yanlis_duzeltme": yanlis / max(1, alinan),
            "ucuslar": {ad: v.tolist() for ad, v in son.items()}}  # fmt: skip


def ozet() -> None:
    adlar = [p.stem for p in sorted(ARA.glob("*.json"))]
    c = {k: {s: topla(x, s) for s in ("temiz", "kesinti")} for k in ("kesif", "olcum")
         if (x := [a for a in adlar if (a in KESIF) == (k == "kesif")])}  # fmt: skip
    t, k = c["olcum"]["temiz"], c["olcum"]["kesinti"]
    c["olcut"] = {
        "temiz": t["iz"]["evde"] >= 0.9, "kesinti": k["iz"]["evde"] >= 0.8,
        "yarar": k["iz"]["hata_ortanca_m"] <= 0.5 * k["yalniz_hareket"]["hata_ortanca_m"],
        "yanlis_duzeltme": max(t["yanlis_duzeltme"], k["yanlis_duzeltme"]) <= 0.01,
    }  # fmt: skip
    SONUC.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(c["olcut"])
    for k in ("kesif", "olcum"):
        for s, t in c[k].items():
            print(k, s, {a: b for a, b in t.items() if a != "ucuslar"})


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("kos", "ozet"))
    a.add_argument("--kume", choices=("kesif", "olcum"), default="kesif")
    a = a.parse_args()
    kos(a.kume) if a.is_ == "kos" else ozet()
