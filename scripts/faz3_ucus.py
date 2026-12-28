"""Ucus karsilastirmasi: yalniz odometri, yalniz harita, ikisi (guvenli ve guvensiz filtre) -> results/faz3_ucus.json

Guven paketi her grup icin o grup disarida birakilarak tek kare sonuclarindan egitilir.
"""

import json

import numpy as np

from faz3_ozet import aralik
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo
from yitik.filtre import Olcumler, ParcacikFiltresi

ESLESTIRICI = "aliked-lightglue"
OLCUM_STD_M, ON_STD_M, SAF_P = 5.0, 110.0, 0.9
YONTEMLER = ("yalniz_odometri", "yalniz_harita", "filtre_saf", "filtre_guvenli")


def ucus_kos(kareler, sonuclar, paket, no: int) -> dict:
    """Bir ucusu dort yontemle yurutur; kare basina hata listeleri dondurur."""
    gercek = np.array([s["gercek"] for s in sonuclar])
    on = gercek[0] + [kareler[0]["on_de"], kareler[0]["on_dn"]]
    f = {ad: ParcacikFiltresi(on, ON_STD_M, tohum=no) for ad in ("yalniz_odometri", "filtre_saf", "filtre_guvenli")}
    hata = {ad: [] for ad in YONTEMLER}
    hata["filtre_std"] = []
    for i, (t, s) in enumerate(zip(kareler, sonuclar, strict=True)):
        if i:
            for x in f.values():
                x.ilerle(np.array(t["artim"]))
        k = paket.karar(s, t["olc_yaw"], t["olc_h"])
        if len(k["adaylar"]):
            n = len(k["adaylar"])
            p = k["olasiliklar"] / max(1.0, k["olasiliklar"].sum() / 0.98)
            f["filtre_guvenli"].guncelle(Olcumler(k["adaylar"], p, np.full(n, OLCUM_STD_M)))
            f["filtre_saf"].guncelle(Olcumler(k["konum"][None], np.array([SAF_P]), np.array([OLCUM_STD_M])))
        hata["yalniz_harita"].append(np.nan if s["hata"] is None else s["hata"])
        for ad, x in f.items():
            d = x.kestirim()
            hata[ad].append(float(np.hypot(d.e - gercek[i, 0], d.n - gercek[i, 1])))
        hata["filtre_std"].append(float(f["filtre_guvenli"].kestirim().std_m))
    return hata


def ozetle(h: np.ndarray, g: np.ndarray, std: np.ndarray | None = None) -> dict:
    var = np.isfinite(h)
    dolu = np.nan_to_num(h, nan=1e9)
    o = {  # medyan ve p95 yalniz cevap verilen karelerde; cevap orani yaninda okunur
        "medyan_m": round(float(np.median(h[var])), 2) if var.any() else None,
        "p95_m": round(float(np.percentile(h[var], 95)), 2) if var.any() else None,
        "cevap_orani": aralik(var.astype(float), g),
        "basari_25": aralik((dolu <= 25).astype(float), g),
        "hata_50_ustu": aralik((var & (dolu > 50)).astype(float), g),
    }
    if std is not None:  # filtre kendinden eminken (2 std <= 25 m) yaniliyor mu
        emin = 2 * std <= 25
        o["emin_orani"] = aralik(emin.astype(float), g)
        o["emin_ama_yanlis"] = aralik((emin & (dolu > 25)).astype(float), g)
    return o


def main():
    kayitlar = oku("ucus", "temiz", ESLESTIRICI)
    t = tablo(oku("tek_kare", "temiz", ESLESTIRICI))
    paketler = {g: paket_egit(t, g, OLCEK_TURU) for g in sorted({k["grup"] for k in kayitlar})}
    satir = {ad: [] for ad in (*YONTEMLER, "filtre_std", "grup", "rol", "harita", "adim")}
    ucus_sayisi = 0
    for b in kayitlar:
        for harita, sonuc in b["sonuclar"].items():
            for u in sorted({q["ucus"] for q in b["kareler"]}):
                i = [j for j, q in enumerate(b["kareler"]) if q["ucus"] == u]
                h = ucus_kos([b["kareler"][j] for j in i], [sonuc[j] for j in i], paketler[b["grup"]], u)
                ucus_sayisi += 1
                for ad, v in h.items():
                    satir[ad] += v
                satir["adim"] += list(range(len(i)))
                for ad, v in (("grup", b["grup"]), ("rol", b["rol"]), ("harita", harita)):
                    satir[ad] += [v] * len(i)
    d = {ad: np.array(v) for ad, v in satir.items()}
    cikti = {"ucus_harita_sayisi": ucus_sayisi, "sonuclar": {}}
    for ad, m in (
        ("kontrol/eski", (d["rol"] == "kontrol") & (d["harita"] == "eski")),
        ("degismis/eski", (d["rol"] == "degismis") & (d["harita"] == "eski")),
        ("degismis/guncel", (d["rol"] == "degismis") & (d["harita"] == "guncel")),
    ):
        m = m & (d["adim"] >= 10)  # ilk 200 m filtreye yakinsama payi; butun yontemlere ayni uygulanir
        if m.any():
            cikti["sonuclar"][ad] = {"kare": int(m.sum()), "grup": len(set(d["grup"][m]))} | {
                y: ozetle(d[y][m], d["grup"][m], d["filtre_std"][m] if y == "filtre_guvenli" else None)
                for y in YONTEMLER
            }
    (KOK / "results/faz3_ucus.json").write_text(json.dumps(cikti, indent=1, ensure_ascii=False), encoding="utf8")
    for ad, o in cikti["sonuclar"].items():
        print(ad, o["kare"], "kare", o["grup"], "grup")
        for y in YONTEMLER:
            print("  ", y, o[y])


if __name__ == "__main__":
    main()
