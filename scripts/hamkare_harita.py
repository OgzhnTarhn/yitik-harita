"""Ham kareli Caliterra ucusu icin NAIP (kamu mali) harita penceresi indirir -> veri/hamkare/harita_<yil>.tif"""

import json
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT

from yitik import izgara

KOK = Path(__file__).resolve().parents[1]
MERKEZ, EPSG, YARI_M, GSD = (-98.0897, 30.1712), 32614, 620.0, 0.30
TABAN = "https://naipeuwest.blob.core.windows.net/naip/v002/tx/"
DOSYALAR = {
    "2018": "2018/tx_060cm_2018/30098/m_3009856_sw_14_060_20181114_20190426.tif",
    "2024": "2024/tx_060cm_2024/30098/m_3009856_sw_14_060_20240822.tif",
}


def main():
    jeton = json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"))["token"]
    e, n = Transformer.from_crs(4326, EPSG, always_xy=True).transform(*MERKEZ)
    x0, y0, k = round(e - YARI_M), round(n + YARI_M), round(2 * YARI_M / GSD)
    for yil, yol in DOSYALAR.items():
        with (
            rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"),
            rasterio.open(f"/vsicurl/{TABAN}{yol}?{jeton}") as ds,
            WarpedVRT(
                ds,
                crs=f"EPSG:{EPSG}",
                transform=from_origin(x0, y0, GSD, GSD),
                width=k,
                height=k,
                resampling=Resampling.bilinear,
            ) as vrt,
        ):
            rgb = np.transpose(vrt.read([1, 2, 3]), (1, 2, 0))
        izgara.yaz(KOK / f"veri/hamkare/harita_{yil}.tif", izgara.Raster(rgb, rgb.any(-1), x0, y0, GSD, EPSG))
        print(yil, rgb.shape, round(float(rgb.any(-1).mean()), 3), flush=True)


if __name__ == "__main__":
    main()
