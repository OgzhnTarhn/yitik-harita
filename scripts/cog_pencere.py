"""Uzak bir COG dosyasindan istenen kutuyu, istenen cozunurluge en yakin on izleme katmanindan parca parca okur.

Bitmis ciktilari yeniden indirmez. Kullanim:
  python scripts/cog_pencere.py <url> <cikti.tif> --gsd 0.45 [--kutu batı güney doğu kuzey (WGS84)]
"""

import argparse
import math
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

AYAR = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    GDAL_HTTP_MAX_RETRY="6",
    GDAL_HTTP_RETRY_DELAY="2",
    GDAL_HTTP_TIMEOUT="90",
    CPL_VSIL_CURL_CHUNK_SIZE="524288",
    VSI_CACHE="TRUE",
    GDAL_INGESTED_BYTES_AT_OPEN="65536",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
)


def metre_gsd(k):
    """Kaynagin piksel boyu (m)."""
    a = abs(k.transform.a)
    if k.crs.is_geographic:
        return a * 111320 * math.cos(math.radians((k.bounds.top + k.bounds.bottom) / 2))
    if k.crs.to_epsg() == 3857:
        lat = transform_bounds(k.crs, 4326, *k.bounds)
        return a * math.cos(math.radians((lat[1] + lat[3]) / 2))
    return a


def pencere_indir(url, cikti, gsd, kutu=None, is_parcacigi=8, blok=1024):
    cikti = Path(cikti)
    if cikti.exists():
        return cikti
    cikti.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(**AYAR):
        with rasterio.open(url) as k:
            taban, katmanlar = metre_gsd(k), k.overviews(1)
        uygun = [i for i, f in enumerate(katmanlar) if taban * f <= gsd * 1.05]
        ek = {"overview_level": uygun[-1]} if uygun else {}
        yerel = threading.local()

        def ac():
            if not hasattr(yerel, "k"):
                yerel.k = rasterio.open(url, **ek)
            return yerel.k

        k = ac()
        w = Window(0, 0, k.width, k.height)
        if kutu:
            w = from_bounds(*transform_bounds(4326, k.crs, *kutu), transform=k.transform)
            x0, y0 = max(0, int(w.col_off)), max(0, int(w.row_off))
            x1 = min(k.width, math.ceil(w.col_off + w.width))
            y1 = min(k.height, math.ceil(w.row_off + w.height))
            if x1 <= x0 or y1 <= y0:
                raise ValueError("kutu goruntunun disinda")
            w = Window(x0, y0, x1 - x0, y1 - y0)
        bantlar = list(range(1, min(k.count, 3) + 1))
        parcalar = [
            Window(w.col_off + x, w.row_off + y, min(blok, w.width - x), min(blok, w.height - y))
            for y in range(0, int(w.height), blok)
            for x in range(0, int(w.width), blok)
        ]
        profil = dict(
            driver="GTiff",
            width=int(w.width),
            height=int(w.height),
            count=len(bantlar) + 1,
            dtype="uint8",
            crs=k.crs,
            transform=k.window_transform(w),
            tiled=True,
            blockxsize=256,
            blockysize=256,
            compress="deflate",
            BIGTIFF="IF_SAFER",
        )
        gecici = cikti.with_suffix(f".{os.getpid()}.gecici")
        kilit = threading.Lock()
        with rasterio.open(gecici, "w", **profil) as c:

            def oku(p):
                d = ac().read(bantlar, window=p)
                m = ac().dataset_mask(window=p)
                m = np.where(d.max(0) > 0, m, 0).astype("uint8")
                with kilit:
                    c.write(
                        np.concatenate([d.astype("uint8"), m[None]]),
                        window=Window(p.col_off - w.col_off, p.row_off - w.row_off, p.width, p.height),
                    )

            with ThreadPoolExecutor(is_parcacigi) as h:
                list(h.map(oku, parcalar))
    os.replace(gecici, cikti)
    return cikti


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("cikti")
    p.add_argument("--gsd", type=float, required=True)
    p.add_argument("--kutu", type=float, nargs=4)
    a = p.parse_args()
    print(pencere_indir(a.url, a.cikti, a.gsd, a.kutu))
