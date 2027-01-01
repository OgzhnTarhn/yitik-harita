"""Genis gorus: alcak ucan aracin son karelerini yan yana dizip daha yuksekten bakiyormus gibi tek kare yapar.

Yalniz gecmis kareler kullanilir. Kamera dik asagi baktigi icin ard arda iki kare arasinda donme, kayma ve olcek yeter.
"""

from __future__ import annotations

import math
from collections import deque

import cv2
import numpy as np

from yitik.kamera import Kamera

EN_AZ_IC = 12
KARE_ADEDI = 4  # gelistirme verisinde secildi (ADR 0023)


class GenisParca:
    """Son karelerin kuzeye cevrilmis arama parcalarini, arada gidilen yol kadar kaydirip ust uste koyar."""

    def __init__(self, gsd: float, adet: int = KARE_ADEDI) -> None:
        self.gsd = float(gsd)
        self._son: deque[tuple[np.ndarray, np.ndarray]] = deque(maxlen=adet)

    def ekle(self, parca: np.ndarray, artim: np.ndarray | None) -> np.ndarray:
        """artim: onceki kareden bu yana gidilen (dogu, kuzey) metre; None ise hareket bilinmiyor, eskiler birakilir."""
        if artim is None:
            self._son.clear()
        self._son = deque(((p, yol + artim) for p, yol in self._son), self._son.maxlen)
        self._son.append((parca, np.zeros(2)))
        cikti = np.zeros_like(parca)
        for p, yol in self._son:  # eskiden yeniye: ustte en yeni kare kalir
            sag, asagi = (int(round(x / self.gsd)) for x in (-yol[0], yol[1]))  # doguya gidince eski goruntu sola kayar
            (i, a), (j, b) = (_ortusme(x, n) for x, n in zip((asagi, sag), parca.shape, strict=False))
            kaynak = p[a, b]
            dolu = kaynak.any(-1)
            cikti[i, j][dolu] = kaynak[dolu]
        return cikti


def _ortusme(kayma: int, boy: int) -> tuple[slice, slice]:
    """Kaydirilan parcanin ciktida ve kendisinde ortusen araligi."""
    return slice(max(kayma, 0), max(min(boy + kayma, boy), 0)), slice(max(-kayma, 0), max(min(boy - kayma, boy), 0))


def kare_gecisi(uv_onceki: np.ndarray, uv_simdi: np.ndarray, esik_px: float = 3.0) -> np.ndarray | None:
    """Onceki karenin piksellerini simdiki kareye tasiyan 3x3 benzerlik donusumu; eslesme yetmezse None."""
    if len(uv_onceki) < EN_AZ_IC:
        return None
    a, b = (np.asarray(u, np.float64).reshape(-1, 1, 2) for u in (uv_onceki, uv_simdi))
    m, ic = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=esik_px, maxIters=2000)
    if m is None or int(ic.sum()) < EN_AZ_IC:
        return None
    return np.vstack([m, [0.0, 0.0, 1.0]])


class GenisGorus:
    """Kareler geldikce son `adet` kareyi genis acili sanal kameranin goruntusunde birlestirir."""

    def __init__(self, kamera: Kamera, adet: int, h: float, alan_m: float = 160.0, gsd: float = 0.25) -> None:
        """h: olagan ucus yuksekligi; sanal kare bu yukseklikte alan_m x alan_m gorur."""
        kenar = round(alan_m / gsd)
        self.kamera = Kamera(kenar, kenar, 2 * math.atan(alan_m / 2 / h))
        self._tasi = self.kamera.K @ np.linalg.inv(kamera.K)  # ayni yerden, ayni yone bakan iki kamera
        self._son: deque[tuple[np.ndarray, np.ndarray]] = deque(maxlen=adet)

    def ekle(self, kare: np.ndarray, gecis: np.ndarray | None) -> np.ndarray:
        """Yeni kareyi ekleyip genis kareyi verir; gecis yoksa (ilk kare ya da kopma) eskiler birakilir."""
        if gecis is None:
            self._son.clear()
        self._son = deque(((k, gecis @ m) for k, m in self._son), self._son.maxlen)
        self._son.append((kare, np.eye(3)))
        boy = (self.kamera.genislik, self.kamera.yukseklik)
        cikti = np.zeros((boy[1], boy[0], 3), np.uint8)
        for k, m in self._son:  # eskiden yeniye: ustte en yeni kare kalir
            h = self._tasi @ m
            dolu = cv2.warpPerspective(np.full(k.shape[:2], 255, np.uint8), h, boy, flags=cv2.INTER_NEAREST) > 0
            cikti[dolu] = cv2.warpPerspective(k, h, boy, flags=cv2.INTER_AREA)[dolu]
        return cikti
