"""Kapali dongu ozetinde varis, yanlis varis ve durma birbirine karismaz."""

import pytest

from kapali_kos import ucus_ozeti


@pytest.mark.parametrize(
    ("durum", "hata", "beklenen"),
    [
        ("vardi", 8.0, (1, 0, 0)),
        ("vardi", 60.0, (0, 1, 0)),
        ("belirsizlikte_durdu", 5.0, (0, 0, 1)),
        ("sure_bitti", 5.0, (0, 0, 0)),
    ],
)
def test_ucus_ozeti(durum, hata, beklenen):
    o = ucus_ozeti({"durum": durum, "varis_hatasi_m": hata, "adimlar": [{"yol_uzakligi": 4.0}]})
    assert (o["vardi"], o["yanlis_vardi"], o["durdu"]) == beklenen
    assert o["yol_uzakligi_m"] == 4.0
