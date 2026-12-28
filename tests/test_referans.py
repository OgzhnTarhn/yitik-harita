"""Referans kabul kurali testleri."""

import math

import pytest

from yitik.referans import kullanilabilir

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
