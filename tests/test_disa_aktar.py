"""Disa aktarilan dosyalar geri okununca dogru yere oturmali ve uydu pikseli tasimamali."""

import io
import sys
from pathlib import Path

import numpy as np
import pytest
import rasterio
from pyproj import Transformer

from yitik.disa_aktar import alanlar_geojson, cog_bayt, drone_kirp, goruntu_bilgisi
from yitik.izgara import Raster

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

EPSG, X0, Y0, GSD = 32722, 479100.0, 6692960.0, 0.5
ONARIM = {"alanHa": 0.5, "uyum": 0.3, "kareSayisi": 4, "enKotuSinir": 5.0, "ucusTarihi": "2024-05-25", "zaman": None}


@pytest.fixture
def sahne():
    etiket = np.zeros((700, 900), np.int16)
    etiket[100:300, 200:500] = 1
    etiket[400:600, 100:150] = 2
    taban = Raster(np.full((700, 900, 3), 9, np.uint8), np.ones((700, 900), bool), X0, Y0, GSD, EPSG)
    return etiket, taban


def test_geojson_koseleri_bir_metre_icinde(sahne):
    etiket, taban = sahne
    g = alanlar_geojson(
        [ONARIM | {"id": "o1", "durum": "onaylandi"}, ONARIM | {"id": "o2", "durum": "bekliyor"}], *sahne
    )
    assert [f["properties"]["karar"] for f in g["features"]] == ["onaylandi", "bekliyor"]
    halka = np.array(g["features"][0]["geometry"]["coordinates"][0][0])
    assert -180 <= halka[:, 0].min() and abs(halka[0, 1]) < 90  # boylam, enlem sirasi
    metre = np.array(Transformer.from_crs(4326, EPSG, always_xy=True).transform(*halka.T)).T
    beklenen = [X0 + 200 * GSD, Y0 - 300 * GSD, X0 + 500 * GSD, Y0 - 100 * GSD]
    assert np.allclose([*metre.min(0), *metre.max(0)], beklenen, atol=1.0)


def test_cog_yerine_oturur_ve_yalniz_drone_tasir(sahne):
    etiket, taban = sahne
    drone = np.random.default_rng(0).integers(60, 250, (700, 900, 3), dtype=np.uint8)
    r = drone_kirp(drone, etiket == 1, taban)
    with rasterio.open(io.BytesIO(cog_bayt(r))) as d:
        assert d.tags(ns="IMAGE_STRUCTURE").get("LAYOUT") == "COG"
        assert d.crs.to_epsg() == EPSG
        assert np.allclose(d.bounds, [X0 + 100, Y0 - 150, X0 + 250, Y0 - 50], atol=1e-6)
        assert np.array_equal(np.moveaxis(d.read(), 0, 2), drone[100:300, 200:500])
        assert d.dataset_mask().all()
    b = goruntu_bilgisi(r, "Canoas", "2024-05-25", "Kaynak, CC BY 4.0")
    assert b["bbox"][0] < b["bbox"][2] and b["platform"] == "uav" and "Simülasyon" in b["sensor"]


def test_maske_disi_bos_kalir(sahne):
    etiket, taban = sahne
    r = drone_kirp(np.full((700, 900, 3), 200, np.uint8), etiket > 0, taban)
    assert set(np.unique(r.rgb)) == {0, 200}
    with rasterio.open(io.BytesIO(cog_bayt(r))) as d:
        assert np.array_equal(d.dataset_mask() > 0, r.maske)
    with pytest.raises(ValueError):
        drone_kirp(r.rgb, np.zeros_like(r.maske), taban)
