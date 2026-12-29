"""Kapali dongu ozetinde varis, yanlis varis ve durma birbirine karismaz."""

import numpy as np
import pytest

from kapali_dongu import rota_alani
from kapali_kos import ucus_ozeti
from yitik.izgara import Raster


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


def test_rota_alani_yalniz_iki_ucusun_ortak_yeridir(monkeypatch):
    monkeypatch.setattr("kapali_dongu.zinciri_tasi", lambda halkalar, en: en + np.array([20.0, 0.0]))

    def raster(boy, en, x0):
        return Raster(np.zeros((boy, en, 3), np.uint8), np.ones((boy, en), bool), x0, 100.0, 1.0, 32636)

    ikinci, ilk = raster(100, 200, 0.0), raster(100, 100, 100.0)
    alan = rota_alani(ikinci, [], ilk)  # ikincinin x'i haritada 20 m doguya duser: ortak yer 80-180
    assert alan.shape == ikinci.maske.shape
    assert alan[:, 84:176].all() and not alan[:, :76].any() and not alan[:, 184:].any()
