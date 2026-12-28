"""istatistik modulu testleri."""

import math

import numpy as np
import pytest

from yitik.istatistik import (
    aurc,
    bolunmus_conformal,
    crc_esigi,
    grup_bootstrap,
    grup_ortalamasi,
    oranlar,
    risk_kapsama_egrisi,
)

NAN = float("nan")


def test_oranlar_elle():
    hata = np.array([5.0, 30.0, NAN, 10.0, 50.0])
    kabul = np.array([True, True, False, False, True])
    o = oranlar(hata, kabul)
    assert o.n == 5
    assert o.basari == pytest.approx(2 / 5)
    assert o.yanlis_guven == pytest.approx(2 / 5)
    assert o.kosullu_yanlis_guven == pytest.approx(2 / 3)
    assert o.kullanilabilirlik == pytest.approx(3 / 5)
    assert o.medyan_hata == pytest.approx(20.0)
    assert o.p95_hata == pytest.approx(np.percentile([5, 30, 10, 50], 95))


def test_oranlar_nan_kurallari():
    with pytest.raises(ValueError):
        oranlar(np.array([NAN, 1.0]), np.array([True, False]))
    o = oranlar(np.array([NAN, NAN]), np.array([False, False]))
    assert o.basari == 0.0
    assert o.yanlis_guven == 0.0
    assert math.isnan(o.kosullu_yanlis_guven)
    assert math.isnan(o.medyan_hata)
    assert math.isnan(o.p95_hata)


def test_oranlar_sinir_deger():
    o = oranlar(np.array([25.0, 25.1]), np.array([True, True]))
    assert o.basari == 0.5
    assert o.yanlis_guven == 0.5


def test_grup_ortalamasi():
    d = np.array([1.0, 3.0, NAN, 10.0, NAN])
    g = np.array(["a", "a", "a", "b", "c"])
    m, s = grup_ortalamasi(d, g)
    assert s["a"] == 2.0 and s["b"] == 10.0 and math.isnan(s["c"])
    assert m == pytest.approx(6.0)


def test_bootstrap_eslenik_fark():
    rng = np.random.default_rng(1)
    gruplar = np.repeat(np.arange(20), 10)
    taban = rng.normal(0, 1, 20)[gruplar] + rng.normal(0, 0.1, 200)
    a = taban + 2.0
    t, alt, ust = grup_bootstrap(a, gruplar, tekrar=500, eslenik=taban)
    assert t == pytest.approx(2.0, abs=0.1)
    assert alt <= 2.0 <= ust
    assert alt <= t <= ust
    t2, alt2, ust2 = grup_bootstrap(a, gruplar, tekrar=500, eslenik=taban)
    assert (t, alt, ust) == (t2, alt2, ust2)


def test_crc_k4_sifir_ihlal():
    p = {
        "a": np.array([1.0, 2.0]),
        "b": np.array([3.0, 0.5]),
        "c": np.array([2.5, 1.0]),
        "d": np.array([0.1, 4.0]),
    }
    assert crc_esigi(p, 0.2) == 4.0
    p["d"] = np.array([0.1, np.inf])
    assert crc_esigi(p, 0.2) == np.inf


def test_crc_k3_imkansiz():
    p = {k: np.array([0.1, 0.2]) for k in "abc"}
    assert crc_esigi(p, 0.2) == np.inf


def test_crc_sifir_ve_tekrar():
    p = {k: np.zeros(3) for k in "abcd"}
    assert crc_esigi(p, 0.2) == 0.0


def test_crc_alfa_monoton():
    rng = np.random.default_rng(3)
    p = {str(i): rng.exponential(1.0, 20) for i in range(30)}
    esikler = [crc_esigi(p, a) for a in (0.05, 0.1, 0.2, 0.4)]
    assert all(x >= y for x, y in zip(esikler, esikler[1:], strict=False))
    assert np.isfinite(esikler[-1])


def test_crc_simulasyon_risk():
    rng = np.random.default_rng(7)
    alfa, k = 0.2, 20
    ihlal = []
    for _ in range(300):
        egitim = {str(i): rng.exponential(1.0, 10) for i in range(k)}
        lam = crc_esigi(egitim, alfa)
        yeni = rng.exponential(1.0, 10)
        ihlal.append(np.mean(yeni > lam))
    assert np.mean(ihlal) <= alfa + 0.03


def test_bolunmus_conformal():
    p = {"a": np.arange(1.0, 10.0), "b": np.array([10.0])}
    # n=10, alfa=0.2 -> ceil(11*0.8)=9 -> 9. eleman
    assert bolunmus_conformal(p, 0.2) == 9.0
    assert bolunmus_conformal(p, 0.05) == np.inf
    assert bolunmus_conformal({"a": np.arange(1.0, 100.0)}, 0.1) == 90.0


def test_risk_kapsama_elle_ve_esitlik():
    k, r = risk_kapsama_egrisi(np.array([3.0, 2.0, 1.0]), np.array([0, 0, 1]))
    assert np.allclose(k, [1 / 3, 2 / 3, 1.0])
    assert np.allclose(r, [0, 0, 1 / 3])
    assert aurc(np.array([3.0, 2.0, 1.0]), np.array([0, 0, 1])) == pytest.approx(1 / 9)
    k, r = risk_kapsama_egrisi(np.array([2.0, 2.0, 1.0]), np.array([1, 0, 0]))
    assert np.allclose(k, [2 / 3, 1.0])
    assert np.allclose(r, [0.5, 1 / 3])


def test_aurc_esitlik_puanin_inceligini_odullendirmez():
    """Ek bilgi tasimayan, yalniz esitlikleri bozan puan ortalamada ayni alani verir."""
    rng = np.random.default_rng(0)
    kaba = np.repeat([20.0, 10.0], 5)
    hatali = np.array([0, 0, 0, 0, 1, 1, 1, 0, 1, 1])
    ince = [aurc(kaba + rng.random(10), hatali) for _ in range(4000)]
    assert aurc(kaba, hatali) == pytest.approx(np.mean(ince), abs=0.004)


def test_aurc_siralama():
    rng = np.random.default_rng(0)
    hatali = (rng.random(500) < 0.3).astype(float)
    mukemmel = aurc(1.0 - hatali, hatali)
    rastgele = aurc(rng.random(500), hatali)
    ters = aurc(hatali, hatali)
    assert mukemmel < rastgele < ters
