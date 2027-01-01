"""Otopilot koprusu: gecikme telafisi, cerceve cevrimi ve optik akisla hareket."""

import math

import cv2
import numpy as np
import pytest

from yitik.kamera import Kamera, Poz, kare_uret
from yitik.kopru import AkisHareketi, KonumKoprusu, YerelCerceve

KAMERA = Kamera(640, 480, 2 * math.atan(0.65))


def test_gec_gelen_konum_simdiki_ana_tasinir() -> None:
    k = KonumKoprusu(0.0, (0.0, 0.0), 5.0)
    for i in range(1, 11):
        k.hareket(0.2 * i, (0.0, 2.0))  # 10 m/s kuzeye
    k.kare(1.0, (3.0, 11.0), 2.0)  # kare 1. saniyede cekildi, yaniti 2. saniyede geldi
    s = k.simdi(2.0)
    np.testing.assert_allclose(s.en, [3.0, 21.0])
    np.testing.assert_allclose(s.hiz, [0.0, 10.0])
    assert s.sifirlama == 0 and 2.0 < s.std_m < 2.2
    np.testing.assert_allclose(k.simdi(2.1).en, [3.0, 22.0])  # olcum gelene kadar son hizla
    np.testing.assert_allclose(k.artim(0.5, 1.5), [0.0, 10.0])


def test_olculemeyen_hareket_son_hizla_surer_ve_belirsizlik_buyur() -> None:
    k = KonumKoprusu(0.0, (0.0, 0.0), 5.0)
    k.hareket(1.0, (10.0, 0.0))
    k.hareket(2.0, None)
    np.testing.assert_allclose(k.simdi(2.0).en, [20.0, 0.0])
    assert k.simdi(6.0).std_m > k.simdi(2.0).std_m > 5.0


def test_buyuk_duzeltme_sicrama_sayilir() -> None:
    k = KonumKoprusu(0.0, (0.0, 0.0), 5.0)
    k.hareket(1.0, (0.0, 10.0))
    k.kare(1.0, (0.0, 20.0), 3.0)
    assert k.simdi(1.0).sifirlama == 0
    k.kare(1.0, (40.0, 20.0), 3.0)
    assert k.simdi(1.0).sifirlama == 1


def test_yerel_cerceve_metreyi_ve_kuzeyi_korur() -> None:
    c = YerelCerceve(32722, -29.9, -51.2)
    bas = c.harita(-29.9, -51.2)
    np.testing.assert_allclose(c.yerel(bas), [0, 0], atol=1e-3)
    fark = c.yerel(bas + [300.0, 400.0])
    assert np.hypot(*fark) == pytest.approx(500, rel=3e-3)
    aci = c.yakinsama(bas)
    d = np.array([300 * math.cos(aci) + 400 * math.sin(aci), 400 * math.cos(aci) - 300 * math.sin(aci)])
    np.testing.assert_allclose(fark[::-1] / np.hypot(*fark), d / 500, atol=2e-3)
    np.testing.assert_allclose(c.harita(*c.dunya(bas + [300.0, 400.0])), bas + [300.0, 400.0], atol=1e-3)


def test_optik_akis_egilen_kamerada_yolu_olcer() -> None:
    rng = np.random.default_rng(0)
    yer = cv2.resize(rng.integers(0, 255, (200, 200, 3), np.uint8), (2000, 2000), interpolation=cv2.INTER_CUBIC)
    maske, pozlar = np.ones((2000, 2000), bool), [
        Poz(200.0, 200.0, 100.0, 0.3, 0.0, 0.0),
        Poz(201.0, 202.0, 100.5, 0.32, math.radians(-3), math.radians(1)),
    ]  # fmt: skip
    a = AkisHareketi(KAMERA)
    sonuc = [a.ekle(kare_uret(yer, maske, 0.0, 400.0, 0.2, KAMERA, p)[0], p) for p in pozlar]
    assert sonuc[0] is None
    np.testing.assert_allclose(sonuc[1], [1.0, 2.0], atol=0.15)
