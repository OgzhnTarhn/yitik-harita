"""Yerlesimli aramanin ayarlarini gelistirme verisinde dener -> veri/sonuc/teshis/arama17_<i>.json (kabul olcumu degil).

Kullanim: olc --dilim i/n | ozet
"""

import argparse
import json
import time

import numpy as np

import tek_kare
from guven_ortak import oku
from yitik import aday, izgara, yerlesim
from yitik.konumla import KareKonumlayici, Olcum

ARA = tek_kare.KOK / "veri/sonuc/teshis"
KATMANLAR, YAKIN_M, KLAR = (8, 9, 10, 11), 60.0, (1, 3, 5, 10)


def isabet(bulunan, g):
    """Dogru yer ilk k adayda mi; ilk adayin uzakligi da yazilir."""
    yakin = [bool(np.abs(a[0] - g).max() <= YAKIN_M) for a in bulunan]
    return [any(yakin[:k]) for k in KLAR]


def sorgular(kareler, drone, dizin):
    motor = KareKonumlayici(tek_kare.KAMERA, None, dizin)
    parca, maske = [], []
    for t in kareler:
        kare, _ = tek_kare.kare_yap(t, drone, "temiz")
        o = Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], np.zeros(2))
        aci = dict(yaw=o.yaw, pitch=o.pitch, roll=o.roll, h=o.h)
        for cikti, g in ((parca, kare), (maske, np.full_like(kare, 255))):
            kuzey, _ = aday.kuzeye_cevir(g, tek_kare.KAMERA, **aci, gsd=motor.gsd, kenar_m=160.0)
            cikti.append(motor._tanim_parcasi(g, kuzey, o, 160.0))
    return parca, [yerlesim.hucre_maskesi(m[..., 0] > 127) for m in maske]


def olc(dilim):
    i, n = map(int, dilim.split("/"))
    secilen, gorulen = [], set()
    for b in sorted(oku("tek_kare", "temiz", "aliked-lightglue"), key=lambda b: b["bolge"]):
        if "eski" in b["sonuclar"] and (b["rol"], b["grup"]) not in gorulen:
            gorulen.add((b["rol"], b["grup"]))
            secilen.append(b)
    d, cikti = aday.DinoTanimlayici(), []
    for b in secilen[i::n]:
        bas, klasor = time.time(), tek_kare.VERI / b["bolge"]
        dizin = aday.HaritaDizini.yukle(klasor / "dizin_eski.npz", izgara.oku(klasor / "harita_eski.tif"), d)
        kareler, sonuc = b["kareler"][::3], {}
        parca, maske = sorgular(kareler, izgara.oku(klasor / "drone.tif"), dizin)
        gercek = [np.array(s["gercek"]) for s in b["sonuclar"]["eski"][::3]]
        on = [g + [t["on_de"], t["on_dn"]] for g, t in zip(gercek, kareler, strict=True)]
        ozet = d.tanimla(parca)
        sonuc["ozet"] = [isabet(dizin.ara(q, o, 300.0, 10), g) for q, o, g in zip(ozet, on, gercek, strict=True)]
        ham = yerlesim.harita_hucreleri(dizin.raster, d, katmanlar=KATMANLAR)
        sorgu = yerlesim.hucrele(d, parca, KATMANLAR)
        for kat, h, q in zip(KATMANLAR, ham, sorgu, strict=True):
            dolu = h.tanim[h.maske]
            orta = dolu.mean(0)
            _, _, V = np.linalg.svd((dolu - orta)[:: max(1, len(dolu) // 4000)], full_matrices=False)
            for ad, izd in {"ham": None, "ortali": 384, "pca64": 64, "pca128": 128}.items():
                don = (lambda x: x) if izd is None else (lambda x, B=V[:izd].T: (x - orta) @ B)  # noqa: B023
                y = yerlesim.HucreHaritasi(yerlesim.l2(don(h.tanim)), h.maske, h.x0, h.y0, h.hucre_m)
                q_d, satir = yerlesim.l2(don(q)), []
                for qq, mm, o, g in zip(q_d, maske, on, gercek, strict=True):
                    satir.append(isabet(yerlesim.tepeler(*yerlesim.skor_haritasi(y, qq, mm), o, 300.0, 10), g))
                sonuc[f"k{kat}-{ad}"] = satir
        cikti.append([[b["rol"], b["grup"]], sonuc])
        (ARA / f"arama17_{i}.json").write_text(json.dumps(cikti), encoding="utf8")
        print(b["bolge"], round(time.time() - bas, 1), "sn", flush=True)


def ozet():
    gruplar = [x for yol in sorted(ARA.glob("arama17_*.json")) for x in json.loads(yol.read_text(encoding="utf8"))]
    print("yer", len(gruplar), "k", KLAR)
    for ad in gruplar[0][1]:
        satir = [ad.ljust(12)]
        for rol in ("kontrol", "degismis"):
            o = np.mean([np.mean(s[ad], axis=0) for (r, _), s in gruplar if r == rol], axis=0)
            satir.append(rol + " " + " ".join(f"{100 * v:5.1f}" for v in o))
        print("  ".join(satir))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("komut", choices=("olc", "ozet"))
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    olc(a.dilim) if a.komut == "olc" else ozet()
