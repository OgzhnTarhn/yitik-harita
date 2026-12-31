"""Python ile C++ motorunun ayrildigi karelerin nedenini ayirir -> results/motor_eslik_teshis.json

Kayitli Python kosusu LightGlue'yu budamali calistirir, motor budamasiz. Kareler budamasiz ayarla iki RANSAC tohumunda
yeniden cozulur; tohumlar arasi fark, iki surumun rastgeleliginden gelen tabani verir.
Kullanim: python scripts/motor_eslik.py kos --bolge gm-ebo | ozet | ikinci   (her bolge ayri surecte kosabilir)
"ikinci": motorun ikinci olcumunun kapisi (ADR 0014) -> results/faz6_motor_2.json
"""

import argparse
import json
import math
from functools import partial

import cv2
import numpy as np

from faz4_sinir import yuvarla
from faz6_motor import ISINMA, MOTOR_KLASOR, VARSAYILAN_BOLGELER, VERI, _satir, kapi_hesapla, karsilastir
from guven_ortak import AL_M, KOK, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import KAMERA, konum_sozluk
from yitik import aday, eslestir, izgara, konumla

YENI_BOLGELER = ("br-canoas-25", "br-cruzeiro-b", "fl-winkler", "ke-dandora-2026")  # secim kurali: ADR 0014
DENEMELER = {f"budamasiz_{t}": ("budamasiz", t) for t in (0, 1)}


def python_kos(bolge: str, denemeler: dict = DENEMELER) -> None:
    """Motorun okudugu karelerin aynisini Python boru hattiyla cozer; sonucu motor ciktisinin yanina yazar."""
    klasor = MOTOR_KLASOR / bolge
    kareler = json.loads((klasor / "kareler.json").read_text(encoding="utf8"))["kareler"]
    e = eslestir.AlikedLightGlue()
    varsayilan = (e._esleyici.conf.depth_confidence, e._esleyici.conf.width_confidence)
    harita = izgara.oku(VERI / bolge / "harita_eski.tif")
    dizin = aday.HaritaDizini.yukle(VERI / bolge / "dizin_eski.npz", harita, aday.DinoTanimlayici())
    k = konumla.KareKonumlayici(KAMERA, e, dizin)
    coz, cikti = konumla.konum_coz, {}
    for ad, (budama, tohum) in denemeler.items():
        e._esleyici.conf.depth_confidence, e._esleyici.conf.width_confidence = (
            varsayilan if budama == "budamali" else (-1, -1)
        )
        konumla.konum_coz = partial(coz, tohum=tohum)
        cikti[ad] = []
        for q in kareler:
            rgb = cv2.cvtColor(
                cv2.imdecode(np.fromfile(klasor / q["dosya"], np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB
            )
            s = k.konumla(rgb, konumla.Olcum(q["yaw"], q["pitch"], q["roll"], q["h"], np.array([q["on_e"], q["on_n"]])))
            cikti[ad].append([
                {"merkez": [float(x) for x in a.merkez], "skor": float(a.aday_skoru), "eslesme": int(a.eslesme_sayisi),
                 "konum": konum_sozluk(a.konum)} for a in s.adaylar
            ])  # fmt: skip
    konumla.konum_coz = coz
    (klasor / "python_eslik.json").write_text(json.dumps(cikti), encoding="utf8")
    print(bolge, "tamam", flush=True)


def satirlar(bolge: str, t, donanim: str = "ekran-karti", ek: str = "") -> dict[str, list[dict]]:
    """Bolgenin motor ve Python cozumlerini ayni guven paketiyle karara cevirir."""
    klasor = MOTOR_KLASOR / bolge
    kareler = json.loads((klasor / "kareler.json").read_text(encoding="utf8"))["kareler"]
    kayit = json.loads((KOK / f"veri/sonuc/tek_kare/temiz/aliked-lightglue/{bolge}.json").read_text(encoding="utf8"))
    paket = paket_egit(t, kayit["grup"], OLCEK_TURU)  # guven.json ile ayni paket
    gercek = [s["gercek"] for s in kayit["sonuclar"]["eski"][: len(kareler)]]
    listeler = {"budamali_0": [s["adaylar"] for s in kayit["sonuclar"]["eski"][: len(kareler)]]}
    cozumler = {}
    for ad, liste in (listeler | json.loads((klasor / "python_eslik.json").read_text(encoding="utf8"))).items():
        cozumler[ad] = []
        for q, g, adaylar in zip(kareler, gercek, liste, strict=True):
            karar = paket.karar({"adaylar": adaylar}, q["yaw"], q["h"])
            p = karar["konum"]
            cozumler[ad].append(_satir(None if p is None else (float(p[0]), float(p[1])), karar["pl"], math.nan, g))
    motor = json.loads((klasor / f"cikti_{donanim}{ek}.json").read_text(encoding="utf8"))["kareler"]
    cozumler["motor"] = [
        _satir((m["konum"]["e"], m["konum"]["n"]) if m["konum"] else None, m["pl_m"], m["sure_ms"], g)
        for m, g in zip(motor, gercek, strict=True)
    ]
    return cozumler


def _kabul(s: dict) -> bool:
    return s["konum"] is not None and s["pl"] is not None and s["pl"] <= AL_M


def guven(satirlar: list[dict], oteki: list[dict] | None = None) -> dict:
    """Kabul edilen (hata siniri AL_M icinde) kareleri ve bunlardan gercekte AL_M'den cok yanilanlari sayar.

    oteki: ayni karelerin oteki surumdeki kararlari; onun reddettigi yanlislar ayrica sayilir.
    """
    yanlis = {i: h for i, s in enumerate(satirlar) if _kabul(s) and (h := math.dist(s["konum"], s["gercek"])) > AL_M}
    c = {
        "kabul": sum(map(_kabul, satirlar)),
        "yanlis": len(yanlis),
        "en_buyuk_yanlis_m": max(yanlis.values(), default=None),
    }
    return c if oteki is None else c | {"otekinin_reddettigi_yanlis": sum(not _kabul(oteki[i]) for i in yanlis)}


def birlestir(bolgeler: dict[str, dict[str, list[dict]]], bellek: dict[str, float]) -> dict:
    """Bolgelerin kararlarini birlestirir; her bolgenin ilk ISINMA karesi yalniz sureden cikar, eslikte sayilir."""
    motor = [m | ({"sure_ms": None} if i < ISINMA else {}) for s in bolgeler.values() for i, m in enumerate(s["motor"])]
    ayni, budamali = ([x for s in bolgeler.values() for x in s[ad]] for ad in ("budamasiz_0", "budamali_0"))
    genel, tepe = karsilastir(ayni, motor, isinma=0), max(bellek[b] for b in bolgeler)
    b = karsilastir(budamali, motor, isinma=0)
    return genel | {
        "bolgeler": list(bolgeler), "bellek_mb": tepe, "kapi": kapi_hesapla(genel, tepe),
        "guven": {"motor": guven(motor, ayni), "python": guven(ayni, motor)},
        "budamali_pythona_gore": {k: b[k] for k in ("medyan_fark_m", "fark_2m_ustu_orani", "biri_cevapli")},
    }  # fmt: skip


def ikinci(ek: str) -> dict:
    t = tablo(oku("tek_kare", "temiz", "aliked-lightglue"))
    kararlar, bellek, hazirlik, asama = {}, {}, {}, []
    for b in YENI_BOLGELER + tuple(VARSAYILAN_BOLGELER):
        kararlar[b] = satirlar(b, t, ek=ek)
        c = json.loads((MOTOR_KLASOR / b / f"cikti_ekran-karti{ek}.json").read_text(encoding="utf8"))
        bellek[b], hazirlik[b] = c["bellek_mb"], c["hazirlik"]
        asama += [k["asama_ms"] for k in c["kareler"][ISINMA:]]
    s = {"yeni_dort": birlestir({b: kararlar[b] for b in YENI_BOLGELER}, bellek), "sekiz": birlestir(kararlar, bellek)}
    s["bolge_bazinda"] = {b: birlestir({b: k}, bellek) for b, k in kararlar.items()}
    s["hazirlik"] = hazirlik
    s["asama_p95_ms"] = {a: float(np.percentile([x[a] for x in asama], 95)) for a in asama[0]}
    s["gecti"] = s["yeni_dort"]["kapi"]["gecti"] and s["sekiz"]["kapi"]["gecti"]
    (KOK / f"results/faz6_motor{ek}.json").write_text(json.dumps(yuvarla(s), indent=1) + "\n", encoding="utf8")
    for ad in ("yeni_dort", "sekiz"):
        print(ad, json.dumps(yuvarla({k: v for k, v in s[ad].items() if k != "bolgeler"})))
    print("gecti", s["gecti"], yuvarla(s["asama_p95_ms"]))
    return s


def ozet(bolgeler: list[str]) -> None:
    toplam: dict[str, list[dict]] = {}
    t = tablo(oku("tek_kare", "temiz", "aliked-lightglue"))
    for b in bolgeler:
        for ad, s in satirlar(b, t).items():
            toplam.setdefault(ad, []).extend(s)
    ciftler = [("budamali_0", "motor"), ("budamasiz_0", "motor"), ("budamasiz_1", "motor"),
               ("budamasiz_0", "budamasiz_1"), ("budamali_0", "budamasiz_0")]  # fmt: skip
    atla = {"sure_p50_ms", "sure_p95_ms"}
    sonuc = {
        f"{a}-{b}": {k: v for k, v in karsilastir(toplam[a], toplam[b]).items() if k not in atla} for a, b in ciftler
    }
    yol = KOK / "results/motor_eslik_teshis.json"
    yol.write_text(json.dumps(yuvarla({"bolgeler": bolgeler, "ciftler": sonuc}), indent=1) + "\n", encoding="utf8")
    for ad, s in sonuc.items():
        print(f"{ad:28s} 2m+ {s['fark_2m_ustu_orani']:.4f} medyan {s['medyan_fark_m']:.3f} tek {s['biri_cevapli']}"
              f" basari {s['basari_python']:.3f}/{s['basari_motor']:.3f}")  # fmt: skip


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("kos", "ozet", "ikinci"))
    a.add_argument("--bolge", nargs="+", default=list(VARSAYILAN_BOLGELER))
    a.add_argument("--ek", default="_2", help="ikinci: motor ciktisinin eki")
    p = a.parse_args()
    if p.is_ == "kos":
        for b in p.bolge:
            python_kos(b)
    elif p.is_ == "ikinci":
        ikinci(p.ek)
    else:
        ozet(p.bolge)
