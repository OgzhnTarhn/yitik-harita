"""Yerlesimli arama ve kanitli filtrenin gorulmemis yerlerdeki olcumu -> results/faz17_yerlesim.json (ADR 0023)

python scripts/faz17_olcum.py afet --arama ozet|yerlesim [--dilim 0/2] | hareket | skor | ozet
Yeni bolgelerin tek karesi ve ucuslari: scripts/tek_kare.py --veri yeni --roller eski --arama ozet|yerlesim [--tur ucus]
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import tek_kare
from faz3_degisim import kabul_et
from faz3_ozet import aralik
from faz17_filtre import ucus_kos
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo

CIKTI = KOK / "results/faz17_yerlesim.json"
YENI = KOK / "veri/yeni"
EK, DOGRU_M, TOHUM = "_yenibolge", 25.0, 8
ADAY_M, TAVAN = 60.0, 0.95  # yalniz sonucu aciklamak icin; olcute girmez
ARAMALAR = {"bugunku": "", "yeni": "_yerlesim"}


def afet(arama: str, dilim: str) -> None:
    """ADR 0017'deki 16 pencere: kareler ayni, harita yalniz eski tarihli olan."""
    import afet_yas
    from yitik import aday, eslestir, referans
    from yitik.konumla import KareKonumlayici
    from yitik.yerlesim import YerlesimDizini

    i, n = map(int, dilim.split("/"))
    ayar = json.loads(afet_yas.AYAR.read_text(encoding="utf8"))
    asil = {y["ad"]: y["asil"] for y in ayar["yas"]}
    klasor = tek_kare.CIKTI / f"tek_kare/temiz/aliked-lightglue{'' if arama == 'ozet' else '_yerlesim'}_afetyas"
    klasor.mkdir(parents=True, exist_ok=True)
    kalan = [p for p in afet_yas.pencereler(ayar)[i::n] if not (klasor / f"{p['ad']}.json").exists()]
    if not kalan:
        return
    e, d = eslestir.eslestirici_yap("aliked-lightglue"), aday.DinoTanimlayici()
    for p in kalan:
        kayma = json.loads((afet_yas.VERI / f"sonuc/{p['ad']}.json").read_text(encoding="utf8"))["kayma"]
        rol = asil.get(p["ad"], "once")
        epsg, ic, dis = afet_yas.kutular(p, ayar["yarim_kenar_m"])
        soru = afet_yas.goruntu(p, p["soru"], epsg, dis)
        bilgi = {"dx_m": 0.0, "dy_m": 0.0}
        harita = afet_yas.goruntu(p, p["haritalar"][rol], epsg, dis)
        if kayma[rol]["olculdu"]:
            bilgi = afet_yas.kayma_olc(soru, harita)
            assert referans.kullanilabilir(bilgi)
        soru = soru.kes(*ic)
        kareler = tek_kare.kare_tanimlari(p["ad"], soru, ayar["kare"])
        resim = [tek_kare.kare_yap(t, soru, "temiz") for t in kareler]
        dizin = (aday.HaritaDizini if arama == "ozet" else YerlesimDizini)(harita, d)
        satir = tek_kare.harita_kos(KareKonumlayici(tek_kare.KAMERA, e, dizin), kareler, resim, bilgi)
        cikti = {"bolge": p["ad"], "grup": p["ad"], "rol": "uydu", "kareler": kareler, "sonuclar": {"eski": satir}}
        (klasor / f"{p['ad']}.json").write_text(json.dumps(cikti), encoding="utf8")
        h = np.array([np.inf if s["hata"] is None else s["hata"] for s in satir])
        print(p["ad"], rol, f"{100 * np.mean(h <= DOGRU_M):.0f}", flush=True)


def tek_kareler() -> dict:
    """Her yer esit agirlikla: 25 m icinde bulunan, kabul edilen ve guvenip yanilan kare."""
    sonuc, sutun = {}, {}
    for ad, arama in ARAMALAR.items():
        paket = paket_egit(tablo(oku("tek_kare", "temiz", "aliked-lightglue" + arama)), None, OLCEK_TURU)
        t = tablo([b for ek in ("_afetyas", EK) for b in oku("tek_kare", "temiz", "aliked-lightglue" + arama + ek)])
        kabul, dogru = kabul_et(t, {}, paket), np.nan_to_num(t.hata, nan=1e9) <= DOGRU_M
        sutun[ad] = {"yer": t.bolge, "basari": dogru.astype(float), "kabul": kabul.astype(float),
                     "yanlis_guven": (kabul & ~dogru).astype(float)}  # fmt: skip
    a, b = sutun["bugunku"], sutun["yeni"]
    assert (a["yer"] == b["yer"]).all()
    for ad, s in sutun.items():
        sonuc[ad] = {o: aralik(s[o], s["yer"]) for o in ("basari", "kabul", "yanlis_guven")}
    sonuc["fark"] = {o: aralik(b[o], b["yer"], a[o]) for o in ("basari", "yanlis_guven")}
    yerler = {y: {ad: round(float(s["basari"][s["yer"] == y].mean()), 4) for ad, s in sutun.items()}
              for y in dict.fromkeys(a["yer"].tolist())}  # fmt: skip
    return sonuc | {"yer": len(yerler), "kare": len(a["yer"]), "yerler": yerler}


def neden(yerler: dict) -> dict:
    """Artis neden kucuk: dogru yer (60 m) ilk 5 adayda mi, bugunku sistem zaten tavanda mi."""
    adayda = {ad: {} for ad in ARAMALAR}
    for ad, arama in ARAMALAR.items():
        for b in (b for ek in ("_afetyas", EK) for b in oku("tek_kare", "temiz", "aliked-lightglue" + arama + ek)):
            m = [
                min((np.hypot(a["merkez"][0] - k["e"], a["merkez"][1] - k["n"]) for a in s["adaylar"]), default=np.inf)
                for k, s in zip(b["kareler"], b["sonuclar"]["eski"], strict=True)
            ]
            adayda[ad][b["bolge"]] = round(float(np.mean(np.array(m) <= ADAY_M)), 4)
    fark = {y: v["yeni"] - v["bugunku"] for y, v in yerler.items()}
    tavan = [y for y, v in yerler.items() if v["bugunku"] >= TAVAN]
    return {
        "adayda": {ad: round(float(np.mean(list(v.values()))), 4) for ad, v in adayda.items()}, "adayda_yerler": adayda,
        "tavanda_yer": len(tavan), "oteki_yer": len(fark) - len(tavan),
        "tavanda_fark": round(float(np.mean([fark[y] for y in tavan])), 4),
        "oteki_fark": round(float(np.mean([f for y, f in fark.items() if y not in tavan])), 4),
    }  # fmt: skip


def ucus_verisi(ad: str, ek: str) -> list[dict]:
    """Yer basina ucuslar; hareket goruntuden olculur. yeni: yerlesimli aday, saglam hareket ve skor haritasi."""
    from goruntu_hareket import hareketler
    from yol_haritasi_teshis import kararlar

    arama, liste = ARAMALAR[ad], []
    kayitlar = {b["bolge"]: b["kareler"] for b in oku("ucus", "temiz", "aliked-lightglue" + arama + ek)}
    for x in kararlar(ek, arama):
        sira = [j for j, t in enumerate(kayitlar[x["bolge"]]) if t["ucus"] == x["u"]]
        with np.load(KOK / f"veri/sonuc/hareket/ucus{ek}/{x['bolge']}.npz") as z:
            cift = {a: z[a] for a in z.files if a != "ms" and sira[0] <= int(a.split("_")[0]) <= sira[-1]}
        kareler = [kayitlar[x["bolge"]][j] for j in sira]
        adim = hareketler(tek_kare.KAMERA, kareler, sira[0], cift, saglam=ad == "yeni")
        x |= {"artim": np.array([q.artim for q in adim]), "adim_std": np.array([q.std_m for q in adim])}
        x["skor"] = KOK / f"veri/sonuc/skor/benzetim{ek}/{x['bolge']}-{x['u']}__parca4__eski.npz"
        liste.append(x | {"ad": f"{x['bolge']}-{x['u']}"})
    return [x for x in liste if x["skor"].exists()]


def ucuslar(ek: str) -> dict:
    """Benzetim ucuslari, bugunku ve yeni sistemle; her yer esit agirlikla."""
    from dataclasses import astuple

    from yitik.kanit import KanitAyari

    sonuc, sutun = {}, {}
    for ad, secenek in (("bugunku", (True, None, {}, TOHUM)), ("yeni", (True, astuple(KanitAyari()), {}, TOHUM))):
        x = ucus_verisi(ad, ek)
        with ProcessPoolExecutor(4) as havuz:
            r = list(havuz.map(ucus_kos, [(q, secenek) for q in x]))
        yer = np.concatenate([[q["bolge"]] * len(s["hata"]) for q, s in zip(x, r, strict=True)])
        h, std = (np.concatenate([s[a] for s in r]) for a in ("hata", "std"))
        emin = 2 * std <= DOGRU_M
        sutun[ad] = {"yer": yer, "basari": (h <= DOGRU_M).astype(float), "emin": emin.astype(float),
                     "emin_ama_yanlis": (emin & (h > DOGRU_M)).astype(float)}  # fmt: skip
        sonuc[ad] = {o: aralik(sutun[ad][o], yer) for o in ("basari", "emin", "emin_ama_yanlis")}
        sonuc[ad]["ortanca_m"] = round(float(np.median(h)), 1)
        sonuc["ucus"] = len(x)
    a, b = sutun["bugunku"], sutun["yeni"]
    assert (a["yer"] == b["yer"]).all()
    sonuc["fark"] = aralik(b["basari"], b["yer"], a["basari"])
    sonuc["yerler"] = {y: {ad: {o: round(float(s[o][s["yer"] == y].mean()), 4) for o in ("basari", "emin_ama_yanlis")}
                           for ad, s in sutun.items()} for y in dict.fromkeys(a["yer"].tolist())}  # fmt: skip
    return sonuc


def ozet() -> None:
    c = {"tek_kare": tek_kareler(), "ucus": ucuslar(EK)}
    t, u = c["tek_kare"]["fark"], c["ucus"]
    c["olcut"] = {
        "tek_kare_basari": t["basari"]["deger"] >= 0.05 and t["basari"]["alt"] > 0,
        "tek_kare_yanlis_guven": t["yanlis_guven"]["deger"] <= 0.01,
        "ucus_basari": u["fark"]["deger"] >= -0.01,
        "ucus_emin_ama_yanlis": u["yeni"]["emin_ama_yanlis"]["deger"] <= 0.05,
    }
    c["benimsenir"] = all(c["olcut"].values())
    c["neden"] = neden(c["tek_kare"]["yerler"])
    CIKTI.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps({k: v for k, v in c["tek_kare"].items() if k != "yerler"}), json.dumps(u), c["olcut"], sep="\n")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("is_", choices=("afet", "hareket", "skor", "ozet"))
    a.add_argument("--arama", choices=("ozet", "yerlesim"), default="ozet")
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    if a.is_ == "afet":
        afet(a.arama, a.dilim)
    elif a.is_ == "hareket":
        from goruntu_hareket import esle

        esle(EK, a.dilim, YENI)
    elif a.is_ == "skor":
        from faz17_skor import benzetim

        benzetim(EK, a.dilim, tek_kare.UCUS_SAYISI, ["parca4"], YENI)
    else:
        ozet()
