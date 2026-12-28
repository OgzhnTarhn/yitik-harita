"""Harita uyumuna gore hata ve yanlis guven; referansi olculemeyen haritalar ikincil cozumlemede -> results/faz3_degisim.json

Uyum orani eslestiriciden bagimsizdir: 200 m'lik bloklarin kaci, haritanin kayma alaniyla 3 m icinde uyusuyor.
Klasik kabul kurali: ic nokta sayisi esigi, olculen grup disarida birakilarak yanlis guveni %5 altinda tutacak bicimde secilir.
"""  # noqa: E501

import json

import numpy as np

from faz3_ozet import aralik
from guven_ortak import AL_M, KOK, oku, tablo
from yitik.guven import dogru_esik

ESLESTIRICI, HEDEF = "aliked-lightglue", 0.05
ARALIKLAR = ((0.0, 0.25), (0.25, 0.6), (0.6, 1.01))


def ozetle(hata, kabul, grup, sinir=AL_M):
    dolu = np.nan_to_num(hata, nan=1e9)
    var = np.isfinite(hata)
    return {
        "kare": len(hata),
        "grup": len(set(grup)),
        "medyan_m": round(float(np.median(hata[var])), 2) if var.any() else None,
        "p95_m": round(float(np.percentile(hata[var], 95)), 1) if var.any() else None,
        "basari": aralik((dolu <= sinir).astype(float), grup),
        "kabul": aralik(kabul.astype(float), grup),
        "yanlis_guven": aralik((kabul & (dolu > sinir)).astype(float), grup),
        "kosullu_yanlis_guven": aralik(np.where(kabul, dolu > sinir, np.nan), grup) if kabul.any() else None,
    }


def main():
    kayitlar = oku("tek_kare", "temiz", ESLESTIRICI)
    t = tablo(kayitlar, ("eski", "guncel", "cok_eski"))
    uyum_h = {
        (b["bolge"], r): h["kullanilan"] / max(1, h["blok"])
        for b in kayitlar
        for r, h in b["haritalar"].items()
        if r != "oz"
    }  # noqa: E501
    uyum = np.array([uyum_h[(b, r)] for b, r in zip(t.bolge, t.harita, strict=True)])
    esik = {
        g: dogru_esik(t.ic[t.grup != g], t.hata[t.grup != g], t.grup[t.grup != g], AL_M, HEDEF) for g in set(t.grup)
    }
    kabul = np.isfinite(t.hata) & (t.ic >= np.array([esik[g] for g in t.grup]))
    c = {
        "kabul_kurali": f"ic >= LORO esik (yanlis guven hedefi {HEDEF})",
        "esikler": {str(g): float(v) for g, v in sorted(esik.items())},
        "uyuma_gore": {},
        "role_gore": {},
    }
    for alt, ust in ARALIKLAR:
        m = (uyum >= alt) & (uyum < ust)
        if m.any():
            c["uyuma_gore"][f"{alt:.2f}-{min(ust, 1):.2f}"] = ozetle(t.hata[m], kabul[m], t.grup[m])
    for rol in ("kontrol", "degismis"):
        for harita in ("eski", "cok_eski", "guncel"):
            m = (t.rol == rol) & (t.harita == harita)
            if m.any():
                c["role_gore"][f"{rol}/{harita}"] = ozetle(t.hata[m], kabul[m], t.grup[m])
    ek = oku("tek_kare", "temiz", ESLESTIRICI + "_olculemeyen")
    if ek:
        q = tablo(ek, ("eski", "guncel", "cok_eski"))
        genel = dogru_esik(t.ic, t.hata, t.grup, AL_M, HEDEF)
        k = np.isfinite(q.hata) & (q.ic >= np.array([esik.get(g, genel) for g in q.grup]))
        c["olculemeyen"] = {"not": "kayma sifir sayildi, sinir 50 m", "tum": ozetle(q.hata, k, q.grup, 50.0)}
        for b in sorted(set(q.bolge)):
            for h in sorted(set(q.harita[q.bolge == b])):
                m = (q.bolge == b) & (q.harita == h)
                c["olculemeyen"][f"{b}/{h}"] = {
                    "basari_50": round(float(np.mean(np.nan_to_num(q.hata[m], nan=1e9) <= 50)), 3),
                    "kabul": round(float(k[m].mean()), 3),
                    "yanlis_guven": round(float(np.mean(k[m] & (np.nan_to_num(q.hata[m], nan=1e9) > 50))), 3),
                }
    (KOK / "results/faz3_degisim.json").write_text(json.dumps(c, indent=1, ensure_ascii=False), encoding="utf8")
    print(c["esikler"])
    for ad in ("uyuma_gore", "role_gore"):
        for k2, v in c[ad].items():
            print(ad, k2, v)
    for k2, v in c.get("olculemeyen", {}).items():
        print("olculemeyen", k2, v)


if __name__ == "__main__":
    main()
