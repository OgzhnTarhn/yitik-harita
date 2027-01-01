"""Yerlesimli aramanin gercek karelerde nerede tepe verdigine bakar (yalniz kesif ucuslari, kabul olcumu degil).

python scripts/faz19_kesif.py --tur tek|genis8 --harita once_2017
"""

import argparse
import time

import numpy as np

from faz19_gercek_drone import ARA, KESIF, GenisGorus, harita_oku, kamera, kare_gecisi, kare_oku, olculenler, ucuslar
from yitik import aday, yerlesim

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--tur", default="tek")
    a.add_argument("--harita", default="once_2017")
    a.add_argument("--adim", type=int, default=4)
    a = a.parse_args()
    d = aday.DinoTanimlayici()
    for ad in KESIF:
        bas, u = time.time(), ucuslar()[ad]
        kareler = olculenler(ad, u)
        r = harita_oku(a.harita, u)
        if r.maske.mean() < 0.5:
            continue
        yeni, eski = yerlesim.YerlesimDizini(r, d), aday.HaritaDizini(r, d)
        with np.load(ARA / f"hareket_{ad}.npz") as z:
            cift = {x: z[x] for x in z.files}
        kam = kamera(kare_oku({"ad": kareler[0]["dosya"]}), kareler[0]["odak_px"])
        g = None if a.tur == "tek" else GenisGorus(kam, int(a.tur.removeprefix("genis")), 61.0)
        k_ic, sonuc = g.kamera if g else kam, {"yeni": [], "eski": []}
        for t in kareler:
            kare = kare_oku({"ad": t["dosya"]})
            if g:
                m = cift.get(f"{t['no'] - 1}_{t['no']}")
                kare = g.ekle(kare, None if m is None else kare_gecisi(m[:, :2], m[:, 2:]))
            if t["no"] % a.adim or t["no"] < 8:
                continue
            p, _ = aday.kuzeye_cevir(kare, k_ic, t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], 0.6, 130.0)
            for x, dizin in (("yeni", yeni), ("eski", eski)):
                q = dizin.ara(dizin.tanimlayici.tanimla([p])[0], t["on"], 300.0, 10)
                uz = [float(np.hypot(*(y[0] - [t["e"], t["n"]]))) for y in q]
                sonuc[x].append([uz[0]] + [min(uz[:n]) for n in (3, 5, 10)])
        for x, v in sonuc.items():
            v = np.array(v)
            oran = [[round(100 * float((v[:, j] <= s).mean()), 1) for j in range(4)] for s in (25, 60)]
            print(ad, a.tur, a.harita, x, len(v), "ilk 1/3/5/10  25 m:", *oran[0], " 60 m:", *oran[1], flush=True)
        print(round(time.time() - bas), "sn", flush=True)
