"""Goruntu kalitesi ve doku olculeri: neden ayriminda kullanilan, eslestiriciden bagimsiz sayilar."""

from __future__ import annotations

import cv2
import numpy as np

DUZ_ESIK = 6.0  # yerel sapmasi bundan kucuk hucre dokusuz sayilir (0-255 olcegi)


def gorunum(rgb: np.ndarray, hucre: int = 32) -> dict[str, float]:
    """Parlaklik, kontrast, kontrasttan arindirilmis netlik ve dokusuz hucre oranini verir; siyah dolgu sayilmaz."""
    gri = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    dolu = rgb.max(axis=-1) > 0
    if dolu.sum() < hucre * hucre:
        return {"parlaklik": 0.0, "kontrast": 0.0, "netlik": 0.0, "duz_oran": 1.0}
    ic = cv2.erode(dolu.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    sapma = float(gri[dolu].std())
    lap = cv2.Laplacian(gri, cv2.CV_32F, ksize=3)
    netlik = float(lap[ic].std() / max(sapma, 1.0)) if ic.any() else 0.0
    h, w = (s // hucre * hucre for s in gri.shape)

    def bol(a: np.ndarray) -> np.ndarray:
        return a[:h, :w].reshape(h // hucre, hucre, w // hucre, hucre)

    tam = bol(dolu).mean(axis=(1, 3)) > 0.95
    yerel = bol(gri).std(axis=(1, 3))
    duz = float((yerel[tam] < DUZ_ESIK).mean()) if tam.any() else 1.0
    return {"parlaklik": float(gri[dolu].mean()), "kontrast": sapma, "netlik": netlik, "duz_oran": duz}
