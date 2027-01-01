"""Gidis-donus seritleri yalniz konumdan bulunur; yarim kalan ve uzaktaki serit sayilmaz."""

import numpy as np

from faz24_donus import donusler


def _yol(*seritler) -> np.ndarray:
    """(x, y0, y1) seritleri, 18 m arayla; arada tek adimlik viraj."""
    return np.concatenate([np.stack([np.full(21, x), np.linspace(a, b, 21)], 1) for x, a, b in seritler]).astype(float)


def test_yan_seritten_donus_bulunur_ve_eve_en_yakin_karede_biter() -> None:
    assert donusler(_yol((0, 0, 360), (30, 360, 0))) == [(0, 20, 21, 41)]


def test_uzaktaki_serit_donus_sayilmaz() -> None:
    assert donusler(_yol((0, 0, 360), (90, 360, 0))) == []


def test_ayni_yone_giden_serit_donus_sayilmaz() -> None:
    assert donusler(_yol((0, 0, 360), (30, 0, 360))) == []


def test_eve_varmadan_biten_serit_sayilmaz() -> None:
    assert donusler(_yol((0, 0, 360), (30, 360, 150))) == []
