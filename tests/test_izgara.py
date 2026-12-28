"""Izgara modulu icin sentetik GeoTIFF testleri."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import rasterio
from pyproj import Transformer
from rasterio.crs import CRS
from rasterio.transform import from_bounds, from_origin

from yitik import izgara, kilit


def _geotiff_yaz(
    yol: Path,
    rgb: np.ndarray,
    maske: np.ndarray | None,
    epsg: int,
    donusum: rasterio.Affine,
) -> Path:
    """Test icin 3 veya 4 bantli GeoTIFF olusturur."""
    yukseklik, genislik = rgb.shape[:2]
    bant_sayisi = 4 if maske is not None else 3
    with rasterio.open(
        yol,
        "w",
        driver="GTiff",
        height=yukseklik,
        width=genislik,
        count=bant_sayisi,
        dtype="uint8",
        crs=CRS.from_epsg(epsg),
        transform=donusum,
    ) as ds:
        ds.write(np.transpose(rgb, (2, 0, 1)), [1, 2, 3])
        if maske is not None:
            ds.write(maske.astype(np.uint8) * 255, 4)
    return yol


def test_piksel_dunya_gidis_donus_ve_utm_epsg() -> None:
    """piksel ve dunya donusumleri birbirinin tersi olmalidir."""
    raster = izgara.Raster(
        rgb=np.zeros((20, 30, 3), dtype=np.uint8),
        maske=np.ones((20, 30), dtype=bool),
        x0=500000.0,
        y0=4100000.0,
        gsd=2.0,
        epsg=32636,
    )
    assert raster.sinir == (500000.0, 4099960.0, 500060.0, 4100000.0)

    ornek_cr = np.array([[0.0, 0.0], [10.0, 5.0], [29.25, 19.75]], dtype=np.float64)
    en = raster.dunya(ornek_cr)
    assert np.allclose(en[0], [500001.0, 4099999.0])
    geri_cr = raster.piksel(en)
    assert np.allclose(geri_cr, ornek_cr, atol=1e-9)

    assert izgara.utm_epsg(29.0, 41.0) == 32635
    assert izgara.utm_epsg(36.5, 37.0) == 32637
    assert izgara.utm_epsg(-58.4, -34.6) == 32721


def test_kes_dunya_koordinatlarini_korur_ve_kopyasizdir() -> None:
    """kes metodu tam piksele hizali kopyasiz gorunum dondurmelidir."""
    rgb = np.arange(40 * 50 * 3, dtype=np.uint8).reshape(40, 50, 3)
    maske = np.ones((40, 50), dtype=bool)
    raster = izgara.Raster(rgb=rgb, maske=maske, x0=1000.0, y0=2000.0, gsd=2.0, epsg=32636)

    alt = raster.kes(1011.0, 1951.0, 1041.0, 1989.0)
    assert np.shares_memory(alt.rgb, raster.rgb)
    assert np.shares_memory(alt.maske, raster.maske)

    alt_cr = np.array([[0.0, 0.0], [3.0, 4.0]], dtype=np.float64)
    alt_en = alt.dunya(alt_cr)
    ana_cr = raster.piksel(alt_en)
    for idx in range(len(alt_cr)):
        c_alt, r_alt = int(alt_cr[idx, 0]), int(alt_cr[idx, 1])
        c_ana, r_ana = int(round(ana_cr[idx, 0])), int(round(ana_cr[idx, 1]))
        assert np.array_equal(alt.rgb[r_alt, c_alt], raster.rgb[r_ana, c_ana])


def test_oku_ortak_4326_renkli_kare_utm_konumu(tmp_path: Path) -> None:
    """EPSG:4326 dosyasindaki renkli kare UTM izgarada bir piksel icinde korunmalidir."""
    lon0, lat0, lon1, lat1 = 36.10, 36.20, 36.12, 36.22
    w, h = 200, 200
    rgb = np.full((h, w, 3), 20, dtype=np.uint8)
    rgb[80:120, 80:120] = [240, 10, 10]
    maske = np.ones((h, w), dtype=bool)

    dosya = _geotiff_yaz(
        tmp_path / "wgs84.tif",
        rgb,
        maske,
        epsg=4326,
        donusum=from_bounds(lon0, lat0, lon1, lat1, w, h),
    )

    epsg = izgara.utm_epsg(36.11, 36.21)
    donustur = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    e_merkez, n_merkez = donustur.transform(36.11, 36.21)

    gsd = 10.0
    sinir = (e_merkez - 400.0, n_merkez - 400.0, e_merkez + 400.0, n_merkez + 400.0)
    sonuc = izgara.oku_ortak([dosya], epsg=epsg, sinir=sinir, gsd=gsd)

    kirmizi = (sonuc.rgb[:, :, 0] > 180) & (sonuc.rgb[:, :, 1] < 80) & sonuc.maske
    assert np.any(kirmizi)
    satirlar, sutunlar = np.nonzero(kirmizi)
    bulunan_cr = np.array([[float(np.mean(sutunlar)), float(np.mean(satirlar))]])
    beklenen_cr = sonuc.piksel(np.array([[e_merkez, n_merkez]]))
    assert np.linalg.norm(bulunan_cr - beklenen_cr) <= 1.0


def test_oku_ortak_bosluk_doldurma_sirasi_ve_dis_dosya(tmp_path: Path) -> None:
    """Ilk gecerli dosya kazanmali, sonraki dosya bosluklari doldurmali, dis dosya atlanmalidir."""
    epsg = 32636
    gsd = 1.0
    x0, y0 = 500000.0, 4100020.0
    donusum = from_origin(x0, y0, gsd, gsd)

    rgb1 = np.zeros((20, 20, 3), dtype=np.uint8)
    rgb1[:, :10] = [200, 10, 10]
    maske1 = np.zeros((20, 20), dtype=bool)
    maske1[:, :10] = True
    f1 = _geotiff_yaz(tmp_path / "ilk.tif", rgb1, maske1, epsg, donusum)

    rgb2 = np.full((20, 20, 3), [10, 220, 10], dtype=np.uint8)
    maske2 = np.ones((20, 20), dtype=bool)
    f2 = _geotiff_yaz(tmp_path / "ikinci.tif", rgb2, maske2, epsg, donusum)

    dis_donusum = from_origin(600000.0, 4200000.0, gsd, gsd)
    f_dis = _geotiff_yaz(tmp_path / "dis.tif", rgb2, maske2, epsg, dis_donusum)

    sonuc = izgara.oku_ortak([f_dis, f1, f2], epsg=epsg, sinir=(x0, y0 - 20.0, x0 + 20.0, y0), gsd=gsd)
    assert sonuc.maske.all()
    assert np.all(sonuc.rgb[:, :10, 0] > 150)
    assert np.all(sonuc.rgb[:, 10:, 1] > 150)


def test_yaz_oku_gidis_donus_ve_kilit(tmp_path: Path) -> None:
    """yaz ve oku 4 bantli deflate tiled GeoTIFF gidis-donusunu korumali ve kilidi denetlemelidir."""
    rgb = np.zeros((32, 48, 3), dtype=np.uint8)
    rgb[4:20, 6:30] = [12, 134, 245]
    maske = np.zeros((32, 48), dtype=bool)
    maske[4:20, 6:30] = True
    orijinal = izgara.Raster(rgb=rgb, maske=maske, x0=501000.0, y0=4102000.0, gsd=0.5, epsg=32636)

    hedef = tmp_path / "cikti.tif"
    izgara.yaz(hedef, orijinal)

    with rasterio.open(hedef) as ds:
        assert ds.count == 4
        assert ds.compression is not None and ds.compression.name.lower() == "deflate"
        assert ds.profile.get("tiled") is True
        assert ds.block_shapes[0] == (256, 256)

    okunan = izgara.oku(hedef)
    assert np.array_equal(okunan.rgb, orijinal.rgb)
    assert np.array_equal(okunan.maske, orijinal.maske)
    assert okunan.x0 == pytest.approx(orijinal.x0)
    assert okunan.y0 == pytest.approx(orijinal.y0)
    assert okunan.gsd == pytest.approx(orijinal.gsd)
    assert okunan.epsg == orijinal.epsg

    sakli_dosya = kilit.KOK / "veri" / "sakli" / "yasak.tif"
    with pytest.raises(kilit.SakliVeriHatasi):
        izgara.oku(sakli_dosya)
    with pytest.raises(kilit.SakliVeriHatasi):
        izgara.yaz(sakli_dosya, orijinal)
    with pytest.raises(kilit.SakliVeriHatasi):
        izgara.oku_ortak([sakli_dosya], epsg=32636, sinir=(0.0, 0.0, 10.0, 10.0), gsd=1.0)


def test_tek_renkli_iki_bantli_kaynak_uc_kanala_kopyalanir(tmp_path: Path) -> None:
    """Gri + maske bantli kaynak okunur; maskesiz yer gecersiz kalir."""
    yol = tmp_path / "gri.tif"
    gri = np.full((40, 40), 90, np.uint8)
    maske = np.full((40, 40), 255, np.uint8)
    maske[:, 30:] = 0
    with rasterio.open(
        yol,
        "w",
        driver="GTiff",
        height=40,
        width=40,
        count=2,
        dtype="uint8",
        crs="EPSG:32636",
        transform=rasterio.transform.from_origin(500000, 4000040, 1.0, 1.0),
    ) as ds:
        ds.write(np.stack([gri, maske]))
    r = izgara.oku_ortak([yol], 32636, (500000, 4000000, 500040, 4000040), 1.0)
    assert r.rgb.shape == (40, 40, 3)
    assert np.all(r.rgb[5, 5] == 90)
    assert r.maske[:, :29].all() and not r.maske[:, 31:].any()


def test_jpeg_yazimda_maske_kayipsiz_goruntu_yakin(tmp_path):
    y, x = np.mgrid[0:300, 0:280]
    rgb = np.stack([x // 2, y // 2, (x + y) // 4], -1).astype(np.uint8) + 20
    maske = (x > 40) & (y < 260)
    ilk = izgara.Raster(rgb, maske, 500000.0, 4000000.0, 0.3, 32636)
    son = izgara.oku(izgara.yaz(tmp_path / "a.tif", ilk, 92))
    assert (son.maske == maske).all()
    assert np.abs(son.rgb[maske].astype(int) - rgb[maske]).mean() < 3
    assert (son.x0, son.y0, son.epsg) == (ilk.x0, ilk.y0, ilk.epsg)
