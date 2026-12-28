"""Yercekimi hizali 4-DOF konum cozucu testleri."""

from __future__ import annotations

import math

import numpy as np

from yitik.kamera import Kamera, Poz, yere_izdusur
from yitik.konum import KonumSonucu, benzerlik_en_kucuk_kareler, konum_coz


def _ornek_kamera() -> Kamera:
    return Kamera(genislik=640, yukseklik=480, yatay_fov=math.radians(60.0))


def _sentetik_eslesme_uret(
    kamera: Kamera,
    poz: Poz,
    sayi: int,
    rng: np.random.Generator,
    gurultu_m: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    uv = np.column_stack(
        [
            rng.uniform(20.0, kamera.genislik - 20.0, size=sayi),
            rng.uniform(20.0, kamera.yukseklik - 20.0, size=sayi),
        ]
    )
    en = yere_izdusur(kamera, poz, uv)
    if gurultu_m > 0.0:
        en = en + rng.normal(0.0, gurultu_m, size=en.shape)
    return uv, en


def _aci_farki(a: float, b: float) -> float:
    return abs(math.atan2(math.sin(a - b), math.cos(a - b)))


def test_gurultusuz_tam_kurtarma() -> None:
    """Gurultusuz ve aykirisiz eslesmelerde e, n, h ve yaw 1e-3 m icinde kurtarilir."""
    kamera = _ornek_kamera()
    poz = Poz(
        e=450_123.4,
        n=4_410_987.6,
        h=145.0,
        yaw=math.radians(-62.0),
        pitch=math.radians(5.0),
        roll=math.radians(-4.0),
    )
    rng = np.random.default_rng(1)
    uv, en = _sentetik_eslesme_uret(kamera, poz, 30, rng)

    rg = kamera.birim_yer(uv, poz.pitch, poz.roll)
    e0, n0, a, b = benzerlik_en_kucuk_kareler(rg, en)
    assert abs(e0 - poz.e) < 1e-6
    assert abs(n0 - poz.n) < 1e-6
    assert abs(math.hypot(a, b) - poz.h) < 1e-6
    assert _aci_farki(math.atan2(b, a), poz.yaw) < 1e-8

    sonuc = konum_coz(kamera, uv, en, pitch=poz.pitch, roll=poz.roll, tohum=0)
    assert isinstance(sonuc, KonumSonucu)
    assert math.hypot(sonuc.e - poz.e, sonuc.n - poz.n) < 1e-3
    assert abs(sonuc.h - poz.h) < 1e-3
    assert _aci_farki(sonuc.yaw, poz.yaw) < 1e-5
    assert sonuc.ic_sayisi == 30
    assert math.isclose(sonuc.ic_orani, 1.0, abs_tol=1e-9)
    assert sonuc.rms_m < 1e-6
    assert sonuc.kovaryans.shape == (2, 2)
    assert 0.0 < sonuc.yayilim <= 1.0
    assert sonuc.ic_maske.shape == (30,)
    assert sonuc.ic_maske.dtype == bool
    assert int(sonuc.ic_maske.sum()) == 30


def test_yuzde_60_aykiri_ve_gurultu_ile_kurtarma() -> None:
    """Yuzde 60 rastgele aykiri ve 0.3 m gurultu altinda konum 0.5 m icinde kurtarilir."""
    kamera = _ornek_kamera()
    poz = Poz(
        e=480_000.0,
        n=4_420_000.0,
        h=180.0,
        yaw=math.radians(115.0),
        pitch=math.radians(-3.0),
        roll=math.radians(2.5),
    )
    rng = np.random.default_rng(11)
    ic_uv, ic_en = _sentetik_eslesme_uret(kamera, poz, 40, rng, gurultu_m=0.3)

    aykiri_sayisi = 60
    aykiri_uv = np.column_stack(
        [
            rng.uniform(0.0, kamera.genislik - 1.0, size=aykiri_sayisi),
            rng.uniform(0.0, kamera.yukseklik - 1.0, size=aykiri_sayisi),
        ]
    )
    aykiri_en = np.column_stack(
        [
            rng.uniform(poz.e - 300.0, poz.e + 300.0, size=aykiri_sayisi),
            rng.uniform(poz.n - 300.0, poz.n + 300.0, size=aykiri_sayisi),
        ]
    )

    uv = np.vstack([ic_uv, aykiri_uv])
    en = np.vstack([ic_en, aykiri_en])

    sonuc = konum_coz(kamera, uv, en, pitch=poz.pitch, roll=poz.roll, tekrar=2000, tohum=5)
    assert sonuc is not None
    assert math.hypot(sonuc.e - poz.e, sonuc.n - poz.n) < 0.5
    assert abs(sonuc.h - poz.h) < 1.5
    assert _aci_farki(sonuc.yaw, poz.yaw) < math.radians(1.0)
    assert sonuc.ic_sayisi >= 35


def test_az_eslesme_ve_rastgele_eslesme_none_doner() -> None:
    """5 eslesmede ve tum eslesmeler rastgele oldugunda None doner."""
    kamera = _ornek_kamera()
    poz = Poz(e=400_000.0, n=4_400_000.0, h=120.0, yaw=0.0)
    rng = np.random.default_rng(21)

    uv5, en5 = _sentetik_eslesme_uret(kamera, poz, 5, rng)
    assert konum_coz(kamera, uv5, en5, pitch=0.0, roll=0.0, en_az_ic=6) is None

    uv_rand = np.column_stack([rng.uniform(0, 640, size=60), rng.uniform(0, 480, size=60)])
    en_rand = np.column_stack([rng.uniform(0, 1000, size=60), rng.uniform(0, 1000, size=60)])
    assert konum_coz(kamera, uv_rand, en_rand, pitch=0.0, roll=0.0, en_az_ic=12, tohum=3) is None


def test_pusula_ve_yukseklik_kapilari() -> None:
    """Pusula ve yukseklik kapilari uyumsuz cozumleri reddeder, uyumlulari kabul eder."""
    kamera = _ornek_kamera()
    poz = Poz(e=420_000.0, n=4_450_000.0, h=150.0, yaw=math.radians(30.0))
    rng = np.random.default_rng(31)
    uv, en = _sentetik_eslesme_uret(kamera, poz, 25, rng)

    red_yaw = konum_coz(
        kamera,
        uv,
        en,
        pitch=0.0,
        roll=0.0,
        yaw_olcum=poz.yaw + math.pi / 2.0,
        yaw_tolerans=math.radians(30.0),
    )
    assert red_yaw is None

    kabul_yaw = konum_coz(
        kamera,
        uv,
        en,
        pitch=0.0,
        roll=0.0,
        yaw_olcum=poz.yaw + math.radians(10.0),
        yaw_tolerans=math.radians(30.0),
    )
    assert kabul_yaw is not None

    red_h = konum_coz(
        kamera,
        uv,
        en,
        pitch=0.0,
        roll=0.0,
        h_olcum=300.0,
        h_tolerans=0.25,
    )
    assert red_h is None

    kabul_h = konum_coz(
        kamera,
        uv,
        en,
        pitch=0.0,
        roll=0.0,
        h_olcum=160.0,
        h_tolerans=0.25,
    )
    assert kabul_h is not None


def test_determinizm_ve_kopya_eleme() -> None:
    """Ayni tohum deterministik sonuc verir ve kopya eslesmeler iki kez sayilmaz."""
    kamera = _ornek_kamera()
    poz = Poz(e=430_000.0, n=4_430_000.0, h=130.0, yaw=math.radians(-20.0))
    rng = np.random.default_rng(41)
    uv, en = _sentetik_eslesme_uret(kamera, poz, 15, rng, gurultu_m=0.2)

    s1 = konum_coz(kamera, uv, en, pitch=0.0, roll=0.0, tohum=77)
    s2 = konum_coz(kamera, uv, en, pitch=0.0, roll=0.0, tohum=77)
    assert s1 is not None and s2 is not None
    assert s1.e == s2.e and s1.n == s2.n and s1.h == s2.h and s1.yaw == s2.yaw
    assert np.array_equal(s1.ic_maske, s2.ic_maske)

    # 5 tekil eslesmeyi ayni yuvarlama kovasinda kopyalayarak 15'e cikar: en_az_ic=6 icin None donmeli
    uv_az = np.rint(uv[:5])
    en_az = np.rint(en[:5] * 2.0) / 2.0
    uv_kopya = np.vstack([uv_az, uv_az + 0.1, uv_az - 0.1])
    en_kopya = np.vstack([en_az, en_az + 0.05, en_az - 0.05])
    assert konum_coz(kamera, uv_kopya, en_kopya, pitch=0.0, roll=0.0, en_az_ic=6, tohum=0) is None

    # 15 tekil + 10 tam kopya: ic_sayisi 15'i gecmemeli
    uv_karisik = np.vstack([uv, uv[:10]])
    en_karisik = np.vstack([en, en[:10]])
    s_karisik = konum_coz(kamera, uv_karisik, en_karisik, pitch=0.0, roll=0.0, tohum=77)
    assert s_karisik is not None
    assert s_karisik.ic_sayisi <= 15
    assert int(s_karisik.ic_maske.sum()) == s_karisik.ic_sayisi


def test_kovaryans_daha_fazla_ic_nokta_ile_kuculur() -> None:
    """Ic nokta sayisi arttikca konum kovaryansi kuculur."""
    kamera = _ornek_kamera()
    poz = Poz(e=460_000.0, n=4_460_000.0, h=140.0, yaw=math.radians(15.0))
    rng = np.random.default_rng(51)
    uv_az, en_az = _sentetik_eslesme_uret(kamera, poz, 12, rng, gurultu_m=0.1)
    uv_cok, en_cok = _sentetik_eslesme_uret(kamera, poz, 80, rng, gurultu_m=0.1)

    s_az = konum_coz(kamera, uv_az, en_az, pitch=0.0, roll=0.0, tohum=0)
    s_cok = konum_coz(kamera, uv_cok, en_cok, pitch=0.0, roll=0.0, tohum=0)
    assert s_az is not None and s_cok is not None
    assert float(np.trace(s_cok.kovaryans)) < float(np.trace(s_az.kovaryans))
