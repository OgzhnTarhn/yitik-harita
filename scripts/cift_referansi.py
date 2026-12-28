"""Onarim ciftlerinde ikinci ucusun eski haritaya gore referansini kurar (ADR 0004).

Kullanim: python scripts/cift_referansi.py [cift ...]
Cikti: veri/sonuc/onarim/<cift>/referans.json, results/faz5_referans.json
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

from bolge_hazirla import KAYMA_GSD, haritayi_olc, kucult
from yitik import izgara, referans

KOK = Path(__file__).resolve().parents[1]
VERI, CIKTI = KOK / "veri/gelistirme", KOK / "veri/sonuc/onarim"
CIFTLER = {  # ad: (birinci ucus, farkli tarihli ikinci ucus)
    "crawford": ("jm-crawford-a", "jm-crawford-b"),
    "asheville": ("us-asheville-cap", "us-asheville"),
    "canoas": ("br-canoas-25", "br-canoas-dogu"),
    # "ikinci/" altindaki ucus yalniz bu deneyde kullanilir, Faz 3 bolge taramasina girmez
    "canoas-25-28": ("br-canoas-25", "ikinci/br-canoas-28"),
    "canoas-dogu-28": ("br-canoas-dogu", "ikinci/br-canoas-28"),
    "ruai-ward-yeni": ("ke-nijiru-ward", "ke-nijiru-yeni"),
    "ruai-ward-chokka": ("ke-nijiru-ward", "ke-chokka"),
    "ruai-yeni-dandora3": ("ke-nijiru-yeni", "ke-dandora-3"),
    "dandora": ("ke-dandora-2026", "ke-dandora-nisan"),
    "valenzuela": ("ph-mapulang-ekim", "ph-mapulang"),
}


def zinciri_tasi(halkalar: list[dict], en) -> np.ndarray:
    """Konumu halkalarin kayma alanlarindan sirayla gecirir."""
    for h in halkalar:
        en = referans.haritaya_tasi(h, en)
    return np.asarray(en)


def kur(cift: str) -> dict:
    a, b = CIFTLER[cift]
    ha, hb = (json.loads((VERI / x / "hazirlik.json").read_text(encoding="utf8")) for x in (a, b))
    ea, eb = ha["haritalar"]["eski"], hb["haritalar"].get("eski")
    if eb is not None and eb["tarih"] != ea["tarih"]:
        eb = None
    da = kucult(izgara.oku(VERI / a / "drone.tif"), KAYMA_GSD)
    db = kucult(izgara.oku(VERI / b / "drone.tif"), KAYMA_GSD)
    # B yalniz A ile ortustugu yerde olculur
    s = [max(da.sinir[0], db.sinir[0]), max(da.sinir[1], db.sinir[1]), *(min(da.sinir[i], db.sinir[i]) for i in (2, 3))]
    ba = haritayi_olc(db.kes(*s), da)
    c = np.argwhere(db.maske[::40, ::40])
    en = np.column_stack([db.x0 + c[:, 1] * 40 * KAYMA_GSD, db.y0 - c[:, 0] * 40 * KAYMA_GSD])
    en = en[(en[:, 0] > s[0]) & (en[:, 0] < s[2]) & (en[:, 1] > s[1]) & (en[:, 1] < s[3])]
    dogrudan = eb is not None and referans.kullanilabilir(eb)
    u = math.hypot(ba["u_ref_m"], ea["u_ref_m"])
    zincir = referans.kullanilabilir(ba) and referans.kullanilabilir(ea) and u <= referans.U_REF_SINIRI_M
    fark = None
    if dogrudan and zincir:
        fark = round(float(np.median(np.hypot(*(zinciri_tasi([ba, ea], en) - referans.haritaya_tasi(eb, en)).T))), 2)
    yol = "dogrudan" if dogrudan else "zincir" if zincir else "yok"
    return {
        "cift": cift,
        "a": a,
        "b": b,
        "grup": ha["grup"],
        "rol": ha["rol"],
        "tarih_a": ha["drone_tarihi"],
        "tarih_b": hb["drone_tarihi"],
        "yol": yol,
        "u_ref_m": {"dogrudan": eb and eb["u_ref_m"], "zincir": round(u, 3), "yok": None}[yol],
        "iki_yolun_farki_m": fark,
        "halkalar": {"dogrudan": [eb], "zincir": [ba, ea], "yok": []}[yol],
        "b_a_olcumu": {k: ba[k] for k in ("dx_m", "dy_m", "tur", "kullanilan", "guclu_blok", "blok", "u_ref_m")},
    }


def main():
    for c in sys.argv[1:] or CIFTLER:
        yol = CIKTI / c / "referans.json"
        if not yol.exists():
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_text(json.dumps(kur(c)), encoding="utf8")
        r = json.loads(yol.read_text(encoding="utf8"))
        print(c, r["yol"], r["u_ref_m"], "fark", r["iki_yolun_farki_m"], r["b_a_olcumu"], flush=True)
    hepsi = [json.loads(p.read_text(encoding="utf8")) for p in sorted(CIKTI.glob("*/referans.json"))]
    ozet = [{k: v for k, v in r.items() if k != "halkalar"} for r in hepsi]
    temiz = json.loads(json.dumps(ozet).replace("NaN", "null"))
    (KOK / "results/faz5_referans.json").write_text(json.dumps(temiz, indent=1, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    main()
