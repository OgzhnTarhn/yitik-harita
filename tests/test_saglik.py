"""Harita sagligi olculeri: kopyasi olan yer rakipli, tek olan yer rakipsiz gorunur."""

import numpy as np
import pytest

from yitik import saglik
from yitik.yerlesim import HucreHaritasi, SkorHesabi, l2


def _harita(kopya: bool) -> HucreHaritasi:
    pytest.importorskip("torch")
    t = l2(np.random.default_rng(0).normal(size=(80, 80, 16)))
    if kopya:
        t[32:48, 52:68] = t[32:48, 32:48]
    return HucreHaritasi(t.astype(np.float32), np.ones((80, 80), bool), 0.0, 640.0, 8.0)


def test_kopyasi_olan_yerin_rakibi_vardir() -> None:
    tek, cift = (saglik.benzersizlik(h, SkorHesabi(h), (320.0, 320.0)) for h in map(_harita, (False, True)))
    assert tek["rakip"] < 0.2 and cift["rakip"] > 0.99
    assert cift["rakip_z"] > tek["rakip_z"]


def test_kenarda_olcu_verilmez() -> None:
    h = _harita(False)
    assert saglik.benzersizlik(h, SkorHesabi(h), (20.0, 320.0)) is None


def test_doku_duz_yuzeyle_ayrintiyi_ayirir() -> None:
    duz = saglik.doku(np.full((260, 260, 3), 120, np.uint8))
    dolu = saglik.doku(np.random.default_rng(1).integers(0, 255, (260, 260, 3), np.uint8))
    assert duz["kose"] < dolu["kose"] and duz["duz"] > dolu["duz"]
    assert all(np.isfinite(v) for v in (*duz.values(), *dolu.values()))
