"""Gercek karelerdeki konum hatasi arazi egimiyle buyuyor mu -> results/faz20_arazi.json (ADR 0020)

Yukseklik: Copernicus GLO-30 (acik AWS kopyasi); dosyanin yalniz ucus seridine dusen penceresi okunur.
"""

import json
import os

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject
from scipy.stats import spearmanr

from guven_ortak import KOK

SONUC = KOK / "results/faz20_arazi.json"
AD = "Copernicus_DSM_COG_10_N50_00_E007_00_DEM"
URL = f"https://copernicus-dem-30m.s3.amazonaws.com/{AD}/{AD}.tif"
ALAN_M, GSD, PAY_M, KAPI = 160.0, 20.0, 200.0, 1.5


def yukseklik(sinir, epsg: int) -> tuple[np.ndarray, float, float]:
    """Seridin yukseklik izgarasi; bir kez okunup saklanir."""
    yol = KOK / "veri/vpair/calisma/yukseklik.npz"
    if not yol.exists():
        x0, y1 = sinir[0] - PAY_M, sinir[3] + PAY_M
        h = np.zeros((round((y1 - sinir[1] + PAY_M) / GSD), round((sinir[2] + PAY_M - x0) / GSD)), np.float32)
        os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
        with rasterio.open(URL) as d:
            reproject(rasterio.band(d, 1), h, dst_transform=rasterio.transform.from_origin(x0, y1, GSD, GSD),
                      dst_crs=f"EPSG:{epsg}", resampling=Resampling.bilinear)  # fmt: skip
        np.savez(yol, h=h, x0=x0, y1=y1)
    with np.load(yol) as z:
        return z["h"], float(z["x0"]), float(z["y1"])


def egim(h: np.ndarray, x0: float, y1: float, e: float, n: float) -> tuple[float, float]:
    """Karenin gordugu alana oturan duzlemin egimi (yuzde) ve duzlemden artan en buyuk fark (m)."""
    r = round(ALAN_M / 2 / GSD)
    s, c = int((y1 - n) / GSD), int((e - x0) / GSD)
    p = h[s - r : s + r + 1, c - r : c + r + 1]
    v, u = np.mgrid[-r : r + 1, -r : r + 1] * GSD
    a = np.column_stack([u.ravel(), v.ravel(), np.ones(u.size)])
    k = np.linalg.lstsq(a, p.ravel(), rcond=None)[0]
    return 100 * float(np.hypot(k[0], k[1])), float(np.abs(a @ k - p.ravel()).max())


def main():
    kayit = json.loads((KOK / "veri/vpair/calisma/kareler.json").read_text(encoding="utf8"))
    with rasterio.open(KOK / "veri/vpair/calisma/harita.tif") as d:
        h, x0, y1 = yukseklik(d.bounds, d.crs.to_epsg())
    satir = []
    for s in kayit["sonuclar"]["eski"]:
        satir.append((*egim(h, x0, y1, *s["gercek"]), np.nan if s["hata"] is None else s["hata"]))
    e, artik, hata = np.array(satir).T
    dogru = hata <= 25
    sira = np.argsort(np.argsort(e[dogru])) * 3 // dogru.sum()
    ucte = [
        {"egim_yuzde": [round(float(v), 1) for v in np.percentile(e[dogru][sira == i], [0, 100])],
         "medyan_hata_m": round(float(np.median(hata[dogru][sira == i])), 2), "kare": int((sira == i).sum())}
        for i in range(3)
    ]  # fmt: skip
    oran = ucte[2]["medyan_hata_m"] / ucte[0]["medyan_hata_m"]
    sonuc = {
        "kare": len(e), "dogru": int(dogru.sum()), "egim_ortanca": round(float(np.median(e)), 1),
        "egim_en_cok": round(float(e.max()), 1), "duzlemden_fark_en_cok_m": round(float(artik.max()), 1),
        "ucte": ucte, "oran": round(oran, 2), "spearman": round(float(spearmanr(e[dogru], hata[dogru])[0]), 2),
        "bulunamayan_egim_ortanca": round(float(np.median(e[~dogru])), 1), "duzeltme_yazilir": oran >= KAPI,
    }  # fmt: skip
    SONUC.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(sonuc, ensure_ascii=False))


if __name__ == "__main__":
    main()
