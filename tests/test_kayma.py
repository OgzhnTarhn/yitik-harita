"""kayma modulu testleri."""

import math

import cv2
import numpy as np
import pytest

from yitik.kayma import KaymaSonucu, blok_kaymasi, bolge_kaymasi, egim_goruntusu

GSD = 0.5
BOYUT = 1200
X0, Y0 = 500000.0, 4500000.0


def _sehir(tohum: int, boyut: int = BOYUT) -> np.ndarray:
    rng = np.random.default_rng(tohum)
    kucuk = rng.random((boyut // 40, boyut // 40, 3)).astype(np.float32)
    img = cv2.resize(kucuk, (boyut, boyut), interpolation=cv2.INTER_CUBIC) * 60 + 90
    for _ in range(900):
        x, y = rng.integers(0, boyut - 10, 2)
        w, h = rng.integers(6, 60, 2)
        img[y : y + h, x : x + w] = rng.integers(30, 230, 3)
    for _ in range(400):
        p1 = tuple(int(v) for v in rng.integers(0, boyut, 2))
        p2 = tuple(int(v) for v in rng.integers(0, boyut, 2))
        cv2.line(img, p1, p2, tuple(int(v) for v in rng.integers(20, 240, 3)), 2)
    return np.clip(img, 0, 255).astype(np.float32)


def _kaydir(img: np.ndarray, dx_m: float, dy_m: float) -> tuple[np.ndarray, np.ndarray]:
    m = np.float32([[1, 0, dx_m / GSD], [0, 1, -dy_m / GSD]])
    b = cv2.warpAffine(img, m, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
    maske = cv2.warpAffine(np.ones(img.shape[:2], np.float32), m, (img.shape[1], img.shape[0]), borderValue=0) > 0.99
    return b, maske


def _bozulma(b: np.ndarray, tohum: int) -> np.ndarray:
    rng = np.random.default_rng(tohum)
    b = b.copy()
    for _ in range(40):
        x, y = rng.integers(0, BOYUT - 80, 2)
        w, h = rng.integers(20, 80, 2)
        b[y : y + h, x : x + w] = 255 - b[y : y + h, x : x + w]
    b = b * 0.6 + 40
    b[:, :, 0] *= 1.1
    b = b + rng.normal(0, 4, b.shape)
    b[800:, :] = _sehir(tohum + 99)[800:, :] * 0.6 + 40  # alanin yuzde 33'u farkli icerik
    return np.clip(b, 0, 255).astype(np.float32)


def _calistir(dx: float, dy: float) -> KaymaSonucu:
    a = _sehir(1)
    b, mb = _kaydir(a, dx, dy)
    b = _bozulma(b, 5)
    ma = np.ones(a.shape[:2], bool)
    return bolge_kaymasi(a, b, ma, mb, GSD, X0, Y0)


@pytest.mark.parametrize("dx,dy", [(1.3, -1.7), (3.25, 3.6), (-5.4, 2.2), (10.0, -9.3), (-10.4, -10.1)])
def test_bolge_kaymasi_bilinen(dx, dy):
    s = _calistir(dx, dy)
    assert s.kullanilan >= 3
    assert s.dx_m == pytest.approx(dx, abs=0.5)
    assert s.dy_m == pytest.approx(dy, abs=0.5)
    assert s.artik_p90_m < 1.0
    assert s.blok_sayisi == len(s.bloklar)
    assert {"e", "n", "dx", "dy", "tepe_orani", "kullanildi"} <= set(s.bloklar[0])


def test_ilgisiz_goruntuler():
    a, b = _sehir(1), _sehir(2)
    m = np.ones(a.shape[:2], bool)
    s = bolge_kaymasi(a, b, m, m, GSD, X0, Y0)
    assert math.isnan(s.dx_m) or s.kullanilan < 3
    if math.isnan(s.dx_m):
        assert s.kullanilan < 3


def test_maskeler_dikkate_alinir():
    a = _sehir(1)
    b, mb = _kaydir(a, 3.0, 2.0)
    ma = np.ones(a.shape[:2], bool)
    mb_az = mb.copy()
    mb_az[:, ::2] = False
    s = bolge_kaymasi(a, b, ma, mb_az, GSD, X0, Y0)
    assert s.kullanilan == 0 and math.isnan(s.dx_m)
    # maske disi alan bozuk olsa da sonucu etkilememeli
    b2 = b.copy()
    mb2 = mb.copy()
    b2[:, 700:] = _sehir(9)[:, 700:]
    mb2[:, 700:] = False
    s2 = bolge_kaymasi(a, b2, ma, mb2, GSD, X0, Y0, en_az_dolu=0.6)
    assert s2.dx_m == pytest.approx(3.0, abs=0.5)
    assert s2.dy_m == pytest.approx(2.0, abs=0.5)


def test_blok_kaymasi_isaret():
    a = _sehir(3, 400)
    b, mb = _kaydir(a, 4.0, 0.0)  # dogu
    m = np.ones(a.shape[:2], bool)
    dx, dy, oran = blok_kaymasi(a, b, m, mb, GSD, 20.0)
    assert dx == pytest.approx(4.0, abs=0.3) and dy == pytest.approx(0.0, abs=0.3)
    assert oran > 1.15
    b, mb = _kaydir(a, 0.0, 4.0)  # kuzey: goruntude yukari
    dx, dy, _ = blok_kaymasi(a, b, m, mb, GSD, 20.0)
    assert dx == pytest.approx(0.0, abs=0.3) and dy == pytest.approx(4.0, abs=0.3)


def test_egim_goruntusu_parlaklik_bagimsiz():
    a = _sehir(4, 200)
    g1 = egim_goruntusu(a)
    g2 = egim_goruntusu(a * 0.5 + 20)
    assert g1[0].dtype == np.float32
    assert np.corrcoef(g1[0].ravel(), g2[0].ravel())[0, 1] > 0.95
