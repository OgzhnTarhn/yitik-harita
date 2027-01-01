"""Yeni bolge komutu: iyi cift hizalanir, kotu girdi nedeni soylenerek durdurulur."""

import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bolge_ekle as be  # noqa: E402

X0, Y0 = 500000.0, 4100000.0


def doku(tohum: int, kenar_m: int, gsd: float) -> np.ndarray:
    """Cati ve yola benzeyen dikdortgenlerden olusan doku."""
    rng, n = np.random.default_rng(tohum), round(kenar_m / gsd)
    g = np.full((n, n, 3), 110, np.uint8)
    for _ in range(kenar_m * kenar_m // 150):
        x, y, w, h = (round(v / gsd) for v in (*rng.uniform(0, kenar_m, 2), *rng.uniform(4, 16, 2)))
        cv2.rectangle(g, (x, y), (x + w, y + h), [int(v) for v in rng.integers(40, 220, 3)], -1)
    return g


def yaz(yol: Path, rgb: np.ndarray, x0: float, y0: float, gsd: float, crs="EPSG:32636") -> Path:
    bilgi = dict(driver="GTiff", height=rgb.shape[0], width=rgb.shape[1], count=3, dtype="uint8", crs=crs)
    with rasterio.open(yol, "w", **bilgi, transform=from_origin(x0, y0, gsd, gsd)) as d:
        d.write(np.moveaxis(rgb, 2, 0))
    return yol


def karolar(k: Path, g: np.ndarray) -> Path:
    k.mkdir()
    for i, x in enumerate((0, 1000)):
        yaz(k / f"{i}.tif", g[:, x : x + 1000], X0 + 0.3 * x, Y0, 0.3)
    return k


@pytest.fixture(scope="module")
def dosyalar(tmp_path_factory):
    k, g = tmp_path_factory.mktemp("bolge"), doku(1, 600, 0.3)
    return {
        "harita": yaz(k / "harita.tif", g, X0, Y0, 0.3),
        # Mozaik ayni yerin ortasi; konumu 4 m doguya, 3 m guneye yanlis yazilmis
        "karolar": karolar(k / "karolar", g),
        "mozaik": yaz(k / "mozaik.tif", g[500:1500, 500:1500], X0 + 150 + 4, Y0 - 150 - 3, 0.3),
        "baska": yaz(k / "baska.tif", doku(2, 300, 0.3), X0 + 150, Y0 - 150, 0.3),
        "uzak": yaz(k / "uzak.tif", g[:1000, :1000], X0 + 9000, Y0, 0.3),
        "kaba": yaz(k / "kaba.tif", g[::10, ::10].copy(), X0, Y0, 3.0),
        "konumsuz": yaz(k / "konumsuz.tif", g[:200, :200], X0, Y0, 0.3, crs=None),
        "tasan": yaz(k / "tasan.tif", g[:1000, :1000], X0 - 130, Y0, 0.3),
    }


@pytest.mark.parametrize("ad", ["harita", "karolar"])
def test_iyi_cift_hizalanir(dosyalar, ad):
    drone, harita, kayma = be.hazirla(dosyalar[ad], dosyalar["mozaik"])
    assert np.hypot(kayma["dx_m"] + 4, kayma["dy_m"] - 3) < 0.7  # mozaikten haritaya duzeltme
    assert drone.gsd == be.DRONE_GSD and harita.gsd == be.HARITA_GSD


@pytest.mark.parametrize(
    ("harita", "mozaik", "ileti"),
    [
        ("harita", "baska", "hizalanamadı"),
        ("harita", "uzak", "aynı yeri göstermiyor"),
        ("kaba", "mozaik", "Harita çok kaba"),
        ("harita", "konumsuz", "konum bilgisi"),
    ],
)
def test_kotu_girdi_nedenini_soyler(dosyalar, harita, mozaik, ileti):
    with pytest.raises(be.Durdu, match=ileti):
        be.hazirla(dosyalar[harita], dosyalar[mozaik])


def test_komut_iki_koduyla_durur_ve_paket_yazmaz(dosyalar, tmp_path, capsys):
    k = tmp_path / "cikti"
    arg = [str(dosyalar["harita"]), str(dosyalar["uzak"]), str(k), "--ad", "x"]
    assert be.main([*arg, "--harita-tarihi", "2024-01-01", "--mozaik-tarihi", "2024-02-01"]) == 2
    assert "aynı yeri göstermiyor" in capsys.readouterr().err and not k.exists()


def test_pencere_en_dolu_yeri_secer():
    m = np.zeros((300, 500), bool)
    m[100:200, 300:400] = True
    r = be.izgara.Raster(np.zeros((300, 500, 3), np.uint8), m, 0.0, 300.0, 1.0, 32636)
    x0, y0, x1, y1 = be.pencere(r, 100.0)
    assert (x0, y0, x1, y1) == (300.0, 100.0, 400.0, 200.0)


def test_guven_modeli_geri_okunur():
    import json

    from guven_ortak import GuvenPaketi

    d = json.loads((be.KOK / "demo/paket/guven.json").read_text(encoding="utf8"))
    assert GuvenPaketi.sozlukten(d).sozluk() == d


def test_karelerin_cogu_bulunamadiysa_pakette_yazar():
    assert be.paket_uyarisi(20, 10) == be.UYARI
    assert "20 karenin yalnız 9 tanesi" in be.paket_uyarisi(20, 9)
