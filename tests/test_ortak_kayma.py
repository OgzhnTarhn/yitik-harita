import cv2
import numpy as np
import pytest

from yitik import ortak_kayma, referans

GSD = 0.5


def _doku(tohum: int, boy: int = 1000) -> np.ndarray:
    g = np.random.default_rng(tohum).random((boy // 8, boy // 8)).astype(np.float32)
    g = cv2.resize(g, (boy, boy), interpolation=cv2.INTER_NEAREST)
    return np.repeat((g * 255).astype(np.uint8)[..., None], 3, axis=2)


def _coz(a, b):
    tam = np.ones(a.shape[:2], bool)
    en, y = ortak_kayma.yuzeyler(a, b, tam, tam, GSD, 1000.0, 5000.0, 100.0)
    return en, y, ortak_kayma.coz(en, y, GSD)


def _kaydir(a, dogu, kuzey):
    m = np.float32([[1, 0, dogu / GSD], [0, 1, -kuzey / GSD]])
    return cv2.warpAffine(a, m, a.shape[1::-1], borderMode=cv2.BORDER_REFLECT)


def test_sabit_kaymayi_isaretiyle_bulur():
    a = _doku(1)
    en, y, alan = _coz(a, _kaydir(a, 7.0, -4.0))
    assert np.allclose(referans.kayma_al(alan, en), [7.0, -4.0], atol=0.5)
    assert ortak_kayma.yari_farki(en, y, GSD) < 0.5


def test_yer_boyunca_degisen_kaymayi_bulur():
    a = _doku(2, 1400)
    # doguya kayma batidan doguya dogrusal artar: 2 m -> 12 m
    y, x = np.mgrid[0:1400, 0:1400].astype(np.float32)
    kay = 2.0 + 10.0 * x / 1400
    b = cv2.remap(a, x - kay / GSD, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    en, _, alan = _coz(a, b)
    beklenen = 2.0 + 10.0 * ((en[:, 0] - 1000.0) / GSD) / 1400
    assert np.abs(referans.kayma_al(alan, en)[:, 0] - beklenen).max() < 1.0


def test_her_blokta_yanlis_tepe_daha_gucluyken_ortak_olani_bulur():
    rng, r = np.random.default_rng(3), 90
    y, x = np.mgrid[-r : r + 1, -r : r + 1] * GSD
    en = np.array([(e, n) for e in range(0, 500, 100) for n in range(0, 400, 100)], float)

    def tepe(dogu, kuzey):
        return np.exp(-((x - dogu) ** 2 + (y + kuzey) ** 2) / (2 * 1.5**2))

    aci = rng.uniform(0, 2 * np.pi, len(en))
    yanlis = 25.0 * np.column_stack([np.cos(aci), np.sin(aci)])
    yuzey = np.stack([0.6 * tepe(6.0, 3.0) + tepe(*q) for q in yanlis]).astype(np.float32)
    yer, kay = ortak_kayma._blok_tepeleri(en, yuzey, GSD)
    assert len(yer) == len(en) and np.hypot(*(kay - [6.0, 3.0]).T).min() > 10  # blok blok bakinca hepsi yanlis
    alan = ortak_kayma.coz(en, yuzey, GSD)
    assert np.allclose(referans.kayma_al(alan, en), [6.0, 3.0], atol=0.5)


def test_ilgisiz_goruntude_yarilar_uyusmaz():
    en, y, alan = _coz(_doku(5), _doku(6))
    assert alan is not None
    assert ortak_kayma.yari_farki(en, y, GSD) > referans.U_REF_SINIRI_M


@pytest.mark.parametrize("n", [0, 2])
def test_az_blokta_cozum_yok(n):
    y = np.zeros((n, 181, 181), np.float32)
    assert ortak_kayma.coz(np.zeros((n, 2)), y, GSD) is None
    assert np.isnan(ortak_kayma.yari_farki(np.zeros((n, 2)), y, GSD))
