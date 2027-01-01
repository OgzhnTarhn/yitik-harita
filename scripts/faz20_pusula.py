"""Pusula hatasini harita eslesmelerinden duzeltmeyi olcer -> results/faz20_pusula.json (olcutler: ADR 0020)

Kayitli ucuslarda pusulanin sabit hatasi hem goruntuyu cevirmekte hem yol hesabinda kullanilir. Bir yerde harita
kesilir, arac duz devam eder; 500 metre sonraki konum hatasi karsilastirilir.

Kullanim: python scripts/faz20_pusula.py --kume gelistirme|olcum     Gelistirme kumesi yalniz ekrana yazar.
"""

import argparse
import json
import math
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from guven_ortak import KOK, oku
from tek_kare import tohum
from yitik import guven
from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi

SONUC = KOK / "results/faz20_pusula.json"
ADIM_M, YOL_M, KAYIP_ILK, TEKRAR = 20.0, 500.0, 10, 3
OLCEK_STD, YURUYUS_DER, ADIM_STD_M = 0.02, 0.35, 0.3
SABITLER = (0.0, 5.0, "ucusun")  # derece; "ucusun": kayittaki rastgele hata (std 4, en cok 8)
AYARLAR = {
    "bugunku": (FiltreAyari(), False),
    "yon_de": (FiltreAyari(yon_std=math.radians(4.0), pusula_std=math.radians(3.0)), True),
}


def sar(a):
    return np.arctan2(np.sin(a), np.cos(a))


def kayitlar(ek: str) -> list[dict]:
    """Kayitli guven kararlarina her adayin goruntuden cozulen yonunu ekler."""
    ham = {b["bolge"]: b for b in oku("ucus", "temiz", "aliked-lightglue" + ek)}
    liste = pickle.loads((KOK / f"veri/sonuc/teshis/kararlar{ek}.pkl").read_bytes())
    for x in liste:
        b = ham[x["bolge"]]
        ikili = [(q, s) for q, s in zip(b["kareler"], b["sonuclar"]["eski"], strict=True) if q["ucus"] == x["u"]]
        x["yaw"] = np.array([q["yaw"] for q, _ in ikili])
        x["olc_yaw"] = np.array([q["olc_yaw"] for q, _ in ikili])
        x["aday_yaw"] = []
        for (q, s), a in zip(ikili, x["aday"], strict=True):
            _, _, sira = guven.aday_ozellikleri(s, q["olc_yaw"], q["olc_h"])
            x["aday_yaw"].append(np.array([s["adaylar"][i]["konum"]["yaw"] for i in sira]))
            assert len(sira) == len(a)
        x["ek"] = ek
    return liste


def dondur(a: np.ndarray, aci: np.ndarray) -> np.ndarray:
    """Vektorleri saat yonunde `aci` kadar cevirir (yon acisi buyur)."""
    c, s = np.cos(aci), np.sin(aci)
    return np.stack([c * a[:, 0] + s * a[:, 1], -s * a[:, 0] + c * a[:, 1]], 1)


def bir_ucus(x: dict) -> list[dict]:
    gercek, n, liste = x["gercek"], len(x["gercek"]), []
    kendi = float(np.median(sar(x["olc_yaw"] - x["yaw"])))
    for t in range(TEKRAR):
        rng = np.random.default_rng(tohum("pusula", x["ek"], x["bolge"], x["u"], t))
        olcek, yuruyus = 1 + rng.normal(0, OLCEK_STD), np.cumsum(np.radians(rng.normal(0, YURUYUS_DER, n + 25)))
        kayip, gurultu = int(rng.integers(KAYIP_ILK, n)), rng.normal(0, ADIM_STD_M, (n + 25, 2))
        bas = gercek[0] + rng.normal(0, 5.0, 2)
        for sabit in SABITLER:
            c = kendi if sabit == "ucusun" else math.radians(sabit)
            # Pusula c kadar buyuk okursa yol hesabi saat yonunde c kadar doner
            artim = olcek * dondur(np.diff(gercek, axis=0), c + yuruyus[1:n]) + gurultu[1:n]
            son = gercek[kayip] - gercek[kayip - 1]
            birim = son / np.hypot(*son) * ADIM_M
            devam = np.tile(birim, (round(YOL_M / ADIM_M), 1))
            k = slice(n, n + len(devam))
            devam_olc = olcek * dondur(devam, c + yuruyus[k]) + gurultu[k]
            satir = {"grup": x["grup"], "sabit": str(sabit), "derece": math.degrees(c)}
            for ad, (ayar, duzelt) in AYARLAR.items():
                f = ParcacikFiltresi(bas, 10.0, ayar, x["u"] + 100 * t)
                ucus = []
                for i in range(kayip + 1):
                    if i:
                        f.ilerle(artim[i - 1])
                    p = x["p"][i]
                    if len(p):
                        # Kayittaki kare kendi pusula hatasiyla islendi; fark burada denenen hataya tasinir.
                        # Yol hesabi da goruntu de ayni yonu kullanir: yuruyen hata ikisinde de vardir.
                        y = x["olc_yaw"][i] - kendi + c + yuruyus[i]
                        fark = sar(y - x["aday_yaw"][i]) if duzelt else None
                        f.guncelle(Olcumler(x["aday"][i], p / max(1.0, p.sum() / 0.98), np.full(len(p), 5.0), fark))
                    d = f.kestirim()
                    ucus.append(math.hypot(d.e - gercek[i][0], d.n - gercek[i][1]))
                kalan = f.kalan_yol(math.atan2(birim[0], birim[1]), std_siniri_m=25.0)
                h0 = np.array([d.e, d.n]) - gercek[kayip]
                for a in devam_olc:
                    f.ilerle(a)
                d = f.kestirim()
                h = np.array([d.e, d.n]) - gercek[kayip] - devam.sum(0)
                if not duzelt:  # yol hesabi son konuma oldugu gibi eklenirse
                    ham = devam_olc.sum(0) - devam.sum(0)
                    satir["duzeltmesiz"] = {"sapma": float(np.hypot(*(h0 + ham))), "ek_sapma": float(np.hypot(*ham))}
                w = f._agirlik()
                satir[ad] = {
                    "ucus_ort": float(np.median(ucus[5:])), "ucus_basari": float(np.mean(np.array(ucus[5:]) <= 25)),
                    "sapma": float(np.hypot(*h)), "ek_sapma": float(np.hypot(*(h - h0))), "std": d.std_m,
                    "yon_hatasi": abs(math.degrees(float(w @ f.yon) - c - yuruyus[k.stop - 1])), "kalan": kalan,
                }  # fmt: skip
            liste.append(satir)
    return liste


def yer_ortancasi(satirlar: list[dict], ad: str, alan: str) -> float:
    gruplar = sorted({s["grup"] for s in satirlar})
    return float(np.mean([np.median([s[ad][alan] for s in satirlar if s["grup"] == g]) for g in gruplar]))


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--kume", choices=("gelistirme", "olcum"), required=True)
    a = a.parse_args()
    kay = [x for e in (("",) if a.kume == "gelistirme" else ("_yeni", "_yeni2")) for x in kayitlar(e)]
    fark = np.array([
        math.degrees(sar(q[p.argmax()] - y))
        for x in kay for q, p, y in zip(x["aday_yaw"], x["p"], x["yaw"], strict=True) if len(p) and p.max() > 0.8
    ])  # fmt: skip
    with ProcessPoolExecutor(8) as h:
        satirlar = [q for r in h.map(bir_ucus, kay, chunksize=4) for q in r]
    sonuc = {
        "ucus": len(kay), "yer": len({x["grup"] for x in kay}), "deneme": len(satirlar) // len(SABITLER),
        "goruntu_yonu_hatasi_derece": round(float(np.sqrt(np.mean(np.clip(fark, -5, 5) ** 2))), 2), "sabit": {},
    }  # fmt: skip
    for sabit in SABITLER:
        k = [q for q in satirlar if q["sabit"] == str(sabit)]
        sonuc["sabit"][str(sabit)] = {
            ad: {b: round(yer_ortancasi(k, ad, b), 2) for b in k[0][ad]} for ad in ("duzeltmesiz", *AYARLAR)
        }
    b, c = (sonuc["sabit"][x] for x in ("5.0", "0.0"))
    oran = {
        "filtre_duzeltmesiz": b["bugunku"]["ek_sapma"] / b["duzeltmesiz"]["ek_sapma"],
        "yon_bugunku": b["yon_de"]["ek_sapma"] / b["bugunku"]["ek_sapma"],
        "yon_bugunku_hatasiz": c["yon_de"]["ek_sapma"] / c["bugunku"]["ek_sapma"],
    }
    sonuc["oran"] = {k: round(v, 3) for k, v in oran.items()}
    sonuc["filtre_gecti"] = oran["filtre_duzeltmesiz"] <= 0.5
    sonuc["yon_girer"] = oran["yon_bugunku"] <= 0.75 and oran["yon_bugunku_hatasiz"] <= 1.05
    print(json.dumps(sonuc, indent=1, ensure_ascii=False))
    if a.kume == "olcum":
        eski = json.loads(SONUC.read_text(encoding="utf8")) if SONUC.exists() else {}
        SONUC.write_text(json.dumps(eski | {"pusula": sonuc}, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
