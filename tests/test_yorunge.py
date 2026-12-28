"""Yorunge ve odometri modulu icin birim testleri."""

from __future__ import annotations

import math

import numpy as np

from yitik import yorunge


def _en_gecerli_mi(en: np.ndarray, gecerli: np.ndarray, x0: float, y0: float, gsd: float) -> bool:
    """Verilen EN noktalarinin tamamini gecerli merkez maskesinde denetler."""
    h, w = gecerli.shape
    sutun = np.floor((en[:, 0] - x0) / gsd).astype(int)
    satir = np.floor((y0 - en[:, 1]) / gsd).astype(int)
    icinde = (satir >= 0) & (satir < h) & (sutun >= 0) & (sutun < w)
    if not np.all(icinde):
        return False
    return bool(np.all(gecerli[satir, sutun]))


def test_gecerli_merkezler_ve_kare_noktalari_aralik() -> None:
    """Secilen kare noktalari gecerli merkezlerde kalmali ve minimum araliga uymalidir."""
    maske = np.ones((120, 120), dtype=bool)
    maske[50:65, 50:65] = False
    x0, y0, gsd = 500000.0, 4100120.0, 1.0
    yaricap_m = 5.0

    gecerli = yorunge.gecerli_merkezler(maske, x0, y0, gsd, yaricap_m)
    assert gecerli.shape == maske.shape
    assert not gecerli[0, 60]
    assert not gecerli[48, 55]

    rng = np.random.default_rng(42)
    noktalar = yorunge.kare_noktalari(
        maske, x0, y0, gsd, yaricap_m=yaricap_m, adet=40, en_az_aralik_m=12.0, rng=rng
    )
    assert noktalar.shape[1] == 2
    assert len(noktalar) >= 10
    assert _en_gecerli_mi(noktalar, gecerli, x0, y0, gsd)

    fark = noktalar[:, None, :] - noktalar[None, :, :]
    mesafe = np.linalg.norm(fark, axis=2)
    np.fill_diagonal(mesafe, np.inf)
    assert float(np.min(mesafe)) >= 12.0 - 1e-9


def test_yorunge_uret_adim_gecerlilik_donus_ve_kucuk_maske() -> None:
    """Uretilen yorunge sabit adimli, gecerli ve donus sinirli olmalidir."""
    maske = np.ones((200, 200), dtype=bool)
    x0, y0, gsd = 500000.0, 4100200.0, 1.0
    yaricap_m = 8.0
    adim_m = 5.0
    uzunluk_m = 150.0

    gecerli = yorunge.gecerli_merkezler(maske, x0, y0, gsd, yaricap_m)
    rng = np.random.default_rng(123)
    yol = yorunge.yorunge_uret(maske, x0, y0, gsd, yaricap_m, uzunluk_m, adim_m, rng)
    assert yol is not None
    assert yol.shape[1] == 2
    assert (len(yol) - 1) * adim_m >= 0.5 * uzunluk_m

    adimlar = np.diff(yol, axis=0)
    uzunluklar = np.linalg.norm(adimlar, axis=1)
    assert np.allclose(uzunluklar, adim_m, atol=1e-6)
    assert _en_gecerli_mi(yol, gecerli, x0, y0, gsd)

    yonler = np.arctan2(adimlar[:, 0], adimlar[:, 1])
    donusler = np.abs((np.diff(yonler) + math.pi) % (2.0 * math.pi) - math.pi)
    assert float(np.max(donusler)) <= math.radians(20.0) + 1e-6

    kucuk = np.ones((10, 10), dtype=bool)
    assert yorunge.yorunge_uret(kucuk, x0, y0, gsd, yaricap_m=8.0, uzunluk_m=100.0, adim_m=5.0, rng=rng) is None


def test_odometri_sifir_gurultu_ve_determinizm() -> None:
    """Sifir gurultulu model tam artimlari donmeli ve ayni tohum ayni sonucu uretmelidir."""
    yol = np.column_stack([np.linspace(0.0, 100.0, 21), np.linspace(0.0, 40.0, 21)])
    sifir_model = yorunge.OdometriModeli(olcek_std=0.0, yon_kayma_std=0.0, beyaz_std_m=0.0)
    artim = yorunge.odometri_uret(yol, sifir_model, np.random.default_rng(7))
    assert np.allclose(artim, np.diff(yol, axis=0), atol=1e-12)
    assert np.allclose(yorunge.yollari_topla(yol[0], artim), yol, atol=1e-12)

    model = yorunge.OdometriModeli()
    a1 = yorunge.odometri_uret(yol, model, np.random.default_rng(99))
    a2 = yorunge.odometri_uret(yol, model, np.random.default_rng(99))
    assert np.array_equal(a1, a2)


def test_odometri_kayma_istatistiksel_buyume() -> None:
    """200 tohum uzerinden odometri kaymasi uzunlukla buyumeli ve olcek_std*uzunluk mertebesinde olmalidir."""
    model = yorunge.OdometriModeli(olcek_std=0.02, yon_kayma_std=float(np.deg2rad(0.5)), beyaz_std_m=0.3)
    kisa_uzunluk = 100.0
    uzun_uzunluk = 1000.0
    kisa_yol = np.column_stack([np.linspace(0.0, kisa_uzunluk, 21), np.zeros(21)])
    uzun_yol = np.column_stack([np.linspace(0.0, uzun_uzunluk, 201), np.zeros(201)])

    kisa_hata = []
    uzun_hata = []
    for tohum in range(200):
        rng_k = np.random.default_rng(tohum)
        rng_u = np.random.default_rng(tohum + 1000)
        k_son = yorunge.yollari_topla(kisa_yol[0], yorunge.odometri_uret(kisa_yol, model, rng_k))[-1]
        u_son = yorunge.yollari_topla(uzun_yol[0], yorunge.odometri_uret(uzun_yol, model, rng_u))[-1]
        kisa_hata.append(float(np.linalg.norm(k_son - kisa_yol[-1])))
        uzun_hata.append(float(np.linalg.norm(u_son - uzun_yol[-1])))

    ort_kisa = float(np.mean(kisa_hata))
    ort_uzun = float(np.mean(uzun_hata))
    assert ort_uzun > ort_kisa * 3.0
    beklenen = model.olcek_std * uzun_uzunluk
    assert 0.25 * beklenen <= ort_uzun <= 10.0 * beklenen
