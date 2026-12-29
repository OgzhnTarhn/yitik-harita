"""Ortak kayma alani yontemini butun gelistirme haritalarinda sinar -> results/faz2_hizalama_ortak.json (ADR 0013).

Kullanim: python scripts/hizalama_ortak.py olc <bolge> | ozet   (her bolge ayri surecte kosabilir)
"""

import argparse
import json
import math

import cv2
import numpy as np

from bolge_hazirla import KAYMA_GSD, SINAMA_KAYMALARI, VERI, kucult
from faz2_ozet import SINAMA_ORANI, SINAMA_SINIRI_M
from faz4_sinir import yuvarla
from yitik import izgara, ortak_kayma, referans

KOK = VERI.parents[1]
CIKTI = KOK / "veri/sonuc/hizalama"


def haritayi_olc(drone: izgara.Raster, h: izgara.Raster, eski: dict) -> dict:
    """Bir haritanin kayma alanini, bilinen kaymalardaki hatayi ve iki yarimin farkini olcer."""
    h = kucult(h, KAYMA_GSD).kes(*drone.sinir)
    en, boy = min(h.rgb.shape[1], drone.rgb.shape[1]), min(h.rgb.shape[0], drone.rgb.shape[0])
    a, ma, mb = drone.rgb[:boy, :en], drone.maske[:boy, :en], h.maske[:boy, :en]

    def yuzey(rgb, adim):
        return ortak_kayma.yuzeyler(a, rgb, ma, mb, KAYMA_GSD, drone.x0, drone.y0, adim)

    adim = 100.0
    yer, y = yuzey(h.rgb[:boy, :en], adim)
    if len(yer) < 12:
        adim = 40.0
        yer, y = yuzey(h.rgb[:boy, :en], adim)
    alan, sinama = ortak_kayma.coz(yer, y, KAYMA_GSD), []
    if alan is not None:
        for s in SINAMA_KAYMALARI:
            m = np.float32([[1, 0, s / KAYMA_GSD], [0, 1, -s / KAYMA_GSD]])
            kay = cv2.warpAffine(h.rgb[:boy, :en], m, (en, boy), borderMode=cv2.BORDER_REFLECT)
            yeni = ortak_kayma.coz(yer, yuzey(kay, adim)[1], KAYMA_GSD)
            hata = referans.kayma_al(yeni, yer) - referans.kayma_al(alan, yer) - s
            sinama.append(float(np.hypot(*hata.T).mean()))
    fark = None
    if alan is not None and math.isfinite(eski["dx_m"]):
        kose = np.array([h.x0 - drone.x0, h.y0 - drone.y0])  # eski kayitta alt piksel kose farki ekli
        fark = float(np.median(np.hypot(*(referans.kayma_al(alan, yer) + kose - referans.kayma_al(eski, yer)).T)))
    return {
        "blok": len(yer), "blok_adimi_m": adim, "alan": alan, "sinama_hatasi_m": sinama,
        "yari_farki_m": ortak_kayma.yari_farki(yer, y, KAYMA_GSD) if alan is not None else None,
        "eski_alandan_fark_m": fark, "eski_kullanilabilir": referans.kullanilabilir(eski),
    }  # fmt: skip


def olc(bolge: str) -> None:
    haz = json.loads((VERI / bolge / "hazirlik.json").read_text(encoding="utf8"))
    drone = kucult(izgara.oku(VERI / bolge / "drone.tif"), KAYMA_GSD)
    sonuc = {
        rol: haritayi_olc(drone, izgara.oku(VERI / bolge / f"harita_{rol}.tif"), v)
        for rol, v in haz["haritalar"].items()
    }
    CIKTI.mkdir(parents=True, exist_ok=True)
    (CIKTI / f"{bolge}.json").write_text(json.dumps(sonuc, indent=1), encoding="utf8")
    print(
        bolge,
        {r: (np.round(v["sinama_hatasi_m"], 2).tolist(), v["yari_farki_m"]) for r, v in sonuc.items()},
        flush=True,
    )


def kapi(haritalar: list[dict]) -> dict:
    """Olculemeyen harita da paydadadir. Iki yarimi uyusmayan harita ikinci sayida gecmis sayilmaz."""
    gecti = np.array(
        [len(h["sinama_hatasi_m"]) == 4 and max(h["sinama_hatasi_m"]) <= SINAMA_SINIRI_M for h in haritalar]
    )
    yari = [h["yari_farki_m"] for h in haritalar]
    uyumlu = np.array([y is not None and math.isfinite(y) and y <= referans.U_REF_SINIRI_M for y in yari])
    farklar = [
        h["eski_alandan_fark_m"] for h in haritalar if h["eski_kullanilabilir"] and h["eski_alandan_fark_m"] is not None
    ]
    return {
        "harita_sayisi": len(haritalar),
        "gecen_harita": int(gecti.sum()),
        "gecen_oran": float(gecti.mean()),
        "yarilari_uyusan_harita": int(uyumlu.sum()),
        "gecen_ve_yarilari_uyusan_harita": int((gecti & uyumlu).sum()),
        "gecen_ve_yarilari_uyusan_oran": float((gecti & uyumlu).mean()),
        "eskiden_fark_medyan_m": float(np.median(farklar)) if farklar else None,
        "eskiden_fark_en_buyuk_m": float(max(farklar)) if farklar else None,
        "sinir_oran": SINAMA_ORANI,
        "gecti": bool(gecti.mean() >= SINAMA_ORANI),
        "siki_gecti": bool((gecti & uyumlu).mean() >= SINAMA_ORANI),
    }


def ozet() -> None:
    satir = []
    for p in sorted(VERI.glob("*/hazirlik.json")):
        for rol, v in json.loads((CIKTI / f"{p.parent.name}.json").read_text(encoding="utf8")).items():
            satir.append({"bolge": p.parent.name, "harita": rol} | v)
    k = kapi(satir)
    for h in satir:  # JSON'da nan yok
        if h["yari_farki_m"] is not None and not math.isfinite(h["yari_farki_m"]):
            h["yari_farki_m"] = None
    yol = KOK / "results/faz2_hizalama_ortak.json"
    yol.write_text(json.dumps(yuvarla({"kapi": k, "haritalar": satir}), indent=1) + "\n", encoding="utf8")
    print(json.dumps(yuvarla(k), indent=1))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("olc", "ozet"))
    a.add_argument("bolge", nargs="*")
    p = a.parse_args()
    if p.is_ == "ozet":
        ozet()
    for b in p.bolge if p.is_ == "olc" else []:
        olc(b)
