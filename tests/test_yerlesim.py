"""Yerlesimli arama: hucre maskesi, skor haritasinin yeri ve tepe secimi (model yuklemeden)."""

import numpy as np
import pytest

from yitik.izgara import Raster
from yitik.yerlesim import HucreHaritasi, YerlesimDizini, hucre_maskesi, l2, skor_haritasi, tepeler


def test_hucre_maskesi():
    m = np.ones((160, 160), bool)
    m[:40, :50] = False
    h = hucre_maskesi(m, 16)
    assert not h[:4, :5].any() and h[4:].all() and h[:, 5:].all()
    m[100, 100] = False  # tek piksel hucreyi bosaltmaz
    assert hucre_maskesi(m, 16)[10, 10]


@pytest.fixture
def harita():
    pytest.importorskip("torch")
    rng = np.random.default_rng(1)
    return HucreHaritasi(l2(rng.normal(size=(60, 80, 32))), np.ones((60, 80), bool), 1000.0, 5000.0, 8.0)


def test_kare_dogru_yere_oturur(harita):
    sorgu, maske = harita.tanim[20:36, 30:46].copy(), np.ones((16, 16), bool)
    maske[:5, :5] = False
    sorgu[:5, :5] = 99.0  # bos kosenin tanimi hesaba girmemeli
    skor, dogu, kuzey = skor_haritasi(harita, sorgu, maske)
    (yer, s, _), *_ = tepeler(skor, dogu, kuzey, (1300.0, 4800.0), 300.0, 3)
    assert np.allclose(yer, [1000 + 38 * 8, 5000 - 28 * 8]) and s == pytest.approx(1.0, abs=1e-4)


def test_tepeler_aralikli_ve_yaricap_icinde(harita):
    skor, dogu, kuzey = skor_haritasi(harita, harita.tanim[:16, :16], np.ones((16, 16), bool))
    t = tepeler(skor, dogu, kuzey, (1300.0, 4800.0), 150.0, 5)
    yer = np.array([x[0] for x in t])
    assert (np.hypot(*(yer - [1300, 4800]).T) <= 150).all() and [x[1] for x in t] == sorted([x[1] for x in t])[::-1]
    d = np.hypot(*(yer[:, None] - yer[None]).transpose(2, 0, 1)) + 1e9 * np.eye(len(t))
    assert d.min() >= 60


def test_bos_harita_aday_vermez(harita):
    bos = HucreHaritasi(harita.tanim, np.zeros_like(harita.maske), harita.x0, harita.y0, harita.hucre_m)
    skor, dogu, kuzey = skor_haritasi(bos, harita.tanim[:16, :16], np.ones((16, 16), bool))
    assert tepeler(skor, dogu, kuzey, (1300.0, 4800.0), 300.0, 5) == []


@pytest.fixture
def bos():
    return Raster(np.zeros((960, 1280, 3), np.uint8), np.zeros((960, 1280), bool), 1000.0, 5000.0, 0.5, 32637)


def test_aday_hazir_harita_noktasina_yaslanir(harita, bos):
    dolu = Raster(bos.rgb, ~bos.maske, bos.x0, bos.y0, bos.gsd, bos.epsg)
    dizin = YerlesimDizini(dolu, None, _hucreler=harita)
    (yer, skor, _), *_ = dizin.ara(harita.tanim[20:36, 30:46].astype(np.float32), (1250.0, 4850.0), 150.0, 4)
    assert tuple(yer) in {tuple(m) for m in dizin.izgara}
    assert np.abs(yer - [1304, 4776]).max() <= 25 and skor == pytest.approx(1.0, abs=1e-4)
    iki = [(np.array([1301.0, 4776.0]), 0.9, 0), (np.array([1310.0, 4780.0]), 0.8, 1), (np.array([900.0, 0.0]), 0.7, 2)]
    yasli = dizin.yasla(iki)
    assert [x[1] for x in yasli] == [0.9, 0.7]  # ayni noktaya dusen ikinci aday bosuna eslestirilmez
    assert tuple(yasli[1][0]) == (900.0, 0.0)  # hazir nokta uzaksa yer degismez


def test_dizin_yalniz_cevreyi_arar_ve_geri_yuklenir(harita, bos, tmp_path):
    dizin = YerlesimDizini(bos, None, _hucreler=harita)
    sorgu, merkez = harita.tanim[20:36, 30:46].astype(np.float32), (1250.0, 4850.0)
    bulunan = dizin.ara(sorgu, merkez, 150.0, 4)
    tam = tepeler(*skor_haritasi(harita, sorgu, np.ones((16, 16), bool)), merkez, 150.0, 4)
    assert np.allclose([x[0] for x in bulunan], [x[0] for x in tam])
    assert np.allclose(bulunan[0][0], [1000 + 38 * 8, 5000 - 28 * 8])
    disla = np.hypot(*(dizin.merkezler - bulunan[0][0]).T) < 50
    assert np.hypot(*(dizin.ara(sorgu, merkez, 150.0, 1, disla=disla)[0][0] - bulunan[0][0])) >= 50
    dizin.kaydet(tmp_path / "d.npz")
    geri = YerlesimDizini.yukle(tmp_path / "d.npz", bos, None).ara(sorgu, merkez, 150.0, 4)
    assert np.allclose([x[0] for x in geri], [x[0] for x in bulunan])


def test_dizin_harita_disinda_aday_vermez(harita, bos):
    dizin = YerlesimDizini(bos, None, _hucreler=harita)
    assert dizin.ara(harita.tanim[:16, :16], (90000.0, 4850.0), 300.0, 5) == []
    assert dizin.ara(np.zeros((16, 16, 32)), (1300.0, 4800.0), 300.0, 5) == []
