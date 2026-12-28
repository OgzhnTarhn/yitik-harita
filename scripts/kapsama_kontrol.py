"""Faz 0: OpenAerialMap drone mozaigi ile Maxar afet oncesi goruntunun gercek ortusmesini olcer.

Yalniz kapsama, cozunurluk ve bulut bakar; konum bulma yontemi calistirmaz.
Kullanim: uv run python scripts/kapsama_kontrol.py [--indir]
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

KOK = Path(__file__).resolve().parents[1]
KATALOG = KOK / "veri/maxar-katalog/datasets/Kahramanmaras-turkey-earthquake-23.tsv"
BOLGELER = {
    "defne-elektrik": "63eb78a0ca43600005f4d920",
    "turunclu-armutlu": "63eb829fca43600005f4d927",
    "narlica-ortaokul": "63eb85eeca43600005f4d92d",
    "narlica": "63eb83f7ca43600005f4d92a",
    "hatay-ucus1": "63f21e8c525f0700077ed4e4",
    "kahramanmaras-stadyum": "63eb7f38ca43600005f4d924",
    "islahiye": "63eef9a4525f0700077ed49a",
    "osmaniye": "640e3d2dc2655600066c2a56",
}
IZGARA_M = 0.5
PAY_M = 400.0


def drone_kayitlari():
    veri = json.loads((KOK / "veri/oam_meta.json").read_text(encoding="utf8"))["results"]
    ters = {v: k for k, v in BOLGELER.items()}
    return {ters[r["_id"]]: r for r in veri if r["_id"] in ters}


def maxar_kareleri(sinir, epsg):
    """Kutuyla kesisen, 6 Subat 2023 oncesi Maxar karelerini tarihe gore toplar."""
    gunler = {}
    with open(KATALOG, encoding="utf8") as f:
        for s in csv.DictReader(f, delimiter="\t"):
            if s["datetime"] >= "2023-02-06" or int(s["proj:epsg"]) != epsg:
                continue
            x0, y0, x1, y1 = map(float, s["proj:bbox"].split(","))
            if x0 < sinir[2] and x1 > sinir[0] and y0 < sinir[3] and y1 > sinir[1]:
                gunler.setdefault(s["datetime"][:10], []).append(s)
    return gunler


def yerel(url, ad=None):
    """Dosya scripts/indir.sh ile indirilmisse yerel yolu, yoksa adresin kendisini verir."""
    yol = KOK / "veri/sakli/ham" / (url.split("/ard/")[1].replace("/", "_") if "/ard/" in url else f"{ad}.tif")
    return str(yol) if Path(f"{yol}.tamam").exists() else url


def oku(url, epsg, sinir, bant=3):
    """Kaynagi ortak izgaraya (EPSG, 0.5 m) okur. Donen: HxWx3 uint8 ve gecerlilik maskesi."""
    en = int(round((sinir[2] - sinir[0]) / IZGARA_M))
    boy = int(round((sinir[3] - sinir[1]) / IZGARA_M))
    donusum = from_origin(sinir[0], sinir[3], IZGARA_M, IZGARA_M)
    with rasterio.open(url) as k:
        with WarpedVRT(
            k,
            crs=f"EPSG:{epsg}",
            transform=donusum,
            width=en,
            height=boy,
            resampling=Resampling.average,
            add_alpha=k.count == 3,
        ) as v:
            d = v.read(list(range(1, bant + 1)))
            maske = v.dataset_mask() > 0
    d = np.moveaxis(d, 0, -1)
    return d, maske & (d.sum(-1) > 0)


def olc(ad, kayit, indir):
    b = kayit["bbox"]
    epsg = 32636 if (b[0] + b[2]) / 2 < 36 else 32637
    tr = Transformer.from_crs(4326, epsg, always_xy=True)
    xs, ys = tr.transform([b[0], b[2], b[0], b[2]], [b[1], b[1], b[3], b[3]])
    sinir = (np.floor(min(xs)) - PAY_M, np.floor(min(ys)) - PAY_M, np.ceil(max(xs)) + PAY_M, np.ceil(max(ys)) + PAY_M)
    drone, dm = oku(yerel(kayit["uuid"], ad), epsg, sinir)
    sonuc = {
        "bolge": ad,
        "oam_id": kayit["_id"],
        "lisans": kayit["properties"].get("license"),
        "drone_tarihi": kayit["acquisition_end"][:10],
        "drone_gsd_m": round(kayit["gsd"], 3),
        "epsg": epsg,
        "drone_alani_ha": round(dm.sum() * IZGARA_M**2 / 1e4, 1),
        "oncesi": [],
    }
    klasor = KOK / "veri/sakli/turkiye" / ad
    for gun, kareler in sorted(maxar_kareleri(sinir, epsg).items()):
        harita = np.zeros_like(drone)
        hm = np.zeros(dm.shape, bool)
        for s in kareler:
            d, m = oku(yerel(s["visual"]), epsg, sinir)
            yeni = m & ~hm
            harita[yeni], hm = d[yeni], hm | m
        parlak = harita.min(-1) > 235
        sonuc["oncesi"].append(
            {
                "tarih": gun,
                "gsd_m": float(kareler[0]["gsd"]),
                "katalog": sorted({s["catalog_id"] for s in kareler}),
                "bakis_acisi": float(kareler[0]["view:off_nadir"]),
                "kare_bulut_yuzde": max(float(s["tile:clouds_percent"]) for s in kareler),
                "ortusme_orani": round(float((dm & hm).sum() / max(dm.sum(), 1)), 4),
                "ortusme_ha": round(float((dm & hm).sum()) * IZGARA_M**2 / 1e4, 1),
                "parlak_piksel_orani": round(float((parlak & dm & hm).sum() / max((dm & hm).sum(), 1)), 4),
            }
        )
        if indir:
            yaz(klasor / f"harita_{gun}.tif", harita, hm, epsg, sinir)
    if indir:
        yaz(klasor / "drone_050.tif", drone, dm, epsg, sinir)
    return sonuc


def yaz(yol, rgb, maske, epsg, sinir):
    yol.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        yol,
        "w",
        driver="GTiff",
        width=rgb.shape[1],
        height=rgb.shape[0],
        count=4,
        dtype="uint8",
        crs=f"EPSG:{epsg}",
        compress="deflate",
        tiled=True,
        transform=from_origin(sinir[0], sinir[3], IZGARA_M, IZGARA_M),
    ) as c:
        c.write(np.moveaxis(rgb, -1, 0), [1, 2, 3])
        c.write(maske.astype("uint8") * 255, 4)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--indir", action="store_true")
    p.add_argument("--bolge", nargs="*")
    p.add_argument("--izgara", type=float, default=0.5, help="metre; buyuk bolgede kapsama icin kaba izgara")
    a = p.parse_args()
    global IZGARA_M
    IZGARA_M = a.izgara
    kayit = drone_kayitlari()
    adlar = a.bolge or list(BOLGELER)
    cikti = [olc(ad, kayit[ad], a.indir) for ad in adlar]
    for r in cikti:  # bolge basina dosya: bolgeler ayri sureclerde calisabilsin
        hedef = KOK / "results/faz0_kapsama" / f"{r['bolge']}.json"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf8")
    for r in cikti:
        print(
            r["bolge"],
            r["drone_alani_ha"],
            "ha",
            [(o["tarih"], o["ortusme_orani"], o["kare_bulut_yuzde"], o["parlak_piksel_orani"]) for o in r["oncesi"]],
        )


if __name__ == "__main__":
    main()
