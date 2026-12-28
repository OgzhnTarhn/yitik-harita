"""Faz 3 duzeltme turu (ADR 0007): kontrast esitleme ve aday sayisi denemesi -> results/faz3_duzeltme.json"""

import json
import sys
from dataclasses import replace

import numpy as np

from guven_ortak import AL_M, KOK, oku
from tek_kare import KAMERA, kare_yap
from yitik import aday, eslestir, izgara
from yitik.istatistik import grup_bootstrap
from yitik.konumla import KareKonumlayici, Olcum
from yitik.resim import kontrast_esitle

KARE, HALLER = 12, ("duz", "harita", "ikisi")
ARA = KOK / "veri/sonuc/duzeltme"


def basari(s, k):
    """Ilk k adayla secilen konumun 25 m icinde olup olmadigi."""
    a = [x for x in s["adaylar"][:k] if x[0]]
    return bool(a) and max(a, key=lambda x: (x[0], -x[1]))[2] <= AL_M


def bolge(b, e, d):
    klasor = KOK / "veri/gelistirme" / b["bolge"]
    drone, ham = izgara.oku(klasor / "drone.tif"), izgara.oku(klasor / "harita_eski.tif")
    esit = replace(ham, rgb=kontrast_esitle(ham.rgb, round(60 / ham.gsd)))
    kareler = [kare_yap(t, drone, "temiz")[0] for t in b["kareler"][:KARE]]
    del drone
    c = {}
    dizinler = {"duz": aday.HaritaDizini(ham, d), "harita": aday.HaritaDizini(esit, d)}
    dizinler["ikisi"] = dizinler["harita"]
    for hal in HALLER:
        motor, c[hal] = KareKonumlayici(KAMERA, e, dizinler[hal], k=10), []
        for t, s, kare in zip(b["kareler"], b["sonuclar"]["eski"], kareler, strict=False):
            g = np.array(s["gercek"])
            on = g + np.array([t["on_de"], t["on_dn"]])
            if hal == "ikisi":
                kare = kontrast_esitle(kare, kare.shape[0] // 4)
            r = motor.konumla(kare, Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], on))
            c[hal].append({"adaylar": [
                [0, 0.0, 0.0] if q.konum is None else
                [int(q.konum.ic_sayisi), float(q.konum.rms_m), float(np.hypot(q.konum.e - g[0], q.konum.n - g[1]))]
                for q in r.adaylar]})  # fmt: skip
    return c


def main():
    ARA.mkdir(parents=True, exist_ok=True)
    kayit = [b for b in oku("tek_kare", "temiz", "aliked-lightglue") if b["sonuclar"].get("eski")]
    if "--ozet" not in sys.argv:
        e, d = eslestir.eslestirici_yap("aliked-lightglue"), aday.DinoTanimlayici()
        for b in kayit:
            yol = ARA / f"{b['bolge']}.json"
            if not yol.exists():
                yol.write_text(json.dumps(bolge(b, e, d)), encoding="utf8")
                print(b["bolge"], flush=True)
    deger, grup, rol = {(h, k): [] for h in HALLER for k in (5, 10)}, [], []
    for b in kayit:
        c = json.loads((ARA / f"{b['bolge']}.json").read_text(encoding="utf8"))
        for (h, k), v in deger.items():
            v += [basari(s, k) for s in c[h]]
        grup += [b["grup"]] * len(c["duz"])
        rol += [b["rol"]] * len(c["duz"])
    g, r, o = np.array(grup), np.array(rol), {"kare": len(grup), "grup": len(set(grup)), "haller": {}}
    taban = np.array(deger["duz", 5], float)
    for (h, k), v in deger.items():
        v, m = np.array(v, float), r == "kontrol"
        o["haller"][f"{h}/{k}"] = {
            "basari": round(grup_bootstrap(v, g)[0], 4),
            "kontrol_basari": round(grup_bootstrap(v[m], g[m])[0], 4),
            "fark_duz5": [round(x, 4) for x in grup_bootstrap(v, g, eslenik=taban)],
            "grup": {str(x): round(float(v[g == x].mean()), 3) for x in np.unique(g)},
        }
    (KOK / "results/faz3_duzeltme.json").write_text(json.dumps(o, indent=1) + "\n", encoding="utf8")
    for ad, x in o["haller"].items():
        print(ad, x)


if __name__ == "__main__":
    main()
