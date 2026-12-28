"""Ortak UTM raster izgarasi, donusum ve GeoTIFF okuma-yazma araclari."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import calculate_default_transform, transform_bounds

from yitik import kilit


@dataclass
class Raster:
    """UTM izgarasinda RGB goruntu ve gecerlilik maskesini tutar."""

    rgb: np.ndarray
    maske: np.ndarray
    x0: float
    y0: float
    gsd: float
    epsg: int

    @property
    def sinir(self) -> tuple[float, float, float, float]:
        """Rasterin (xmin, ymin, xmax, ymax) dunya sinirlarini dondurur."""
        yukseklik, genislik = self.rgb.shape[:2]
        xmin = self.x0
        ymax = self.y0
        xmax = self.x0 + genislik * self.gsd
        ymin = self.y0 - yukseklik * self.gsd
        return (xmin, ymin, xmax, ymax)

    def piksel(self, en: np.ndarray) -> np.ndarray:
        """Dunya (E, N) koordinatlarini piksel merkezi (col, row) degerlerine cevirir."""
        en_dizi = np.asarray(en, dtype=np.float64)
        sutun = (en_dizi[..., 0] - self.x0) / self.gsd - 0.5
        satir = (self.y0 - en_dizi[..., 1]) / self.gsd - 0.5
        return np.stack([sutun, satir], axis=-1)

    def dunya(self, colrow: np.ndarray) -> np.ndarray:
        """Piksel merkezi (col, row) degerlerini dunya (E, N) koordinatlarina cevirir."""
        cr = np.asarray(colrow, dtype=np.float64)
        dogu = self.x0 + (cr[..., 0] + 0.5) * self.gsd
        kuzey = self.y0 - (cr[..., 1] + 0.5) * self.gsd
        return np.stack([dogu, kuzey], axis=-1)

    def kes(self, xmin: float, ymin: float, xmax: float, ymax: float) -> Raster:
        """Verilen sinirlara gore kopyasiz, tam piksele hizali alt raster dondurur."""
        yukseklik, genislik = self.rgb.shape[:2]
        sutun0 = max(0, min(genislik, int(math.floor((xmin - self.x0) / self.gsd))))
        sutun1 = max(sutun0, min(genislik, int(math.ceil((xmax - self.x0) / self.gsd))))
        satir0 = max(0, min(yukseklik, int(math.floor((self.y0 - ymax) / self.gsd))))
        satir1 = max(satir0, min(yukseklik, int(math.ceil((self.y0 - ymin) / self.gsd))))
        yeni_x0 = self.x0 + sutun0 * self.gsd
        yeni_y0 = self.y0 - satir0 * self.gsd
        return Raster(
            rgb=self.rgb[satir0:satir1, sutun0:sutun1],
            maske=self.maske[satir0:satir1, sutun0:sutun1],
            x0=yeni_x0,
            y0=yeni_y0,
            gsd=self.gsd,
            epsg=self.epsg,
        )


def utm_epsg(lon: float, lat: float) -> int:
    """Boylam ve enlem icin uygun WGS84 UTM EPSG kodunu hesaplar."""
    dilim = int(math.floor((lon + 180.0) / 6.0)) % 60 + 1
    taban = 32600 if lat >= 0.0 else 32700
    return taban + dilim


def oku_ortak(
    yollar: Sequence[str | Path],
    epsg: int,
    sinir: tuple[float, float, float, float],
    gsd: float,
) -> Raster:
    """Birden fazla GeoTIFF dosyasini ortak bir UTM izgarasinda birlestirir."""
    guvenli_yollar = [kilit.denetle(yol) for yol in yollar]

    xmin_ham, ymin_ham, xmax_ham, ymax_ham = sinir
    x0 = math.floor(xmin_ham / gsd) * gsd
    y0 = math.ceil(ymax_ham / gsd) * gsd
    genislik = max(0, int(math.ceil((xmax_ham - x0) / gsd)))
    yukseklik = max(0, int(math.ceil((y0 - ymin_ham) / gsd)))
    xmax_izgara = x0 + genislik * gsd
    ymin_izgara = y0 - yukseklik * gsd

    rgb = np.zeros((yukseklik, genislik, 3), dtype=np.uint8)
    maske = np.zeros((yukseklik, genislik), dtype=bool)
    if genislik == 0 or yukseklik == 0:
        return Raster(rgb=rgb, maske=maske, x0=x0, y0=y0, gsd=gsd, epsg=epsg)

    hedef_crs = CRS.from_epsg(epsg)
    hedef_donusum = from_origin(x0, y0, gsd, gsd)

    for yol in guvenli_yollar:
        if maske.all():
            break
        with rasterio.open(yol) as kaynak:
            kaynak_sinir = transform_bounds(kaynak.crs, hedef_crs, *kaynak.bounds, densify_pts=21)
            k_xmin, k_ymin, k_xmax, k_ymax = kaynak_sinir
            if k_xmax <= x0 or k_xmin >= xmax_izgara or k_ymax <= ymin_izgara or k_ymin >= y0:
                continue

            varsayilan_donusum, _, _ = calculate_default_transform(
                kaynak.crs, hedef_crs, kaynak.width, kaynak.height, *kaynak.bounds
            )
            kaynak_gsd = (abs(varsayilan_donusum.a) + abs(varsayilan_donusum.e)) / 2.0
            yeniden_ornekleme = Resampling.average if gsd > kaynak_gsd else Resampling.bilinear

            with WarpedVRT(
                kaynak,
                crs=hedef_crs,
                transform=hedef_donusum,
                width=genislik,
                height=yukseklik,
                resampling=yeniden_ornekleme,
            ) as vrt:
                # Tek renkli (pankromatik) kaynakta tek bant uc kanala kopyalanir; ikinci bant maskedir
                bantlar = [1, 2, 3] if vrt.count >= 3 else [1, 1, 1]
                renk = np.transpose(vrt.read(bantlar), (1, 2, 0))
                renk_u8 = np.clip(renk, 0, 255).astype(np.uint8, copy=False)
                maske_bandi = {2: 2, 4: 4}.get(vrt.count)
                ham_maske = (vrt.read(maske_bandi) > 0) if maske_bandi else (vrt.dataset_mask() > 0)
                gecerli = ham_maske & np.any(renk_u8 > 0, axis=2)
                yazilacak = gecerli & (~maske)
                if np.any(yazilacak):
                    rgb[yazilacak] = renk_u8[yazilacak]
                    maske[yazilacak] = True

    return Raster(rgb=rgb, maske=maske, x0=x0, y0=y0, gsd=gsd, epsg=epsg)


def yaz(yol: str | Path, raster: Raster, kalite: int | None = None) -> Path:
    """Rasteri 256 karolu GeoTIFF yazar: 4 bantli deflate, `kalite` verilirse JPEG ve kayipsiz ic maske."""
    guvenli_yol = kilit.denetle(yol)
    hedef = Path(guvenli_yol)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    yukseklik, genislik = raster.rgb.shape[:2]
    donusum = from_origin(raster.x0, raster.y0, raster.gsd, raster.gsd)
    if kalite is None:
        bicim = {"count": 4, "compress": "deflate"}
    else:
        bicim = {"count": 3, "compress": "jpeg", "photometric": "ycbcr", "jpeg_quality": kalite}
    with (
        rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True),
        rasterio.open(
            hedef,
            "w",
            driver="GTiff",
            height=yukseklik,
            width=genislik,
            dtype="uint8",
            crs=CRS.from_epsg(raster.epsg),
            transform=donusum,
            tiled=True,
            blockxsize=256,
            blockysize=256,
            **bicim,
        ) as ds,
    ):
        ds.write(np.transpose(raster.rgb.astype(np.uint8, copy=False), (2, 0, 1)), [1, 2, 3])
        maske = raster.maske.astype(np.uint8) * 255
        if kalite is None:
            ds.write(maske, 4)
        else:
            ds.write_mask(maske)
    return hedef


def oku(yol: str | Path) -> Raster:
    """GeoTIFF dosyasini kilit denetiminden gecirerek Raster nesnesi olarak okur."""
    guvenli_yol = kilit.denetle(yol)
    with rasterio.open(guvenli_yol) as ds:
        rgb = np.transpose(ds.read([1, 2, 3]), (1, 2, 0)).astype(np.uint8, copy=False)
        maske = (ds.read(4) > 0) if ds.count >= 4 else (ds.dataset_mask() > 0)
        x0 = float(ds.transform.c)
        y0 = float(ds.transform.f)
        gsd = float(abs(ds.transform.a))
        epsg = int(ds.crs.to_epsg())
    return Raster(rgb=rgb, maske=maske, x0=x0, y0=y0, gsd=gsd, epsg=epsg)
