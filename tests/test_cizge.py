from __future__ import annotations

import numpy as np

from yitik.cizge import tutarlilik_sayisi, yumusat


def _yol(n: int = 40, tohum: int = 1) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(tohum)
    adim = np.array([20.0, 5.0]) + rng.normal(0, 0.5, size=(n - 1, 2))
    gercek = np.vstack([[100.0, 200.0], 100.0 + 0 * adim[:1] + 0]).copy()
    gercek = np.vstack([[100.0, 200.0], np.array([100.0, 200.0]) + np.cumsum(adim, axis=0)])
    return gercek, adim


def test_gurultusuz_tam() -> None:
    gercek, adim = _yol()
    s = yumusat(adim, gercek, np.full(len(gercek), 3.0))
    assert np.abs(s.konum - gercek).max() < 0.2
    assert s.capa_sayisi == len(gercek)


def test_aykiri_olcumler() -> None:
    gercek, adim = _yol()
    rng = np.random.default_rng(5)
    olcum = gercek + rng.normal(0, 1.0, size=gercek.shape)
    kotu = rng.random(len(gercek)) < 0.3
    olcum[kotu] += rng.uniform(-300, 300, size=(int(kotu.sum()), 2)) + 100.0
    s = yumusat(adim, olcum, np.full(len(gercek), 3.0))
    assert s.olcum_agirligi[kotu].max() < 0.1
    assert np.abs(s.konum - gercek).max() < 2.0


def test_bosluk_std_buyur() -> None:
    gercek, adim = _yol()
    olcum = gercek.copy()
    olcum[12:27] = np.nan
    s = yumusat(adim, olcum, np.full(len(gercek), 3.0))
    assert s.std_m[19] > s.std_m[5]
    assert s.olcum_agirligi[19] == 0.0


def test_ortak_kayma_gorulmez() -> None:
    gercek, adim = _yol()
    s = yumusat(adim, gercek + np.array([30.0, -20.0]), np.full(len(gercek), 3.0))
    assert np.abs(s.konum - (gercek + np.array([30.0, -20.0]))).max() < 1.0


def test_bitisik_blok_reddedilir() -> None:
    gercek, adim = _yol()
    olcum = gercek.copy()
    olcum[15:20] += np.array([40.0, 0.0])
    s = yumusat(adim, olcum, np.full(len(gercek), 3.0))
    assert s.olcum_agirligi[15:20].max() < 0.1
    assert np.abs(s.konum - gercek).max() < 3.0


def test_tutarlilik_elle() -> None:
    adim = np.array([[10.0, 0.0]] * 4)
    olcum = np.array([[0.0, 0.0], [10.0, 0.0], [np.nan, np.nan], [30.0, 0.0], [500.0, 500.0]])
    sonuc = tutarlilik_sayisi(adim, olcum, pencere=3, esik_m=2.0)
    assert sonuc.tolist() == [2, 2, -1, 2, 0]
