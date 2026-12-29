"""Referans kaymasini tek bir alanla butun bloklarda birlikte cozer (ADR 0013).

`kayma.bolge_kaymasi` her bloktan tek tepe secer ve sonra uzlasma arar; dokusu zayif haritada tepeler atladigi icin
sonuc kararsizdir. Burada blok basina tepe secilmez: egimli bir kayma alani, butun bloklarin baginti yuzeylerinin
toplamini en buyutecek bicimde uydurulur. Egime yumusak bir ceza vardir, sabit ile egimli alan arasinda sicrama olmaz.
"""

from __future__ import annotations

import cv2
import numpy as np
from scipy import fft as sfft
from scipy.optimize import minimize

from yitik import kayma, referans

BLOK_M = 200.0
EN_COK_M = 45.0
EN_AZ_DOLU = 0.7
EN_AZ_BLOK = 3
EGIM_CEZASI = 0.02  # blok uzakliginda 10 m'lik degisimin, en iyi ortak tepeye oranla bedeli
_BASLANGIC = 4  # ortak yuzeyin en yuksek kac tepesinden aranir
_KABA_M, _INCE_M = 3.0, 1.0


def yuzeyler(
    a: np.ndarray, b: np.ndarray, maske_a: np.ndarray, maske_b: np.ndarray, gsd: float, x0: float, y0: float,
    adim_m: float,
) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """Yeterince dolu bloklarin merkezlerini (n,2) ve kayma yuzeylerini (n, 2r+1, 2r+1) verir."""
    bp, ap, r = (int(round(v / gsd)) for v in (BLOK_M, adim_m, EN_COK_M))
    ga, gb = kayma.egim_goruntusu(a), kayma.egim_goruntusu(b)
    pencere = np.outer(np.hanning(bp), np.hanning(bp))
    boyut = sfft.next_fast_len(bp + r + 1)
    gec = np.arange(-r, r + 1) % boyut
    ic = _daire(r, gsd)
    en, yuzey = [], []
    for r0 in range(0, maske_a.shape[0] - bp + 1, ap):
        for c0 in range(0, maske_a.shape[1] - bp + 1, ap):
            s = (slice(r0, r0 + bp), slice(c0, c0 + bp))
            if min(maske_a[s].mean(), maske_b[s].mean()) < EN_AZ_DOLU:
                continue
            fa = kayma._cift_aci((ga[0][s], ga[1][s]), maske_a[s], pencere)
            fb = kayma._cift_aci((gb[0][s], gb[1][s]), maske_b[s], pencere)
            c = sfft.ifft2(np.conj(sfft.fft2(fa, s=(boyut, boyut))) * sfft.fft2(fb, s=(boyut, boyut))).real
            enerji = float((np.abs(fa) ** 2).sum()) * float((np.abs(fb) ** 2).sum())
            c = c[np.ix_(gec, gec)] / np.sqrt(enerji + 1e-9)
            yuzey.append((c - c[ic].mean()).astype(np.float32))
            en.append((x0 + (c0 + bp / 2) * gsd, y0 - (r0 + bp / 2) * gsd))
    return np.array(en, float).reshape(-1, 2), np.array(yuzey, np.float32).reshape(-1, 2 * r + 1, 2 * r + 1)


def _daire(r: int, gsd: float) -> np.ndarray:
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    return np.hypot(x, y) * gsd <= EN_COK_M


def _blok_tepeleri(en: np.ndarray, yuzey: np.ndarray, gsd: float) -> tuple[np.ndarray, np.ndarray]:
    """Eski yontemin baslangic onerisi icin belirgin blok tepeleri."""
    r = yuzey.shape[1] // 2
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    ic, yer, kay = _daire(r, gsd), [], []
    for merkez, k in zip(en, yuzey, strict=True):
        k = np.where(ic, k, -np.inf)
        i, j = np.unravel_index(int(np.argmax(k)), k.shape)
        ikinci = np.max(np.where(np.hypot(y - y[i, j], x - x[i, j]) * gsd > 3.0, k, -np.inf))
        if k[i, j] > 0 and (ikinci <= 0 or k[i, j] / ikinci >= 1.15):
            yer.append(merkez)
            kay.append((x[i, j] * gsd, -y[i, j] * gsd))
    return np.array(yer, float).reshape(-1, 2), np.array(kay, float).reshape(-1, 2)


def coz(en: np.ndarray, yuzey: np.ndarray, gsd: float) -> dict | None:
    """Kayma alanini `referans.kayma_al` bicimiyle dondurur; 3'ten az blokta None."""
    n = len(en)
    if n < EN_AZ_BLOK:
        return None
    r = yuzey.shape[1] // 2
    merkez = en.mean(axis=0)
    yari = max(float(np.abs(en - merkez).max()), 100.0)
    tasarim = np.column_stack([np.ones(n), (en - merkez) / yari])
    kaba, ince = (np.stack([cv2.GaussianBlur(k, (0, 0), s / gsd) for k in yuzey]) for s in (_KABA_M, _INCE_M))
    ortak = np.where(_daire(r, gsd), kaba.mean(axis=0), -np.inf)
    olcek = float(ortak.max())
    if olcek <= 0:
        return None
    sira = np.arange(n)

    def bedel(p: np.ndarray, z: np.ndarray) -> float:
        d = tasarim @ p.reshape(3, 2)
        satir, sutun = r - d[:, 1] / gsd, r + d[:, 0] / gsd
        s0, c0 = (np.clip(np.floor(v).astype(int), 0, 2 * r - 1) for v in (satir, sutun))
        a, b = np.clip(satir - s0, 0, 1), np.clip(sutun - c0, 0, 1)
        v = (1 - a) * ((1 - b) * z[sira, s0, c0] + b * z[sira, s0, c0 + 1])
        v += a * ((1 - b) * z[sira, s0 + 1, c0] + b * z[sira, s0 + 1, c0 + 1])
        v = np.where(np.hypot(d[:, 0], d[:, 1]) < EN_COK_M - gsd, v, 0.0)
        return float(-v.mean() / olcek + EGIM_CEZASI * ((p[2:] / 10.0) ** 2).sum())

    baslangic, y = [], np.mgrid[-r : r + 1, -r : r + 1]
    for _ in range(_BASLANGIC):
        i, j = np.unravel_index(int(np.argmax(ortak)), ortak.shape)
        baslangic.append(np.array([(j - r) * gsd, (r - i) * gsd, 0, 0, 0, 0], float))
        ortak = np.where(np.hypot(y[0] - (i - r), y[1] - (j - r)) * gsd < 6.0, -np.inf, ortak)
    eski = referans.alan_uydur(*_blok_tepeleri(en, yuzey, gsd))
    if eski["tur"] != "yok":
        baslangic.append(np.r_[referans.kayma_al(eski, merkez[None])[0], (np.array(eski["egim"]) * yari).ravel()])

    en_iyi = None
    for p in baslangic:
        for z, adim in ((kaba, _KABA_M), (ince, _INCE_M)):
            ucgen = np.vstack([p, p + adim * np.eye(6)])
            s = minimize(bedel, p, args=(z,), method="Nelder-Mead",
                         options={"initial_simplex": ucgen, "maxiter": 500, "xatol": 0.01, "fatol": 1e-5})  # fmt: skip
            p = s.x
        if en_iyi is None or s.fun < en_iyi.fun:
            en_iyi = s
    k = en_iyi.x.reshape(3, 2)
    return {"dx_m": float(k[0, 0]), "dy_m": float(k[0, 1]), "egim": (k[1:] / yari).tolist(), "merkez": merkez.tolist()}


def yari_farki(en: np.ndarray, yuzey: np.ndarray, gsd: float) -> float:
    """Dama tahtasi gibi ayrilan iki yarimin bagimsiz cozumleri arasindaki farkin %90'lik degeri; cozulemezse nan."""
    if len(en) < 2 * EN_AZ_BLOK:
        return float("nan")
    hucre = np.floor((en - en.min(axis=0)) / BLOK_M).sum(axis=1).astype(int) % 2 == 1
    if min(hucre.sum(), (~hucre).sum()) < EN_AZ_BLOK:  # dar serit: ortadan ikiye bol
        eksen = int(np.argmax(np.ptp(en, axis=0)))
        hucre = np.argsort(np.argsort(en[:, eksen])) >= len(en) // 2
    a, b = (coz(en[q], yuzey[q], gsd) for q in (hucre, ~hucre))
    if a is None or b is None:
        return float("nan")
    return float(np.percentile(np.hypot(*(referans.kayma_al(a, en) - referans.kayma_al(b, en)).T), 90))
