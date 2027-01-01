"""Genis gorus: gecmis kareler dogru yere dizilir, olcek ve merkez korunur."""

import math

import cv2
import numpy as np

from yitik.genis_gorus import GenisGorus, GenisParca, kare_gecisi
from yitik.kamera import Kamera, Poz, goruntuye_izdusur, yer_homografisi, yere_izdusur

KAMERA = Kamera(640, 480, 2 * math.atan(320 / 485))


def yer(boy=1600, gsd=0.25, seed=3):
    """Merkezi (0, 0) olan, yumusatilmis rastgele yer resmi."""
    g = np.random.default_rng(seed).integers(0, 255, (boy // 8, boy // 8, 3), np.uint8)
    return cv2.resize(g, (boy, boy), interpolation=cv2.INTER_CUBIC), gsd


def kare_cek(resim, gsd, kamera, p):
    kaydir = np.array([[1, 0, p.e], [0, 1, p.n], [0, 0, 1.0]])
    piksel = np.array([[1 / gsd, 0, resim.shape[1] / 2], [0, -1 / gsd, resim.shape[0] / 2], [0, 0, 1.0]])
    h = yer_homografisi(kamera, p) @ np.linalg.inv(piksel @ kaydir)
    return cv2.warpPerspective(resim, h, (kamera.genislik, kamera.yukseklik))


def gecis(a, b, rng):
    uv = rng.uniform([0, 0], [639, 479], (60, 2))
    uv_b = goruntuye_izdusur(KAMERA, b, yere_izdusur(KAMERA, a, uv))
    uv_b[:10] += rng.uniform(40, 90, (10, 2))  # yanlis eslesmeler
    return kare_gecisi(uv, uv_b)


def test_dizilen_kareler_ayni_yeri_gosterir():
    resim, gsd = yer()
    yol = [Poz(4.0 * i, 18.0 * i, 60 + i % 2, 0.02 * i) for i in range(6)]
    g, rng = GenisGorus(KAMERA, 6, 60.0), np.random.default_rng(1)
    for i, p in enumerate(yol):
        genis = g.ekle(kare_cek(resim, gsd, KAMERA, p), gecis(yol[i - 1], p, rng) if i else None)
    beklenen = kare_cek(resim, gsd, g.kamera, yol[-1])
    dolu = genis.any(-1)
    assert dolu.mean() > 0.3  # tek kare alanin beste birini doldurur
    assert np.abs(genis[dolu].astype(int) - beklenen[dolu]).mean() < 12


def test_gecis_yoksa_eski_kareler_birakilir():
    beyaz = np.full((480, 640, 3), 200, np.uint8)
    g = GenisGorus(KAMERA, 4, 60.0)
    tek = g.ekle(beyaz, None).any(-1).mean()
    kayik = np.array([[1, 0, 0], [0, 1, 200], [0, 0, 1.0]])
    assert g.ekle(beyaz, kayik).any(-1).mean() > 1.2 * tek
    assert g.ekle(beyaz, None).any(-1).mean() == tek


def test_az_eslesmede_gecis_yok():
    assert kare_gecisi(np.zeros((5, 2)), np.zeros((5, 2))) is None


def test_parcalar_gidilen_yol_kadar_kayar():
    """Dunya sabit, arac geziyor: birlestirilmis parcanin dolu her pikseli dunyadaki yeriyle ayni olmali."""
    dunya = np.random.default_rng(0).integers(1, 255, (400, 400, 3), np.uint8)
    g, yer, parca = GenisParca(0.5, 3), np.array([200, 200]), None  # satir, sutun
    for artim in (None, (10.0, 5.0), (-4.0, 12.0), (15.0, 0.0)):
        if artim is not None:
            yer = yer + [round(-artim[1] / 0.5), round(artim[0] / 0.5)]
        parca = dunya[yer[0] - 50 : yer[0] + 50, yer[1] - 50 : yer[1] + 50].copy()
        beklenen = parca.copy()
        parca[:, :30] = 0  # kare parcayi tam doldurmuyor
        sonuc = g.ekle(parca, None if artim is None else np.array(artim))
        dolu = sonuc.any(-1)
        assert (sonuc[dolu] == beklenen[dolu]).all()
    assert dolu.mean() > parca.any(-1).mean() + 0.1  # eski kareler bos yeri doldurdu


def test_parca_hareket_bilinmeyince_eskiyi_birakir():
    g, a, b = GenisParca(0.5), np.full((20, 20, 3), 9, np.uint8), np.zeros((20, 20, 3), np.uint8)
    b[:5] = 7
    g.ekle(a, None)
    assert (g.ekle(b, None) == b).all()
    assert (g.ekle(a, np.array([500.0, 0.0])) == a).all()  # cok uzaktaki eski kare ortusmez
