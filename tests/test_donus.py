"""Goruntuyle geri donus: iz sapsa da donus eve varir, uzak eslesme alinmaz."""

import numpy as np

from yitik.donus import DonusIzi
from yitik.hareket import Hareket


def _h(artim, std=1.0):
    return Hareket(np.asarray(artim, float), std, 0.0, 200)


def _gidis(kayma=0.0):
    """20 m arayla 20 kare dogu; olculen yol her adimda kuzeye kayma kadar yanlis."""
    iz = DonusIzi((0.0, 0.0))
    for i in range(20):
        if i:
            iz.ilerle((20.0, kayma), 1.0)
        iz.birak(i)
    return iz


def test_sapan_izle_donulur():
    iz, gercek = _gidis(kayma=2.0), np.array([380.0, 0.0])
    yalniz = iz.konum.copy()
    for _ in range(19):
        gercek = gercek - [20.0, 0.0]
        iz.ilerle((-20.0, 2.0), 1.0)
        yalniz = yalniz + [-20.0, 2.0]
        for i in iz.yakin():
            iz.duzelt(i, _h(gercek - [20.0 * iz.kareler[i], 0.0]))
    assert np.hypot(*(yalniz - gercek)) > 70
    assert np.hypot(*(iz.konum - gercek)) < 6


def test_uzak_eslesme_alinmaz_ve_konumu_bozmaz():
    iz = _gidis()
    iz.ilerle((-20.0, 0.0), 1.0)
    once = iz.konum.copy()
    assert not iz.duzelt(18, _h((60.0, 0.0)))
    assert (iz.konum == once).all()


def test_az_noktali_eslesme_alinmaz():
    iz = _gidis()
    iz.ilerle((-20.0, 0.0), 1.0)
    assert not iz.duzelt(18, Hareket(np.zeros(2), 1.0, 0.0, 105))
    assert iz.duzelt(18, _h((0.0, 0.0)))


def test_belirsizken_daha_cok_kareye_bakilir():
    iz = _gidis()
    iz.ilerle((-20.0, 0.0), 1.0)
    assert len(iz.yakin()) == 3
    iz.ilerle((0.0, 0.0), 45.0)
    assert len(iz.yakin()) > 6


def test_yakin_iz_karesi_yoksa_aday_yok():
    iz = _gidis()
    iz.ilerle((0.0, 500.0), 1.0)
    assert iz.yakin() == []
    assert DonusIzi((0, 0)).yakin() == []
