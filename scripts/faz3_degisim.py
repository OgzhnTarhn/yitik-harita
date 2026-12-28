"""Harita uyumuna gore hata ve yanlis guven; referansi olculemeyen haritalar ikincil cozumlemede -> results/faz3_degisim.json

Uyum orani eslestiriciden bagimsizdir: 200 m'lik bloklarin kaci, haritanin kayma alaniyla 3 m icinde uyusuyor.
Kabul kurali: yalniz eski haritadan grup disarida birakilarak egitilen guven paketiyle pl <= 25 m.
"""  # noqa: E501

import json

import numpy as np

from faz3_ozet import aralik
from guven_ortak import AL_M, KOK, OLCEK_TURU, oku, paket_egit, tablo

ESLESTIRICI = "aliked-lightglue"
ARALIKLAR = ((0.0, 0.25), (0.25, 0.6), (0.6, 1.01))


def kabul_et(t, paketler: dict, genel) -> np.ndarray:
    """Her kareye kendi grubunun (yoksa genel) guven paketiyle pl <= AL_M kuralini uygular."""
    pl = np.full(len(t.hata), np.inf)
    for g in set(t.grup):
        m = (t.grup == g) & np.isfinite(t.hata)
        if m.any():
            p = paketler.get(g, genel)
            pl[m] = p.esik * p.olcek.olcek(t.x[m], t.ic[m])
    return pl <= AL_M


def ozetle(hata, kabul, grup, sinir=AL_M):
    dolu = np.nan_to_num(hata, nan=1e9)
    var = np.isfinite(hata)
    medyan_grup = (
        round(float(np.mean([np.median(hata[var & (grup == k)]) for k in set(grup[var])])), 2) if var.any() else None
    )
    return {
        "kare": len(hata),
        "grup": len(set(grup)),
        "medyan_m": round(float(np.median(hata[var])), 2) if var.any() else None,
        "medyan_grup_m": medyan_grup,
        "p95_m": round(float(np.percentile(hata[var], 95)), 1) if var.any() else None,
        "basari": aralik((dolu <= sinir).astype(float), grup),
        "kabul": aralik(kabul.astype(float), grup),
        "yanlis_guven": aralik((kabul & (dolu > sinir)).astype(float), grup),
        "kosullu_yanlis_guven": aralik(np.where(kabul, dolu > sinir, np.nan), grup) if kabul.any() else None,
    }


def main():
    kayitlar = oku("tek_kare", "temiz", ESLESTIRICI)
    t_egitim = tablo(kayitlar)
    t = tablo(kayitlar, ("eski", "guncel", "cok_eski"))
    uyum_h = {
        (b["bolge"], r): h["kullanilan"] / max(1, h["blok"])
        for b in kayitlar
        for r, h in b["haritalar"].items()
        if r != "oz"
    }  # noqa: E501
    uyum = np.array([uyum_h[(b, r)] for b, r in zip(t.bolge, t.harita, strict=True)])
    paketler = {g: paket_egit(t_egitim, g, OLCEK_TURU) for g in set(t.grup)}
    genel = paket_egit(t_egitim, None, OLCEK_TURU)
    kabul = kabul_et(t, paketler, genel)
    c = {
        "kabul_kurali": f"LORO paket ({OLCEK_TURU}, yalniz eski harita) pl <= {AL_M:.0f} m",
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
        k = kabul_et(q, paketler, genel)
        c["olculemeyen"] = {
            "not": (
                "kayma sifir sayildi, sinir 50 m; kabul ayni kural (pl <= 25 m), "
                "yanlis guven kabul edilip 50 m'yi asan kare"
            ),
            "tum": ozetle(q.hata, k, q.grup, 50.0),
        }
        for b in sorted(set(q.bolge)):
            for h in sorted(set(q.harita[q.bolge == b])):
                m = (q.bolge == b) & (q.harita == h)
                c["olculemeyen"][f"{b}/{h}"] = {
                    "basari_50": round(float(np.mean(np.nan_to_num(q.hata[m], nan=1e9) <= 50)), 3),
                    "kabul": round(float(k[m].mean()), 3),
                    "yanlis_guven": round(float(np.mean(k[m] & (np.nan_to_num(q.hata[m], nan=1e9) > 50))), 3),
                }
    (KOK / "results/faz3_degisim.json").write_text(json.dumps(c, indent=1, ensure_ascii=False), encoding="utf8")
    for ad in ("uyuma_gore", "role_gore"):
        for k2, v in c[ad].items():
            print(ad, k2, v)
    for k2, v in c.get("olculemeyen", {}).items():
        print("olculemeyen", k2, v)


if __name__ == "__main__":
    main()
