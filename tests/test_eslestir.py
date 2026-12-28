"""Goruntu eslestirici arayuzu ve SIFT / ogrenilmis eslestirici testleri."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from yitik.eslestir import Eslesme, SiftEslestirici, eslestirici_yap


def _dokulu_goruntu(boyut: int = 320, tohum: int = 42) -> np.ndarray:
    """SIFT ve sinir aglari icin zengin cok olcekli sentetik RGB doku uretir."""
    rng = np.random.default_rng(tohum)
    taban = rng.integers(30, 225, size=(boyut, boyut, 3), dtype=np.uint8)
    goruntu = cv2.GaussianBlur(taban, (5, 5), 1.2)
    for _ in range(90):
        x = int(rng.integers(10, boyut - 10))
        y = int(rng.integers(10, boyut - 10))
        r = int(rng.integers(4, 18))
        renk = tuple(int(c) for c in rng.integers(0, 256, size=3))
        if rng.random() < 0.5:
            cv2.circle(goruntu, (x, y), r, renk, -1)
        else:
            cv2.rectangle(goruntu, (x - r, y - r), (x + r, y + r), renk, -1)
    return goruntu


def _kaydir(goruntu: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """Goruntuyu (dx, dy) piksel kaydirir."""
    h, w = goruntu.shape[:2]
    mat = np.array([[1.0, 0.0, float(dx)], [0.0, 1.0, float(dy)]], dtype=np.float32)
    return cv2.warpAffine(goruntu, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def test_sift_kayma_ve_guven() -> None:
    """SIFT kaydirilmis sentetik goruntude 0.5 px icinde medyan kayma bulmalidir."""
    goruntu_a = _dokulu_goruntu(320, tohum=7)
    goruntu_b = _kaydir(goruntu_a, 12, -7)

    eslestirici = SiftEslestirici()
    oz_a = eslestirici.ozellik(goruntu_a)
    oz_b = eslestirici.ozellik(goruntu_b)
    sonuc = eslestirici.esle(oz_a, oz_b)

    assert isinstance(sonuc, Eslesme)
    assert sonuc.uv_a.dtype == np.float32
    assert sonuc.uv_b.dtype == np.float32
    assert sonuc.guven.dtype == np.float32
    assert len(sonuc.uv_a) >= 20
    assert np.all((sonuc.guven >= 0.0) & (sonuc.guven <= 1.0))

    fark = sonuc.uv_b - sonuc.uv_a
    medyan = np.median(fark, axis=0)
    assert abs(float(medyan[0]) - 12.0) <= 0.5
    assert abs(float(medyan[1]) - (-7.0)) <= 0.5


def test_sift_sabit_goruntu_bos_eslesme() -> None:
    """Sabit renkli veya bos goruntu dogru sekilli bos Eslesme dondurmelidir."""
    sabit = np.full((128, 128, 3), 100, dtype=np.uint8)
    eslestirici = SiftEslestirici()
    sonuc = eslestirici.esle(eslestirici.ozellik(sabit), eslestirici.ozellik(sabit))

    assert sonuc.uv_a.shape == (0, 2)
    assert sonuc.uv_b.shape == (0, 2)
    assert sonuc.guven.shape == (0,)
    assert sonuc.uv_a.dtype == np.float32
    assert sonuc.uv_b.dtype == np.float32
    assert sonuc.guven.dtype == np.float32


def test_fabrika_sift_ve_gecersiz_ad() -> None:
    """Fabrika 'sift' uretmeli, bilinmeyen adlarda ValueError vermelidir."""
    eslestirici = eslestirici_yap("sift")
    assert isinstance(eslestirici, SiftEslestirici)
    assert eslestirici.ad == "sift"

    with pytest.raises(ValueError):
        eslestirici_yap("bilinmeyen-model")


@pytest.mark.gpu
@pytest.mark.parametrize("ad", ["aliked-lightglue", "loftr", "roma"])
def test_ogrenilmis_eslestiriciler_kayma(ad: str) -> None:
    """Ogrenilmis eslestiriciler kaydirilmis goruntude 2 px icinde kayma bulmalidir."""
    goruntu_a = _dokulu_goruntu(320, tohum=13)
    goruntu_b = _kaydir(goruntu_a, 12, -7)

    eslestirici = eslestirici_yap(ad)
    sonuc = eslestirici.esle(eslestirici.ozellik(goruntu_a), eslestirici.ozellik(goruntu_b))

    assert len(sonuc.uv_a) >= 10
    assert np.all((sonuc.guven >= 0.0) & (sonuc.guven <= 1.0))
    medyan = np.median(sonuc.uv_b - sonuc.uv_a, axis=0)
    assert abs(float(medyan[0]) - 12.0) <= 2.0
    assert abs(float(medyan[1]) - (-7.0)) <= 2.0
