"""Referans kabul kurali testleri."""

import math

import numpy as np
import pytest

from yitik.referans import alan_uydur, capraz_belirsizlik, haritaya_tasi, kullanilabilir

IYI = {"dx_m": 3.0, "u_ref_m": 1.2, "kullanilan": 6, "guclu_blok": 8}


@pytest.mark.parametrize(
    ("degisiklik", "beklenen"),
    [
        ({}, True),
        ({"dx_m": math.nan}, False),
        ({"dx_m": None, "u_ref_m": None}, False),
        ({"kullanilan": 2, "guclu_blok": 2}, False),
        ({"kullanilan": 3, "guclu_blok": 7}, False),
        ({"u_ref_m": 8.4}, False),
        ({"guclu_blok": 0, "kullanilan": 0}, False),
    ],
)
def test_kural(degisiklik: dict, beklenen: bool) -> None:
    """Uzlasma, blok sayisi ve belirsizlik kosullari ayri ayri denetlenir."""
    assert kullanilabilir(IYI | degisiklik) is beklenen


def _izgara() -> np.ndarray:
    return np.array([[e, n] for e in range(0, 600, 100) for n in range(0, 500, 100)], float) + [500000, 4000000]


def test_dogrusal_alan_aykirilara_ragmen_bulunur() -> None:
    """Yer boyunca degisen kayma %30 aykiri blokla geri bulunur."""
    rng = np.random.default_rng(1)
    en = _izgara()
    gercek = np.array([4.0, -17.0]) + (en - en.mean(axis=0)) @ np.array([[-0.03, 0.01], [0.002, -0.02]])
    k = gercek + rng.normal(0, 0.4, gercek.shape)
    k[::4] = rng.uniform(-40, 40, k[::4].shape)
    o = alan_uydur(en, k)
    assert o["tur"] == "dogrusal"
    assert np.hypot(*(haritaya_tasi(o, en) - en - gercek).T).max() < 1.0
    assert kullanilabilir(o)


def test_sabit_kayma_dogrusal_secmez_ve_gurultu_reddedilir() -> None:
    """Sabit kaymada sade model secilir; rastgele bloklar kabul kuralini gecemez."""
    rng = np.random.default_rng(2)
    en = _izgara()
    o = alan_uydur(en, [3.0, 5.0] + rng.normal(0, 0.5, en.shape))
    assert o["tur"] == "sabit" and abs(o["dx_m"] - 3) < 0.3 and o["egim"] == [[0.0, 0.0], [0.0, 0.0]]
    assert not any(kullanilabilir(alan_uydur(en, rng.uniform(-40, 40, en.shape), tohum=i)) for i in range(5))
    assert not kullanilabilir(alan_uydur(en[:2], np.zeros((2, 2))))


def test_capraz_belirsizlik_uydurma_yanliligini_gorur() -> None:
    """Alti blokluk dogrusal alanda, alanin uyduruldugu bloklardaki fark gercekten kucuktur; capraz deger bunu acar."""
    ic, capraz = [], []
    for tohum in range(20):
        rng = np.random.default_rng(tohum)
        en = np.array([[e, n] for e in (0.0, 200.0, 400.0) for n in (0.0, 200.0)])
        kayma = en @ np.array([[0.03, 0.0], [0.0, 0.03]]) + rng.normal(0, 0.8, (6, 2))
        o = alan_uydur(en, kayma)
        if o["tur"] != "dogrusal":
            continue
        ic.append(o["u_ref_m"])
        capraz.append(capraz_belirsizlik(o | {"bloklar": np.column_stack([en, kayma]).tolist()}))
    assert len(ic) >= 10
    assert np.mean(capraz) > 1.5 * np.mean(ic)
