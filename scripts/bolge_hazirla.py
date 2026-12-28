"""Bir gelistirme bolgesini ortak izgaraya koyar ve drone ile harita arasindaki kaymayi eslestiricisiz olcer.

Kullanim: python scripts/bolge_hazirla.py <bolge>   (her bolge ayri surecte calissin)
Cikti: veri/gelistirme/<bolge>/{drone.tif, harita_<rol>.tif, hazirlik.json}
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from yitik import izgara, kayma

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "veri/gelistirme"
DRONE_GSD, HARITA_GSD, KAYMA_GSD = 0.15, 0.30, 0.50
PAY_M = 480.0
SINAMA_KAYMALARI = (1.0, 3.0, 5.0, 10.0)


def kucult(r: izgara.Raster, gsd: float) -> izgara.Raster:
    """Rasteri alan ortalamasiyla kabalastirir; sol ust kose korunur."""
    en, boy = round(r.rgb.shape[1] * r.gsd / gsd), round(r.rgb.shape[0] * r.gsd / gsd)
    rgb = cv2.resize(r.rgb, (en, boy), interpolation=cv2.INTER_AREA)
    maske = cv2.resize(r.maske.astype("uint8") * 255, (en, boy), interpolation=cv2.INTER_AREA) > 250
    return izgara.Raster(rgb, maske, r.x0, r.y0, gsd, r.epsg)


def tarihler(klasor: Path):
    g = defaultdict(list)
    for p in sorted((klasor / "ham").glob("harita_*.tif")):
        g[p.name.split("_")[1]].append(p)
    return g


def rolleri_sec(adaylar, olay_tarihi):
    """adaylar: {tarih: (dolu, parlak, gri)}. eski ve guncel: olaydan hemen onceki, en son."""
    iyi = {t: v for t, v in adaylar.items() if v[0] >= 0.9 and v[1] <= 0.25}

    def renkli_varsa(tarihler):  # tek renkli cekim ancak renklisi yoksa kullanilir; renk farki degisimle karismasin
        return [t for t in tarihler if not iyi[t][2]] or tarihler

    once = renkli_varsa(sorted(t for t in iyi if olay_tarihi is None or t < olay_tarihi))
    sonra = renkli_varsa(sorted(t for t in iyi if olay_tarihi is not None and t >= olay_tarihi))
    rol = {}
    if once:
        rol["eski"] = once[-1]
        if len(once) > 1:
            rol["cok_eski"] = once[0]
    if sonra:
        rol["guncel"] = sonra[-1]
    return rol


def main():
    p = argparse.ArgumentParser()
    p.add_argument("bolge")
    a = p.parse_args()
    tanim = {b["ad"]: b for b in json.loads((KOK / "configs/gelistirme_bolgeleri.json").read_text(encoding="utf8"))}
    b = tanim[a.bolge]
    klasor = VERI / a.bolge
    k = b["kutu"]
    epsg = izgara.utm_epsg((k[0] + k[2]) / 2, (k[1] + k[3]) / 2)
    from pyproj import Transformer

    t = Transformer.from_crs(4326, epsg, always_xy=True)
    xs, ys = t.transform([k[0], k[2], k[0], k[2]], [k[1], k[1], k[3], k[3]])
    ic = (min(xs), min(ys), max(xs), max(ys))
    dis = (ic[0] - PAY_M, ic[1] - PAY_M, ic[2] + PAY_M, ic[3] + PAY_M)

    drone = izgara.oku_ortak([klasor / "ham/drone.tif"], epsg, ic, DRONE_GSD)
    # Mozaik kenarindaki yirtik ve seyrek parcalari at
    cekirdek = np.ones((21, 21), np.uint8)
    drone.maske = cv2.erode(cv2.morphologyEx(drone.maske.astype("uint8"), cv2.MORPH_CLOSE, cekirdek), cekirdek) > 0
    izgara.yaz(klasor / "drone.tif", drone)
    kaba_drone = kucult(drone, KAYMA_GSD)

    drone_sinir, drone_ha = drone.sinir, round(float(drone.maske.sum()) * DRONE_GSD**2 / 1e4, 1)
    del drone

    # Tarih secimi kaba cozunurlukte yapilir; tam cozunurlukte ayni anda tek harita bellekte durur
    adaylar, gunler = {}, tarihler(klasor)
    for gun, dosyalar in gunler.items():
        orta = izgara.oku_ortak(dosyalar, epsg, drone_sinir, 1.0)
        dolu = float(orta.maske.mean())
        parlak = float((orta.rgb.min(-1) > 225)[orta.maske].mean()) if orta.maske.any() else 1.0
        gri = bool(orta.maske.any() and np.ptp(orta.rgb[orta.maske].astype("int16"), axis=1).max() == 0)
        adaylar[gun] = (round(dolu, 4), round(parlak, 4), gri)
    roller = rolleri_sec(adaylar, b.get("olay_tarihi"))

    sonuc = {
        "bolge": a.bolge,
        "grup": b["grup"],
        "rol": b["rol"],
        "epsg": epsg,
        "olay_tarihi": b.get("olay_tarihi"),
        "drone_tarihi": b["drone_tarihi"],
        "drone_alani_ha": drone_ha,
        "tarih_adaylari": adaylar,
        "haritalar": {},
    }
    for rol, gun in roller.items():
        h = izgara.oku_ortak(gunler[gun], epsg, dis, HARITA_GSD)
        izgara.yaz(klasor / f"harita_{rol}.tif", h)
        kaba = kucult(h, KAYMA_GSD).kes(*kaba_drone.sinir)
        en = min(kaba.rgb.shape[1], kaba_drone.rgb.shape[1])
        boy = min(kaba.rgb.shape[0], kaba_drone.rgb.shape[0])
        # iki izgara ayni sinira kesildi; kalan alt piksel farki koselerden hesaba katilir
        fark = (kaba.x0 - kaba_drone.x0, kaba.y0 - kaba_drone.y0)
        d, m = kaba_drone.rgb[:boy, :en], kaba_drone.maske[:boy, :en]
        h_rgb, h_m = kaba.rgb[:boy, :en], kaba.maske[:boy, :en]

        def olc(harita_rgb, adim_m):
            return kayma.bolge_kaymasi(
                d,
                harita_rgb,
                m,
                h_m,
                KAYMA_GSD,
                kaba_drone.x0,
                kaba_drone.y0,
                adim_m=adim_m,  # noqa: B023
            )

        adim_m = 100.0
        r = olc(h_rgb, adim_m)
        if r.blok_sayisi < 12:  # kucuk bolgede uzlasma sayilabilsin diye bloklar sik dizilir
            adim_m = 40.0
            r = olc(h_rgb, adim_m)
        sinama = []
        for s in SINAMA_KAYMALARI:  # aracin kendisini sina: haritayi bilinen kadar kaydir, farki geri bul
            M = np.float32([[1, 0, s / KAYMA_GSD], [0, 1, -s / KAYMA_GSD]])  # doguya ve kuzeye s metre
            kay = cv2.warpAffine(h_rgb, M, (en, boy), borderMode=cv2.BORDER_REFLECT)
            q = olc(kay, adim_m)
            sinama.append(round(float(np.hypot(q.dx_m - r.dx_m - s, q.dy_m - r.dy_m - s)), 3))
        # u_ref yalniz uzlasan bloklardan gelir ve iyimserdir; butun guclu bloklarin dagilimi da yazilir
        guclu = [q for q in r.bloklar if q["tepe_orani"] >= 1.15 and np.isfinite(q["dx"])]
        uzak = [float(np.hypot(q["dx"] - r.dx_m, q["dy"] - r.dy_m)) for q in guclu]
        sonuc["haritalar"][rol] = {
            "guclu_blok": len(guclu),
            "guclu_medyan_uzaklik_m": round(float(np.median(uzak)), 3) if uzak else None,
            "guclu_5m_ici_oran": round(float(np.mean(np.array(uzak) <= 5)), 3) if uzak else None,
            "bloklar": [
                [round(q["e"]), round(q["n"]), round(q["dx"], 2), round(q["dy"], 2), round(q["tepe_orani"], 2)]
                for q in guclu
            ],
            "tarih": gun,
            "gri": adaylar[gun][2],
            "dx_m": round(float(r.dx_m + fark[0]), 3),
            "dy_m": round(float(r.dy_m + fark[1]), 3),
            "blok": r.blok_sayisi,
            "blok_adimi_m": adim_m,
            "kullanilan": r.kullanilan,
            "u_ref_m": round(float(r.artik_p90_m), 3),
            "sinama_kaymasi_m": list(SINAMA_KAYMALARI),
            "sinama_hatasi_m": sinama,
        }
    (klasor / "hazirlik.json").write_text(json.dumps(sonuc, indent=1), encoding="utf8")
    print(
        a.bolge,
        sonuc["drone_alani_ha"],
        "ha",
        {
            r: (v["tarih"], v["dx_m"], v["dy_m"], v["kullanilan"], v["blok"], v["u_ref_m"], v["sinama_hatasi_m"])
            for r, v in sonuc["haritalar"].items()
        },
    )


if __name__ == "__main__":
    main()
