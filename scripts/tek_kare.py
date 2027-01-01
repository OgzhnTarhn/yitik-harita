"""Konum bulma deneyi: ayni benzetilmis kareler, eski ve guncel haritada, secilen eslestiriciyle.

Kullanim: python scripts/tek_kare.py --eslestirici aliked-lightglue [--tur nokta|ucus] [--ortam temiz|bozuk]
Cikti: veri/sonuc/<tek_kare|ucus>/<ortam>/<eslestirici>/<bolge>.json  (varsa atlanir, yarida kalan kosu surer)
"""

import argparse
import json
import math
import time
import zlib
from pathlib import Path

import numpy as np

import bolge_hazirla
from yitik import aday, eslestir, izgara, referans, yerlesim, yorunge
from yitik.genis_gorus import GenisParca
from yitik.gorunum import gorunum
from yitik.kamera import Kamera, Poz, boz, kare_uret
from yitik.konumla import KareKonumlayici, Olcum

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "veri/gelistirme"
CIKTI = KOK / "veri/sonuc"
KAMERA = Kamera(640, 480, 2 * math.atan(0.65))
KARE_SAYISI, ARALIK_M, YARICAP_M = 60, 20.0, 78.0
UCUS_SAYISI, UCUS_UZUNLUK_M, UCUS_ADIM_M = 3, 800.0, 20.0
ODOMETRI = yorunge.OdometriModeli()


def tohum(*parcalar) -> int:
    return zlib.crc32("|".join(map(str, parcalar)).encode())


def kare_tanimlari(bolge: str, drone: izgara.Raster, adet=KARE_SAYISI):
    """Bolgenin karelerini (gercek poz, olculen poz, bozulma) tekrarlanabilir bicimde uretir."""
    rng = np.random.default_rng(tohum("kare", bolge))
    noktalar = yorunge.kare_noktalari(drone.maske, drone.x0, drone.y0, drone.gsd, YARICAP_M, adet, ARALIK_M, rng)
    liste = []
    for i, (e, n) in enumerate(noktalar):
        egim = np.deg2rad(np.clip(rng.normal(0, 3, 2), -5, 5))
        yaw, h = rng.uniform(0, 2 * math.pi), rng.uniform(80, 120)
        acik, uzak = rng.uniform(0, 2 * math.pi), 200 * math.sqrt(rng.uniform())
        liste.append(
            {
                "no": i,
                "e": float(e),
                "n": float(n),
                "h": h,
                "yaw": yaw,
                "pitch": float(egim[0]),
                "roll": float(egim[1]),
                "olc_yaw": yaw + float(np.deg2rad(np.clip(rng.normal(0, 5), -10, 10))),
                "olc_pitch": float(egim[0] + np.deg2rad(rng.normal(0, 0.7))),
                "olc_roll": float(egim[1] + np.deg2rad(rng.normal(0, 0.7))),
                "olc_h": h * (1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))),
                "on_de": uzak * math.sin(acik),
                "on_dn": uzak * math.cos(acik),
                "bulaniklik": rng.uniform(0, 3),
                "parlaklik": rng.uniform(-20, 20),
                "kontrast": rng.uniform(0.8, 1.2),
                "jpeg": int(rng.integers(60, 96)),
            }
        )
    return liste


def ucus_tanimlari(bolge: str, drone: izgara.Raster, adet=UCUS_SAYISI, ilk=0):
    """Ardisik kareli ucuslar: pusula ve ilk konum hatasi ucus boyunca sabit, ustune odometri kaymasi biner."""
    liste = []
    for u in range(ilk, ilk + adet):
        rng = np.random.default_rng(tohum("ucus", bolge, u))
        yol = yorunge.yorunge_uret(
            drone.maske, drone.x0, drone.y0, drone.gsd, YARICAP_M, UCUS_UZUNLUK_M, UCUS_ADIM_M, rng
        )
        if yol is None:
            continue
        artim = yorunge.odometri_uret(yol, ODOMETRI, rng)
        acik, uzak = rng.uniform(0, 2 * math.pi), 200 * math.sqrt(rng.uniform())
        on = yorunge.yollari_topla(yol[0], artim) - yol + uzak * np.array([math.sin(acik), math.cos(acik)])
        fark = np.gradient(yol, axis=0)
        yonler, h0 = np.arctan2(fark[:, 0], fark[:, 1]), rng.uniform(85, 115)
        pusula, h_olcek = np.clip(rng.normal(0, 4), -8, 8), 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))
        for i, (e, n) in enumerate(yol):
            egim = np.deg2rad(np.clip(rng.normal(0, 3, 2), -5, 5))
            h, yaw = h0 + rng.normal(0, 1.5), float(yonler[i])
            liste.append(
                {
                    "no": len(liste),
                    "ucus": u,
                    "adim": i,
                    "e": float(e),
                    "n": float(n),
                    "h": h,
                    "yaw": yaw,
                    "pitch": float(egim[0]),
                    "roll": float(egim[1]),
                    "olc_yaw": yaw + float(np.deg2rad(pusula + rng.normal(0, 1))),
                    "olc_pitch": float(egim[0] + np.deg2rad(rng.normal(0, 0.7))),
                    "olc_roll": float(egim[1] + np.deg2rad(rng.normal(0, 0.7))),
                    "olc_h": h * h_olcek,
                    "on_de": float(on[i, 0]),
                    "on_dn": float(on[i, 1]),
                    "artim": artim[i - 1].tolist() if i else [0.0, 0.0],  # bir onceki kareden bu kareye
                    "bulaniklik": rng.uniform(0, 3),
                    "parlaklik": rng.uniform(-20, 20),
                    "kontrast": rng.uniform(0.8, 1.2),
                    "jpeg": int(rng.integers(60, 96)),
                }
            )
    return liste


def kare_yap(t, drone, ortam):
    kare, oran = kare_uret(
        drone.rgb,
        drone.maske,
        drone.x0,
        drone.y0,
        drone.gsd,
        KAMERA,
        Poz(t["e"], t["n"], t["h"], t["yaw"], t["pitch"], t["roll"]),
    )
    rng = np.random.default_rng(tohum("boz", t["no"], round(t["e"], 1)))
    if ortam == "temiz":
        return boz(kare, rng, t["bulaniklik"], t["parlaklik"], t["kontrast"], t["jpeg"]), oran
    return boz(kare, rng, 14 + 2 * t["bulaniklik"], -70 + t["parlaklik"], 0.45 * t["kontrast"], 20), oran


def konum_sozluk(k):
    if k is None:
        return None
    return {
        "e": float(k.e),
        "n": float(k.n),
        "h": float(k.h),
        "yaw": float(k.yaw),
        "ic": int(k.ic_sayisi),
        "ic_orani": float(k.ic_orani),
        "rms": float(k.rms_m),
        "yayilim": float(k.yayilim),
    }


def dizin_al(klasor: Path, rol: str, harita, tanimlayici, arama: str = "ozet"):
    """Haritanin arama dizini; bir kez hesaplanir, bolge klasorunde saklanir."""
    ad, sinif = {"ozet": ("dizin", aday.HaritaDizini), "yerlesim": ("yerlesim", yerlesim.YerlesimDizini)}[arama]
    yol = klasor / f"{ad}_{rol}.npz"
    if yol.exists():
        return sinif.yukle(yol, harita, tanimlayici)
    dizin = sinif(harita, tanimlayici)
    dizin.kaydet(yol)
    return dizin


def harita_kos(motor: KareKonumlayici, kareler, goruntuler, bilgi: dict, artimlar=None) -> list[dict]:
    """Kareleri tek bir haritada konumlar; bilgi: haritanin olculmus kaymasi, artimlar: genis gorus icin olculen yol."""
    dizin = motor.dizin
    satirlar = []
    for i, (t, (kare, _)) in enumerate(zip(kareler, goruntuler, strict=True)):
        gercek = referans.haritaya_tasi(bilgi, [t["e"], t["n"]])  # referans kaymasi duzeltilmis
        olcum = Olcum(
            t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], gercek + np.array([t["on_de"], t["on_dn"]])
        )
        bas = time.perf_counter()
        s = motor.konumla(kare, olcum, artimlar[i] if artimlar else None)
        sure = time.perf_counter() - bas
        en = s.en_iyi
        hata = None if en is None else float(np.hypot(en.konum.e - gercek[0], en.konum.n - gercek[1]))
        parca = None if en is None else aday.parca_kes(dizin.raster, [en.konum.e, en.konum.n], dizin.parca_m, dizin.gsd)
        satirlar.append(
            {
                "no": t["no"],
                "harita_gorunum": None if en is None else {k: round(v, 4) for k, v in gorunum(parca[0]).items()},
                "gercek": gercek.tolist(),
                "hata": hata,
                "sure_s": round(sure, 4),
                "ozellik": {k: float(v) for k, v in s.ozellikler().items()},
                "adaylar": [
                    {
                        "merkez": [float(x) for x in a.merkez],
                        "skor": float(a.aday_skoru),
                        "eslesme": int(a.eslesme_sayisi),
                        "konum": konum_sozluk(a.konum),
                    }
                    for a in s.adaylar
                ],
            }
        )
    return satirlar


def bolge_kos(bolge, eslestirici, tanimlayici, ortam, roller, adet, tur, olculemeyen=False, ilk_ucus=0, arama="ozet",
              ucus_adet=UCUS_SAYISI):  # fmt: skip
    klasor = VERI / bolge
    haz = json.loads((klasor / "hazirlik.json").read_text(encoding="utf8"))
    drone = izgara.oku(klasor / "drone.tif")
    kareler = ucus_tanimlari(bolge, drone, ucus_adet, ilk_ucus) if tur == "ucus" else kare_tanimlari(bolge, drone, adet)
    cikti = {
        "bolge": bolge,
        "grup": haz["grup"],
        "rol": haz["rol"],
        "eslestirici": eslestirici.ad,
        "ortam": ortam,
        "haritalar": haz["haritalar"],
        "kareler": kareler,
        "sonuclar": {},
    }
    goruntuler = [kare_yap(t, drone, ortam) for t in kareler]
    for t, (kare, oran) in zip(kareler, goruntuler, strict=True):
        t["gecerli_oran"] = round(float(oran), 4)
        t["gorunum"] = {k: round(v, 4) for k, v in gorunum(kare).items()}
    if roller and "oz" in roller:  # ucusun kendi mozaigi: ideal guncel harita, neden ayriminda karsit durum
        haz["haritalar"]["oz"] = {"dx_m": 0.0, "dy_m": 0.0, "u_ref_m": 0.0, "kullanilan": 99, "guclu_blok": 99}
        izgara.yaz(klasor / "harita_oz.tif", bolge_hazirla.kucult(drone, bolge_hazirla.HARITA_GSD))
    del drone
    for rol, bilgi in haz["haritalar"].items():
        if roller and rol not in roller:
            continue
        if referans.kullanilabilir(bilgi) == olculemeyen:
            continue
        if olculemeyen:  # ADR 0002 ikincil cozumleme: kayma sifir sayilir, yalniz 50 m ustu hata yanlis sayilir
            bilgi = {"dx_m": 0.0, "dy_m": 0.0}
        harita = izgara.oku(klasor / f"harita_{rol}.tif")
        dizin = dizin_al(klasor, rol, harita, tanimlayici, arama)
        genis = artimlar = None
        if tur == "ucus" and arama == "yerlesim":
            from goruntu_hareket import olculen_artimlar

            genis = GenisParca(dizin.gsd)
            artimlar = olculen_artimlar(bolge, kareler, "" if klasor.parent.name == "gelistirme" else "_yenibolge")
        motor = KareKonumlayici(KAMERA, eslestirici, dizin, genis=genis)
        cikti["sonuclar"][rol] = harita_kos(motor, kareler, goruntuler, bilgi, artimlar)
    return cikti


def main():
    global VERI
    p = argparse.ArgumentParser()
    p.add_argument("--eslestirici", required=True)
    p.add_argument("--bolge", nargs="*")
    p.add_argument("--roller", nargs="*")
    p.add_argument("--ortam", default="temiz", choices=["temiz", "bozuk"])
    p.add_argument("--tur", default="nokta", choices=["nokta", "ucus"])
    p.add_argument("--adet", type=int, default=KARE_SAYISI)
    p.add_argument("--ek", default="", help="cikti klasorune ek ad (deneme kosulari icin)")
    p.add_argument("--ilk-ucus", type=int, default=0, help="ilk ucus numarasi; yeni numara yeni yorunge demek")
    p.add_argument("--ucus-adet", type=int, default=UCUS_SAYISI, help="bolge basina ucus")
    p.add_argument("--arama", default="ozet", choices=["ozet", "yerlesim"], help="yerlesim: ADR 0023")
    p.add_argument("--veri", default="gelistirme", help="veri/ altindaki bolge klasoru; yeni: ADR 0019 bolgeleri")
    p.add_argument("--olculemeyen", action="store_true", help="yalniz referansi olculemeyen haritalar")
    a = p.parse_args()
    if a.olculemeyen:
        a.ek += "_olculemeyen"
    if a.arama != "ozet":
        a.ek += f"_{a.arama}"
    if a.veri != VERI.name:
        VERI, a.ek = KOK / "veri" / a.veri, f"{a.ek}_{a.veri}bolge"
    bolgeler = a.bolge or sorted(q.parent.name for q in VERI.glob("*/hazirlik.json"))
    klasor = CIKTI / ("ucus" if a.tur == "ucus" else "tek_kare") / a.ortam / (a.eslestirici + a.ek)
    klasor.mkdir(parents=True, exist_ok=True)
    kalan = [b for b in bolgeler if not (klasor / f"{b}.json").exists()]
    if not kalan:
        return
    e, d = eslestir.eslestirici_yap(a.eslestirici), aday.DinoTanimlayici()
    for b in kalan:
        bas = time.time()
        s = bolge_kos(b, e, d, a.ortam, a.roller, a.adet, a.tur, a.olculemeyen, a.ilk_ucus, a.arama, a.ucus_adet)
        (klasor / f"{b}.json").write_text(json.dumps(s), encoding="utf8")
        ozet = {}
        for rol, L in s["sonuclar"].items():
            h = np.array([np.inf if x["hata"] is None else x["hata"] for x in L])
            ozet[rol] = f"basari25={np.mean(h <= 25):.2f} medyan={np.median(h):.1f}"
        print(b, len(s["kareler"]), "kare", ozet, f"{time.time() - bas:.0f}s", flush=True)


if __name__ == "__main__":
    main()
