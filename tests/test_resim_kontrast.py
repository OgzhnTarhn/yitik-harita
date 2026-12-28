"""Yerel kontrast esitleme: karanlik haritayi acar, veri disini siyah birakir, sekli korur."""

import cv2
import numpy as np

from yitik.resim import kontrast_esitle


def test_karanlik_dokuyu_acar_ve_bos_yeri_siyah_birakir():
    rng = np.random.default_rng(0)
    doku = cv2.GaussianBlur(rng.random((400, 500)).astype(np.float32), (0, 0), 4)
    doku = (doku - doku.min()) / np.ptp(doku)
    rgb = np.repeat((5 + 15 * doku).astype(np.uint8)[..., None], 3, axis=2)
    rgb[:60] = 0
    esit = kontrast_esitle(rgb, 100)
    assert esit.shape == rgb.shape and esit.dtype == np.uint8
    assert (esit[:60] == 0).all()
    assert esit[100:].std() > 2 * rgb[100:].std()
    a, b = (g[100:, :, 0].ravel().astype(float) for g in (rgb, esit))
    assert np.corrcoef(a, b)[0, 1] > 0.8  # doku ters donmez
