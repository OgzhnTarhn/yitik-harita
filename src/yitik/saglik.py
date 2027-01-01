"""Ucustan once harita sagligi (ADR 0025): yalniz haritaya bakip konumun nerede bulunacagini kestirir."""

import cv2
import numpy as np

from .yerlesim import HUCRE, HucreHaritasi, SkorHesabi

ARAMA_M, KENDI_M = 300.0, 60.0  # aramanin yaricapi; bundan yakini "ayni yer" sayilir


def doku(p: np.ndarray) -> dict[str, float]:
    """0,5 m pikselli RGB parcadan doku, renk ve tekrar olculeri."""
    f = p.astype(np.float32)
    g = cv2.cvtColor(p, cv2.COLOR_RGB2GRAY).astype(np.float32)
    top = f.sum(-1) + 1e-3
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    b = np.hypot(gx, gy)
    ince, kalin = g - cv2.GaussianBlur(g, (0, 0), 1), cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 4)
    kose = cv2.cornerMinEigenVal(g, 5, 3)
    a = np.abs(np.fft.fft2(g - g.mean())) ** 2
    oto = np.fft.fftshift(np.fft.ifft2(a).real)
    oto /= oto.max() + 1e-9
    n = oto.shape[0] // 2
    Y, X = np.ogrid[-n : oto.shape[0] - n, -n : oto.shape[1] - n]
    halka = (np.hypot(X, Y) > 16) & (np.hypot(X, Y) < 100)  # 8-50 m: tekrar eden desen
    d = np.arctan2(gy, gx) * 4
    return {k: float(v) for k, v in {
        "std": g.std(), "ort": g.mean(), "kenar": np.log1p(b.mean()), "ince": np.log1p(ince.std()),
        "kalin": np.log1p(kalin.std()), "ince_kalin": ince.std() / (kalin.std() + 1e-3),
        "kose": np.log1p(np.percentile(kose, 95)), "kose_orani": (kose > 50).mean(),
        "yesil": ((2 * f[..., 1] - f[..., 0] - f[..., 2]) / top).mean(), "koyu": (g < 40).mean(),
        "duz": (cv2.blur(b, (15, 15)) < 15).mean(), "tekrar": oto[halka].max(),
        "dikgen": np.abs((b * np.exp(1j * d)).sum()) / (b.sum() + 1e-3), "renk": f.std(-1).mean(),
    }.items()}  # fmt: skip


def benzersizlik(h: HucreHaritasi, hesap: SkorHesabi, merkez) -> dict[str, float] | None:
    """Parca, cevresindeki oteki yerlere ne kadar benziyor; harita disina tasan yerde None."""
    i, j = round((h.y0 - merkez[1]) / h.hucre_m), round((merkez[0] - h.x0) / h.hucre_m)
    n = HUCRE // 2
    if i < n or j < n or i + n > h.maske.shape[0] or j + n > h.maske.shape[1]:
        return None
    dilim = np.s_[i - n : i + n, j - n : j + n]
    skor, dogu, kuzey = hesap(h.tanim[dilim].astype(np.float32), h.maske[dilim])
    uzak = np.hypot(dogu[None] - merkez[0], kuzey[:, None] - merkez[1])
    baska = skor[np.isfinite(skor) & (uzak > KENDI_M) & (uzak <= ARAMA_M)]
    yakin = skor[np.isfinite(skor) & (uzak > 2.5 * h.hucre_m) & (uzak < 3.5 * h.hucre_m)]
    if len(baska) < 50 or not len(yakin):
        return None
    ort, std = float(baska.mean()), float(max(baska.std(), 1e-6))
    return {
        "rakip": float(baska.max()), "rakip_z": (float(baska.max()) - ort) / std, "cevre": ort, "cevre_std": std,
        "kendi_z": (1.0 - ort) / std, "keskinlik": 1.0 - float(yakin.mean()),
    }  # fmt: skip
