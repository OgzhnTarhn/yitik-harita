"""Degisen alanlari ve onaylanan drone goruntusunu baska programlarin actigi bicimlerde yazar (GeoJSON, COG).

Yalniz drone pikselleri yazilir; eski uydu haritasinin lisansi ticari kullanima kapalidir.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import rasterio.features
import rasterio.shutil
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from yitik.izgara import Raster


def _dereceye(epsg: int) -> Transformer:
    return Transformer.from_crs(epsg, 4326, always_xy=True)


def alanlar_geojson(onarimlar: list[dict[str, Any]], etiket: np.ndarray, taban: Raster) -> dict[str, Any]:
    """Her onarim alaninin gercek siniri, olculeri ve karari; koordinatlar boylam, enlem (RFC 7946)."""
    donusum, derece = from_origin(taban.x0, taban.y0, taban.gsd, taban.gsd), _dereceye(taban.epsg)
    parcalar: dict[int, list] = {}
    for sekil, kod in rasterio.features.shapes(etiket.astype(np.int16), mask=etiket > 0, transform=donusum):
        halkalar = [[[round(v, 7) for v in derece.transform(*n)] for n in halka] for halka in sekil["coordinates"]]
        parcalar.setdefault(int(kod), []).append(halkalar)
    ozellikler = []
    for kod, o in enumerate(onarimlar, 1):
        if kod not in parcalar:
            continue
        ozellikler.append(
            {
                "type": "Feature",
                "id": o["id"],
                "geometry": {"type": "MultiPolygon", "coordinates": parcalar[kod]},
                "properties": {
                    "alan": o["id"],
                    "karar": o["durum"],
                    "karar_zamani": o["zaman"],
                    "buyukluk_ha": o["alanHa"],
                    "eski_haritayla_uyum": o["uyum"],
                    "goren_kare": o["kareSayisi"],
                    "en_buyuk_konum_siniri_m": o["enKotuSinir"],
                    "ucus_tarihi": o["ucusTarihi"],
                },
            }
        )
    return {"type": "FeatureCollection", "name": "yitik-harita-degisen-alanlar", "features": ozellikler}


def drone_kirp(rgb: np.ndarray, maske: np.ndarray, taban: Raster) -> Raster:
    """Maskenin sinir kutusuna kirpilmis goruntu; maske disi sifirdir."""
    satir, sutun = np.flatnonzero(maske.any(1)), np.flatnonzero(maske.any(0))
    if not len(satir):
        raise ValueError("Disa aktarilacak onayli alan yok.")
    r, c = slice(satir[0], satir[-1] + 1), slice(sutun[0], sutun[-1] + 1)
    m = maske[r, c]
    x0, y0 = taban.x0 + c.start * taban.gsd, taban.y0 - r.start * taban.gsd
    return Raster(np.where(m[..., None], rgb[r, c], 0).astype(np.uint8), m, x0, y0, taban.gsd, taban.epsg)


def cog_bayt(r: Raster) -> bytes:
    """Bulut icin duzenlenmis GeoTIFF; bos yerler dosyanin kendi maskesinde."""
    boy, en = r.maske.shape
    bilgi = {"driver": "GTiff", "height": boy, "width": en, "count": 3, "dtype": "uint8", "crs": f"EPSG:{r.epsg}",
             "transform": from_origin(r.x0, r.y0, r.gsd, r.gsd), "photometric": "RGB"}  # fmt: skip
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True), MemoryFile() as ham, MemoryFile(ext=".tif") as cog:
        with ham.open(**bilgi) as d:
            d.write(np.moveaxis(r.rgb, 2, 0))
            d.write_mask(r.maske)
        with ham.open() as d:
            rasterio.shutil.copy(d, cog.name, driver="COG", compress="DEFLATE", predictor="YES", overviews="AUTO")
        return cog.read()


def goruntu_bilgisi(r: Raster, bolge: str, tarih: str, atif: str) -> dict[str, Any]:
    """OpenAerialMap yukleme formunun istedigi alanlar; yukleme yapilmaz, yalniz hazirlanir."""
    boy, en = r.maske.shape
    derece = _dereceye(r.epsg)
    kutu = derece.transform_bounds(r.x0, r.y0 - boy * r.gsd, r.x0 + en * r.gsd, r.y0)
    return {
        "title": f"{bolge}, onaylanan harita onarımı",
        "provider": atif,
        "license": "CC BY 4.0",
        "platform": "uav",
        "sensor": "Simülasyon: kareler drone mozaiğinden üretildi, renkleri eski haritaya uyduruldu",
        "acquisition_start": tarih,
        "acquisition_end": tarih,
        "gsd_m": r.gsd,
        "bbox": [round(v, 7) for v in kutu],
    }
