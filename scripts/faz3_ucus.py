"""Ucus karsilastirmasi: yalniz odometri, yalniz harita ve uc parcacik filtresi -> results/faz3_ucus.json

Guven paketi her grup icin o grup disarida birakilarak tek kare sonuclarindan egitilir.
"""

import json

import numpy as np

from faz3_ozet import aralik
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo
from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi

ESLESTIRICI = "aliked-lightglue"
OLCUM_STD_M, ON_STD_M, SAF_P = 5.0, 110.0, 0.9
FAZ3_AYARI = FiltreAyari(yumusatma=1.0, rastgele_oran=0.0)  # yayimlanan olcumun ayari; sonraki: ADR 0012
FILTRELER = ("filtre_saf", "filtre_cok_aday", "filtre_guvenli")
YONTEMLER = ("yalniz_odometri", "yalniz_harita", *FILTRELER)


def ucus_kos(kareler, sonuclar, paket, no: int) -> dict:
    """Bir ucusu bes yontemle yurutur; kare basina hata ve filtre std listeleri dondurur."""
    gercek = np.array([s["gercek"] for s in sonuclar])
    on = gercek[0] + [kareler[0]["on_de"], kareler[0]["on_dn"]]
    f = {ad: ParcacikFiltresi(on, ON_STD_M, FAZ3_AYARI, tohum=no) for ad in ("yalniz_odometri", *FILTRELER)}
    hata = {ad: [] for ad in YONTEMLER} | {f"{ad}_std": [] for ad in FILTRELER}
    for i, (t, s) in enumerate(zip(kareler, sonuclar, strict=True)):
        if i:
            for x in f.values():
                x.ilerle(np.array(t["artim"]))
        k = paket.karar(s, t["olc_yaw"], t["olc_h"])
        if len(k["adaylar"]):
            n = len(k["adaylar"])
            p = k["olasiliklar"] / max(1.0, k["olasiliklar"].sum() / 0.98)
            p_sabit = np.full(n, SAF_P)
            p_sabit = p_sabit / max(1.0, p_sabit.sum() / 0.98)
            f["filtre_guvenli"].guncelle(Olcumler(k["adaylar"], p, np.full(n, OLCUM_STD_M)))
            f["filtre_cok_aday"].guncelle(Olcumler(k["adaylar"], p_sabit, np.full(n, OLCUM_STD_M)))
            f["filtre_saf"].guncelle(Olcumler(k["konum"][None], np.array([SAF_P]), np.array([OLCUM_STD_M])))
        hata["yalniz_harita"].append(np.nan if s["hata"] is None else s["hata"])
        for ad, x in f.items():
            d = x.kestirim()
            hata[ad].append(float(np.hypot(d.e - gercek[i, 0], d.n - gercek[i, 1])))
            if ad in FILTRELER:
                hata[f"{ad}_std"].append(float(d.std_m))
    return hata


def ozetle(h: np.ndarray, g: np.ndarray, std: np.ndarray | None = None) -> dict:
    var = np.isfinite(h)
    dolu = np.nan_to_num(h, nan=1e9)
    medyan_grup = round(float(np.mean([np.median(h[var & (g == k)]) for k in set(g[var])])), 2) if var.any() else None
    o = {  # medyan ve p95 yalniz cevap verilen karelerde; cevap orani yaninda okunur
        "medyan_m": round(float(np.median(h[var])), 2) if var.any() else None,
        "medyan_grup_m": medyan_grup,
        "p95_m": round(float(np.percentile(h[var], 95)), 2) if var.any() else None,
        "cevap_orani": aralik(var.astype(float), g),
        "basari_25": aralik((dolu <= 25).astype(float), g),
        "hata_50_ustu": aralik((var & (dolu > 50)).astype(float), g),
    }
    if std is not None:  # filtre kendinden eminken (2 std <= 25 m) yaniliyor mu
        emin = 2 * std <= 25
        o["emin_orani"] = aralik(emin.astype(float), g)
        o["emin_ama_yanlis"] = aralik((emin & (dolu > 25)).astype(float), g)
        o["kosullu_emin_yanlis"] = aralik(np.where(emin, dolu > 25, np.nan), g) if emin.any() else None
    return o


def tablo_ozetle(d: dict, en_az_adim: int) -> dict:
    sonuc = {}
    for ad, m in (
        ("kontrol/eski", (d["rol"] == "kontrol") & (d["harita"] == "eski")),
        ("degismis/eski", (d["rol"] == "degismis") & (d["harita"] == "eski")),
        ("degismis/guncel", (d["rol"] == "degismis") & (d["harita"] == "guncel")),
    ):
        m = m & (d["adim"] >= en_az_adim)
        if m.any():
            sonuc[ad] = {"kare": int(m.sum()), "grup": len(set(d["grup"][m]))} | {
                y: ozetle(d[y][m], d["grup"][m], d[f"{y}_std"][m] if f"{y}_std" in d else None) for y in YONTEMLER
            }
    return sonuc


def eslenik_ozetle(d: dict, ortak: set[str], en_az_adim: int = 10) -> dict:
    """Hem eski hem guncel ucusu olan degismis bolgelerde iki haritanin esli karsilastirmasi."""
    temel = np.isin(d["bolge"], sorted(ortak)) & (d["rol"] == "degismis") & (d["adim"] >= en_az_adim)
    me, mg = temel & (d["harita"] == "eski"), temel & (d["harita"] == "guncel")
    if not me.any():
        return {}
    assert np.array_equal(d["bolge"][me], d["bolge"][mg]) and np.array_equal(d["adim"][me], d["adim"][mg])
    g = d["grup"][me]
    sonuc = {"bolge": len(ortak), "grup": len(set(g)), "kare": int(me.sum())}
    for y in ("filtre_guvenli", "yalniz_harita"):
        be = (np.nan_to_num(d[y][me], nan=1e9) <= 25).astype(float)
        bg = (np.nan_to_num(d[y][mg], nan=1e9) <= 25).astype(float)
        sonuc[y] = {
            "eski": aralik(be, g),
            "guncel": aralik(bg, g),
            "fark_guncel_eksi_eski": aralik(bg, g, be),
        }
    return sonuc


def main():
    kayitlar = oku("ucus", "temiz", ESLESTIRICI)
    t = tablo(oku("tek_kare", "temiz", ESLESTIRICI))
    paketler = {g: paket_egit(t, g, OLCEK_TURU) for g in sorted({k["grup"] for k in kayitlar})}
    std_adlari = tuple(f"{ad}_std" for ad in FILTRELER)
    satir = {ad: [] for ad in (*YONTEMLER, *std_adlari, "bolge", "grup", "rol", "harita", "adim")}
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
                for ad, v in (("bolge", b["bolge"]), ("grup", b["grup"]), ("rol", b["rol"]), ("harita", harita)):
                    satir[ad] += [v] * len(i)
    d = {ad: np.array(v) for ad, v in satir.items()}
    ortak = {b["bolge"] for b in kayitlar if b["rol"] == "degismis" and {"eski", "guncel"} <= set(b["sonuclar"])}
    cikti = {
        "ucus_harita_sayisi": ucus_sayisi,
        "sonuclar": tablo_ozetle(d, 10),  # ilk 200 m filtreye yakinsama payi; butun yontemlere ayni uygulanir
        "ilk_adimlar_dahil": tablo_ozetle(d, 0),
        "degismis_eslenik": eslenik_ozetle(d, ortak, 10),
    }
    (KOK / "results/faz3_ucus.json").write_text(json.dumps(cikti, indent=1, ensure_ascii=False), encoding="utf8")
    for ad, o in cikti["sonuclar"].items():
        print(ad, o["kare"], "kare", o["grup"], "grup")
        for y in YONTEMLER:
            print("  ", y, o[y])
    print("degismis_eslenik", cikti["degismis_eslenik"])


if __name__ == "__main__":
    main()
