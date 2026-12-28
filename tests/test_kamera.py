"""Kamera projeksiyon, goruntu uretimi ve bozma testleri."""

from __future__ import annotations

import math

import numpy as np
import pytest

from yitik.kamera import (
    Kamera,
    Poz,
    boz,
    goruntuye_izdusur,
    kare_uret,
    yer_homografisi,
    yere_izdusur,
)


def _ornek_kamera() -> Kamera:
    return Kamera(genislik=640, yukseklik=480, yatay_fov=math.radians(60.0))


def test_gidis_donus_izdusum_rastgele_egimli_pozlar() -> None:
    """Rastgele egimli pozlarda yere ve goruntuye izdusum gidis-donus hatasi 1e-6 m altindadir."""
    kamera = _ornek_kamera()
    rng = np.random.default_rng(42)

    for _ in range(25):
        poz = Poz(
            e=float(rng.uniform(400_000.0, 500_000.0)),
            n=float(rng.uniform(4_400_000.0, 4_500_000.0)),
            h=float(rng.uniform(50.0, 400.0)),
            yaw=float(rng.uniform(-math.pi, math.pi)),
            pitch=float(rng.uniform(math.radians(-10.0), math.radians(10.0))),
            roll=float(rng.uniform(math.radians(-10.0), math.radians(10.0))),
        )
        uv = np.column_stack(
            [
                rng.uniform(0.0, kamera.genislik - 1.0, size=40),
                rng.uniform(0.0, kamera.yukseklik - 1.0, size=40),
            ]
        )
        en = yere_izdusur(kamera, poz, uv)
        uv_geri = goruntuye_izdusur(kamera, poz, en)
        en_geri = yere_izdusur(kamera, poz, uv_geri)

        assert np.max(np.linalg.norm(en_geri - en, axis=1)) < 1e-6
        assert np.max(np.linalg.norm(uv_geri - uv, axis=1)) < 1e-6


def test_yatay_kamera_kuzey_ve_dogu_yonelimleri() -> None:
    """Yatay kamerada merkez, ust ve sag yonler kuzey/dogu konvansiyonuna uyar."""
    kamera = _ornek_kamera()
    cx = (kamera.genislik - 1) / 2.0
    cy = (kamera.yukseklik - 1) / 2.0
    noktalar = np.array(
        [
            [cx, cy],
            [cx, 0.0],
            [kamera.genislik - 1.0, cy],
        ],
        dtype=np.float64,
    )

    poz_kuzey = Poz(e=1000.0, n=2000.0, h=100.0, yaw=0.0)
    en_kuzey = yere_izdusur(kamera, poz_kuzey, noktalar)
    assert np.allclose(en_kuzey[0], [1000.0, 2000.0], atol=1e-9)
    assert math.isclose(en_kuzey[1, 0], 1000.0, abs_tol=1e-9)
    assert en_kuzey[1, 1] > 2000.0
    assert en_kuzey[2, 0] > 1000.0
    assert math.isclose(en_kuzey[2, 1], 2000.0, abs_tol=1e-9)

    poz_dogu = Poz(e=1000.0, n=2000.0, h=100.0, yaw=math.pi / 2.0)
    en_dogu = yere_izdusur(kamera, poz_dogu, noktalar)
    assert np.allclose(en_dogu[0], [1000.0, 2000.0], atol=1e-9)
    assert en_dogu[1, 0] > 1000.0
    assert math.isclose(en_dogu[1, 1], 2000.0, abs_tol=1e-9)
    assert math.isclose(en_dogu[2, 0], 1000.0, abs_tol=1e-9)
    assert en_dogu[2, 1] < 2000.0


def test_pozitif_pitch_ve_roll_isaretleri() -> None:
    """Pozitif pitch ileri (g > 0), pozitif roll saga (r > 0) kaydirir."""
    kamera = _ornek_kamera()
    merkez = np.array([[(kamera.genislik - 1) / 2.0, (kamera.yukseklik - 1) / 2.0]], dtype=np.float64)
    aci = math.radians(8.0)

    rg_pitch = kamera.birim_yer(merkez, pitch=aci, roll=0.0)
    assert math.isclose(rg_pitch[0, 0], 0.0, abs_tol=1e-12)
    assert math.isclose(rg_pitch[0, 1], math.tan(aci), rel_tol=1e-9)

    rg_roll = kamera.birim_yer(merkez, pitch=0.0, roll=aci)
    assert math.isclose(rg_roll[0, 0], math.tan(aci), rel_tol=1e-9)
    assert math.isclose(rg_roll[0, 1], 0.0, abs_tol=1e-12)


def test_yer_homografisi_goruntuye_izdusum_ile_uyusur() -> None:
    """yer_homografisi goruntuye_izdusur ile ayni piksel koordinatlarini verir."""
    kamera = _ornek_kamera()
    poz = Poz(
        e=512_345.0,
        n=4_412_345.0,
        h=180.0,
        yaw=math.radians(37.0),
        pitch=math.radians(-6.0),
        roll=math.radians(4.5),
    )
    rng = np.random.default_rng(7)
    uv = np.column_stack(
        [
            rng.uniform(0.0, kamera.genislik - 1.0, size=30),
            rng.uniform(0.0, kamera.yukseklik - 1.0, size=30),
        ]
    )
    en = yere_izdusur(kamera, poz, uv)
    uv_beklenen = goruntuye_izdusur(kamera, poz, en)

    h_mat = yer_homografisi(kamera, poz)
    assert h_mat.shape == (3, 3)

    fark = np.column_stack([en[:, 0] - poz.e, en[:, 1] - poz.n, np.ones(len(en))])
    proj = fark @ h_mat.T
    uv_hom = proj[:, :2] / proj[:, 2:3]

    assert np.max(np.linalg.norm(uv_hom - uv_beklenen, axis=1)) < 1e-6


def test_kare_uret_renkli_kareler_ve_gecerli_oran() -> None:
    """kare_uret bilinen dunya konumlarindaki renkli kareleri dogru piksele yerlestirir."""
    kamera = Kamera(genislik=320, yukseklik=240, yatay_fov=math.radians(60.0))
    gsd = 0.25
    x0 = 500_000.0
    y0 = 4_400_500.0
    yukseklik_px = 2000
    genislik_px = 2000

    rgb = np.zeros((yukseklik_px, genislik_px, 3), dtype=np.uint8)
    maske = np.ones((yukseklik_px, genislik_px), dtype=bool)

    hedefler = [
        (500_250.0, 4_400_250.0, (255, 0, 0)),
        (500_275.0, 4_400_265.0, (0, 255, 0)),
        (500_230.0, 4_400_235.0, (0, 0, 255)),
    ]
    yari_kare_px = 10
    for e_k, n_k, renk in hedefler:
        col = int(round((e_k - x0) / gsd - 0.5))
        row = int(round((y0 - n_k) / gsd - 0.5))
        rgb[row - yari_kare_px : row + yari_kare_px + 1, col - yari_kare_px : col + yari_kare_px + 1] = renk

    poz = Poz(
        e=500_250.0,
        n=4_400_250.0,
        h=160.0,
        yaw=math.radians(25.0),
        pitch=math.radians(4.0),
        roll=math.radians(-3.0),
    )
    kare, gecerli_oran = kare_uret(rgb, maske, x0, y0, gsd, kamera, poz)

    assert kare.shape == (kamera.yukseklik, kamera.genislik, 3)
    assert kare.dtype == np.uint8
    assert gecerli_oran == pytest.approx(1.0, abs=1e-6)

    for e_k, n_k, renk in hedefler:
        uv_beklenen = goruntuye_izdusur(kamera, poz, np.array([[e_k, n_k]]))[0]
        kanal = int(np.argmax(renk))
        diger_kanallar = [k for k in range(3) if k != kanal]
        secili = (kare[:, :, kanal] > 180) & (kare[:, :, diger_kanallar[0]] < 50) & (kare[:, :, diger_kanallar[1]] < 50)
        ys, xs = np.nonzero(secili)
        assert len(xs) > 0
        merkez_uv = np.array([float(np.mean(xs)), float(np.mean(ys))])
        assert np.linalg.norm(merkez_uv - uv_beklenen) < 1.5

    poz_kenar = Poz(e=x0, n=4_400_250.0, h=160.0, yaw=0.0)
    _, oran_kenar = kare_uret(rgb, maske, x0, y0, gsd, kamera, poz_kenar)
    assert 0.45 <= oran_kenar <= 0.55


def test_boz_deterministik_ve_sekil_korur() -> None:
    """boz ayni tohumla deterministik sonuc uretir ve sekil/veri tipini korur."""
    rng_goruntu = np.random.default_rng(123)
    kare = rng_goruntu.integers(0, 256, size=(120, 160, 3), dtype=np.uint8)

    sonuc1 = boz(kare, np.random.default_rng(99), bulaniklik_px=5.0, parlaklik=10.0, kontrast=1.15, jpeg=75)
    sonuc2 = boz(kare, np.random.default_rng(99), bulaniklik_px=5.0, parlaklik=10.0, kontrast=1.15, jpeg=75)

    assert sonuc1.shape == kare.shape
    assert sonuc1.dtype == np.uint8
    assert np.array_equal(sonuc1, sonuc2)
    assert not np.array_equal(sonuc1, kare)
