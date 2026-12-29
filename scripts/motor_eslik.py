"""Python ile C++ motorunun ayrildigi karelerin nedenini ayirir -> results/motor_eslik_teshis.json

Kayitli Python kosusu LightGlue'yu budamali calistirir, motor budamasiz. Kareler budamasiz ayarla iki RANSAC tohumunda
yeniden cozulur; tohumlar arasi fark, iki surumun rastgeleliginden gelen tabani verir.
Kullanim: python scripts/motor_eslik.py kos --bolge gm-ebo | ozet   (her bolge ayri surecte kosabilir)
"""

import argparse
import json
import math
from functools import partial

import cv2
import numpy as np

from faz4_sinir import yuvarla
from faz6_motor import MOTOR_KLASOR, VARSAYILAN_BOLGELER, VERI, _satir, karsilastir
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import KAMERA, konum_sozluk
from yitik import aday, eslestir, izgara, konumla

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


def satirlar(bolge: str, t, donanim: str = "ekran-karti") -> dict[str, list[dict]]:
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
    motor = json.loads((klasor / f"cikti_{donanim}.json").read_text(encoding="utf8"))["kareler"]
    cozumler["motor"] = [
        _satir((m["konum"]["e"], m["konum"]["n"]) if m["konum"] else None, m["pl_m"], m["sure_ms"], g)
        for m, g in zip(motor, gercek, strict=True)
    ]
    return cozumler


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
    a.add_argument("is_", choices=("kos", "ozet"))
    a.add_argument("--bolge", nargs="+", default=list(VARSAYILAN_BOLGELER))
    p = a.parse_args()
    if p.is_ == "kos":
        for b in p.bolge:
            python_kos(b)
    else:
        ozet(p.bolge)
