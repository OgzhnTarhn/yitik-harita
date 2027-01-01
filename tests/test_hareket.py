"""Goruntuden hareket: isaret, olcek, algilayici hatasi, goruntu kaybi."""

import math

import numpy as np
import pytest

from yitik.hareket import SAGLAM_IC, GoruntuHareketi, hareket_olc
from yitik.kamera import Kamera, Poz, goruntuye_izdusur

KAMERA = Kamera(640, 480, 2 * math.atan(0.65))
A = Poz(1000.0, 5000.0, 100.0, 0.7, math.radians(3), math.radians(-2))
B = Poz(1012.0, 5016.0, 102.0, 0.9, math.radians(-4), math.radians(1))


def _esle(a: Poz, b: Poz, adet: int = 400, gurultu: float = 0.0, tohum: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Iki karede de gorunen yer noktalarinin pikselleri."""
    rng = np.random.default_rng(tohum)
    orta = np.array([(a.e + b.e) / 2, (a.n + b.n) / 2])
    en = orta + rng.uniform(-90, 90, (adet * 6, 2))
    ua, ub = goruntuye_izdusur(KAMERA, a, en), goruntuye_izdusur(KAMERA, b, en)
    ic = np.all([(u >= 0).all(1) & (u[:, 0] < 640) & (u[:, 1] < 480) for u in (ua, ub)], axis=0)
    ua, ub = ua[ic][:adet], ub[ic][:adet]
    return ua + rng.normal(0, gurultu, ua.shape), ub + rng.normal(0, gurultu, ub.shape)


def test_hatasiz_algilayiciyla_gercek_yer_degistirmeyi_bulur() -> None:
    h = hareket_olc(KAMERA, *_esle(A, B), A, B)
    assert h is not None
    np.testing.assert_allclose(h.artim, [12.0, 16.0], atol=1e-3)
    assert h.yaw_farki == pytest.approx(0.2, abs=1e-4) and h.ic_sayisi >= 100


def test_yanlis_eslesmeler_ve_piksel_gurultusu_sonucu_bozmaz() -> None:
    ua, ub = _esle(A, B, gurultu=0.7)
    n = len(ub) // 3
    ub[:n] = np.random.default_rng(1).uniform(0, 480, (n, 2))
    h = hareket_olc(KAMERA, ua, ub, A, B)
    assert h is not None and np.hypot(*(h.artim - [12.0, 16.0])) < 0.3


def test_pusula_yanlisi_yolu_dondurur_yukseklik_yanlisi_uzatir() -> None:
    def olc(p: Poz) -> Poz:
        return Poz(0, 0, p.h * 1.04, p.yaw + 0.1, p.pitch, p.roll)

    h = hareket_olc(KAMERA, *_esle(A, B), olc(A), olc(B))
    assert h is not None
    assert np.hypot(*h.artim) == pytest.approx(20.0 * 1.04, abs=0.02)
    # pusula saat yonunde artar: yol da saat yonunde doner
    assert math.atan2(*h.artim) - math.atan2(12.0, 16.0) == pytest.approx(0.1, abs=1e-3)


def test_belirsizlik_egim_hatasinin_gercek_etkisi_kadardir() -> None:
    rng, hatalar, std = np.random.default_rng(3), [], []
    ua, ub = _esle(A, B, gurultu=0.5)
    for _ in range(60):
        d = np.radians(rng.normal(0, 0.7, 4))
        a = Poz(0, 0, A.h, A.yaw, A.pitch + d[0], A.roll + d[1])
        b = Poz(0, 0, B.h, B.yaw, B.pitch + d[2], B.roll + d[3])
        h = hareket_olc(KAMERA, ua, ub, a, b)
        assert h is not None
        hatalar += list(h.artim - [12.0, 16.0])
        std.append(h.std_m)
    assert 0.7 < np.std(hatalar) / np.mean(std) < 1.3


def test_az_eslesmede_sonuc_vermez() -> None:
    ua, ub = _esle(A, B)
    assert hareket_olc(KAMERA, ua[:8], ub[:8], A, B) is None
    assert hareket_olc(KAMERA, np.empty((0, 2)), np.empty((0, 2)), A, B) is None


def _duz_yol(adim: int = 8) -> list[Poz]:
    return [Poz(1000.0 + 6 * i, 5000.0 + 8 * i, 100.0, math.atan2(6, 8)) for i in range(adim)]


def test_goruntu_kaybinda_hiz_surer_sonra_fark_duzelir() -> None:
    yol = _duz_yol()
    yol[4:] = [Poz(p.e + 5.0, p.n, p.h, p.yaw) for p in yol[4:]]  # kayip sirasinda 5 m itilir
    g = GoruntuHareketi(KAMERA, lambda i, j: _esle(yol[i], yol[j]))
    adimlar = [g.ilerle(None if i in (3, 4) else i, p) for i, p in enumerate(yol)]
    assert adimlar[0].kaynak == "ilk" and not adimlar[0].artim.any()
    assert [a.kaynak for a in adimlar[1:]] == ["goruntu"] * 2 + ["tahmin"] * 2 + ["goruntu"] * 3
    np.testing.assert_allclose(adimlar[3].artim, [6, 8], atol=1e-2)
    assert adimlar[4].std_m > adimlar[2].std_m
    toplam = np.sum([a.artim for a in adimlar], axis=0)
    np.testing.assert_allclose(toplam, [yol[-1].e - yol[0].e, yol[-1].n - yol[0].n], atol=0.05)


def test_donuste_eslesme_tutmazsa_yeni_kareden_surer() -> None:
    yol = _duz_yol()
    bos = np.empty((0, 2))
    g = GoruntuHareketi(KAMERA, lambda i, j: _esle(yol[i], yol[j]) if j - i == 1 else (bos, bos))
    kaynak = [g.ilerle(None if i in (3, 4) else i, p).kaynak for i, p in enumerate(yol)]
    assert kaynak == ["ilk", "goruntu", "goruntu", "tahmin", "tahmin", "tahmin", "goruntu", "goruntu"]


def test_az_noktali_hareket_sayilmaz_ve_donuste_belirsizlik_sureyle_buyur() -> None:
    yol = [Poz(20.0 * i, 0.0, 60.0, math.pi / 2) for i in range(4)] + [Poz(70.0, 50.0, 60.0, -math.pi / 2)]
    sahte = _esle(yol[0], Poz(3.0, 0.0, 60.0, -math.pi / 2), adet=30)  # ortak yer yok; az sayida nokta uyusuyor

    def esle(i, j):
        return sahte if j == 4 else _esle(yol[i], yol[j])

    eski, yeni = GoruntuHareketi(KAMERA, esle), GoruntuHareketi(KAMERA, esle, en_az_ic=SAGLAM_IC)
    for g, kaynak in ((eski, "goruntu"), (yeni, "tahmin")):
        son = [g.ilerle(i, p, 11.0 if i == 4 else 3.0) for i, p in enumerate(yol)][-1]
        assert son.kaynak == kaynak
    assert not son.artim.any() and son.std_m == pytest.approx(0.7 * 20 * 11 / 3, rel=0.05)


def test_duz_ucusta_olculemeyen_adim_gecen_sureyle_uzar() -> None:
    yol, bos = [Poz(0.0, 20.0 * i, 60.0, 0.0) for i in range(4)], np.empty((0, 2))
    g = GoruntuHareketi(KAMERA, lambda i, j: (bos, bos) if j == 3 else _esle(yol[i], yol[j]))
    son = [g.ilerle(i, p, 6.0 if i == 3 else 3.0) for i, p in enumerate(yol)][-1]
    np.testing.assert_allclose(son.artim, [0, 40], atol=0.1)
    assert son.std_m == pytest.approx(10, rel=0.05)
