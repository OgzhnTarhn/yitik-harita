"""Yerlesim skor haritasi filtreye nasil verilmeli: kanit egrisi ve filtre secenekleri (gelistirme verisi, ADR 0023).

python scripts/faz17_filtre.py egri | dene [--tur tek] [--gorulen]
"""

import argparse
import dataclasses
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from yitik.kanit import KanitAyari, cevre, uygula

KOK = Path(__file__).resolve().parents[1]
SKOR, ARA = KOK / "veri/sonuc/skor", KOK / "veri/sonuc/teshis"
DOGRU_M, ISINMA, TOHUM = 25.0, 10, 3


def skor_oku(yol: Path) -> tuple[np.ndarray, float, float, float]:
    with np.load(yol) as z:
        return z["skor"], *z["yer"].tolist()


def ucus_listesi(tur: str, ekler=("",)) -> list[dict]:
    """Gelistirme ucuslari (benzetim); her birinin skor dosyasi yaninda."""
    liste = []
    for ek in ekler:
        for x in pickle.loads((ARA / f"kararlar{ek}.pkl").read_bytes()):
            yol = SKOR / f"benzetim{ek}/{x['bolge']}-{x['u']}__{tur}__eski.npz"
            if yol.exists():
                liste.append(x | {"skor": yol, "ad": f"{x['bolge']}-{x['u']}{ek}"})
    return liste


def gercek_listesi(tur: str, kume: str = "kesif", harita: str = "once_2017", saglam: bool = True) -> list[dict]:
    """Gercek ucuslar; aday ve p bugunku sistemin kaydindan (varsa) gelir."""
    import faz19_gercek_drone as g
    from guven_ortak import OLCEK_TURU, oku, paket_egit, tablo

    paket, liste = paket_egit(tablo(oku("tek_kare", "temiz", "aliked-lightglue")), None, OLCEK_TURU), []
    for yol in sorted((SKOR / kume).glob(f"*__{tur}__{harita}.npz")):
        ad = yol.stem.split("__")[0]
        kayit = json.loads((g.ARA / f"{ad}__tek__{harita}.json").read_text(encoding="utf8"))
        k = [paket.karar(s, t["olc_yaw"], t["olc_h"])
             for t, s in zip(kayit["kareler"], kayit["sonuclar"]["eski"], strict=True)]  # fmt: skip
        x = g.hareket_girdisi(ad, kayit["kareler"], saglam) | {
            "aday": [q["adaylar"] for q in k],
            "p": [q["olasiliklar"] for q in k],
        }
        liste.append(x | {"rol": "gercek", "grup": ad, "bolge": ad, "u": 0, "ad": ad, "skor": yol})
    return liste


def egri_verisi(x: dict) -> tuple[np.ndarray, np.ndarray]:
    """Her karede dogru yerin z degeri ve cevreden rastgele 40 yerin z degeri."""
    skor, x0, y0, hucre = skor_oku(x["skor"])
    rng, d, y = np.random.default_rng(x["u"]), [], []
    for s, g in zip(skor, x["gercek"], strict=True):
        uzak, aci = 200 * np.sqrt(rng.uniform()), rng.uniform(0, 2 * np.pi)
        z, a, b = cevre(s, x0, y0, hucre, g + uzak * np.array([np.sin(aci), np.cos(aci)]))
        if not len(z):
            continue
        i, j = round((b - g[1]) / hucre), round((g[0] - a) / hucre)
        d.append(z[i, j] if 0 <= i < z.shape[0] and 0 <= j < z.shape[1] else np.nan)
        y.append(rng.choice(z[np.isfinite(z)], 40))
    return np.array(d), np.array(y)


def ucus_kos(is_: tuple) -> dict:
    """Bir ucus, bir secenek: isinmadan sonraki her kare icin hata ve bildirilen std (tohumlar alt alta)."""
    x, secenek = is_
    nokta, harita, ek, adet = (*secenek, *({}, TOHUM)[len(secenek) - 2 :])
    from goruntu_hareket import TURLAR
    from yitik.filtre import Olcumler, ParcacikFiltresi

    skor, x0, y0, hucre = skor_oku(x["skor"]) if harita else (None, 0, 0, 0)
    satirlar, ayar = [], dataclasses.replace(TURLAR[2][1], **ek)
    for tohum in range(adet):
        f = ParcacikFiltresi(x["on"], 110.0, ayar, x["u"] + 100 * tohum)
        for i, p in enumerate(x["p"]):
            if i:
                f.ilerle(x["artim"][i], x["adim_std"][i] if "adim_std" in x else 0.0)
            if harita:
                uygula(f, skor[i], x0, y0, hucre, KanitAyari(*harita))
            if nokta and len(p):
                f.guncelle(Olcumler(x["aday"][i], p / max(1.0, p.sum() / 0.98), np.full(len(p), 5.0)))
            if i >= ISINMA:
                d = f.kestirim()
                satirlar.append((np.hypot(*(np.array([d.e, d.n]) - x["gercek"][i])), d.std_m))
    h, s = np.array(satirlar).T
    emin = 2 * s <= DOGRU_M
    return {"rol": x["rol"], "grup": x["grup"], "ad": x["ad"], "basari": float(np.mean(h <= DOGRU_M)),
            "emin": float(emin.mean()), "yanlis": float(np.mean(emin & (h > DOGRU_M))),
            "ortanca": float(np.median(h)), "hata": h, "std": s}  # fmt: skip


def dene(liste: list[dict], secenekler: dict, surec: int = 4) -> None:
    isler = [(x, s) for s in secenekler.values() for x in liste]
    with ProcessPoolExecutor(surec) as h:
        sonuc = list(h.map(ucus_kos, isler, chunksize=2))
    for n, ad in enumerate(secenekler):
        r, satir = sonuc[n * len(liste) : (n + 1) * len(liste)], [f"{ad:34s}"]
        for rol in ("kontrol", "degismis", "gercek"):
            gruplar: dict = {}
            for q in r:
                if q["rol"] == rol:
                    gruplar.setdefault(q["grup"], []).append([q["basari"], q["emin"], q["yanlis"], q["ortanca"]])
            if gruplar:
                v = np.mean([np.mean(g, 0) for g in gruplar.values()], 0)
                satir.append(
                    f"{rol[:4]} {100 * v[0]:5.1f} emin {100 * v[1]:5.1f} yan {100 * v[2]:4.1f} ort {v[3]:5.1f} |"
                )
        print(*satir, flush=True)


def egri(liste: list[dict]) -> None:
    with ProcessPoolExecutor(4) as h:
        veri = list(h.map(egri_verisi, liste))
    for rol in ("kontrol", "degismis", "gercek"):
        sec = [v for v, x in zip(veri, liste, strict=True) if x["rol"] == rol]
        if not sec:
            continue
        d, y = np.concatenate([v[0] for v in sec]), np.concatenate([v[1].ravel() for v in sec])
        d = d[np.isfinite(d)]
        print(rol, len(d), "dogru yer", np.percentile(d, [5, 25, 50, 75, 95]).round(2), end=" ")
        print("baska yer", np.percentile(y, [5, 50, 95, 99, 99.9]).round(2))
        k = np.array([-9, -1, 0, 1, 2, 3, 4, 5, 6, 9])
        pd, py = np.histogram(d, k)[0] / len(d), np.histogram(y, k)[0] / len(y)
        oran = np.log((pd + 1e-4) / (py + 1e-4))
        print("   z araligi", k.tolist(), "log oran", oran.round(1).tolist())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("egri", "dene"))
    a.add_argument("--tur", default="tek")
    a.add_argument("--yalniz", choices=("benzetim", "gercek"))
    a = a.parse_args()
    liste = [] if a.yalniz == "gercek" else ucus_listesi(a.tur)
    liste += [] if a.yalniz == "benzetim" else gercek_listesi(a.tur)
    if a.is_ == "egri":
        egri(liste)
    else:
        dene(liste, {
            "bugunku": (True, None),
            "yalniz harita 1,5/3/.02/1": (False, (1.5, 3.0, 0.02, 1.0)),
            "yalniz harita 1,5/3/.02/.5": (False, (1.5, 3.0, 0.02, 0.5)),
            "ikisi 1,5/3/.02/1": (True, (1.5, 3.0, 0.02, 1.0)),
            "ikisi 1,5/3/.02/.5": (True, (1.5, 3.0, 0.02, 0.5)),
        })  # fmt: skip
