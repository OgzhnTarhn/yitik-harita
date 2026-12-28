"""Kayma olcumu: ortomozaik ile uydu haritasi arasindaki duzlemsel oteleme (ozellik eslestirici yok)."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from scipy import fft as sfft

_YARICAP_M = 3.0


def egim_goruntusu(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Gri, hafif bulanik Sobel egimini buyuklukle normalleyip (gx, gy) dondurur; parlakliktan bagimsizdir."""
    a = np.asarray(rgb, dtype=np.float32)
    if a.ndim == 3:
        a = a[..., :3].mean(axis=2)
    a = cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), 1.0)
    gx = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)
    buyukluk = np.hypot(gx, gy)
    sabit = float(np.median(buyukluk)) + 1e-3 * float(buyukluk.mean()) + 1e-6
    bol = buyukluk + sabit
    return (gx / bol).astype(np.float32), (gy / bol).astype(np.float32)


def _alan(x: object) -> tuple[np.ndarray, np.ndarray]:
    if isinstance(x, tuple):
        return x[0], x[1]
    return egim_goruntusu(np.asarray(x))


def _cift_aci(alan: tuple[np.ndarray, np.ndarray], maske: np.ndarray, pencere: np.ndarray) -> np.ndarray:
    z = alan[0].astype(np.float64) + 1j * alan[1].astype(np.float64)
    m = np.abs(z)
    w = z * z / np.maximum(m, 1e-9)
    w = np.where(np.asarray(maske, dtype=bool), w, 0.0)
    return (w * pencere).astype(np.complex64)


def blok_kaymasi(
    a: object,
    b: object,
    maske_a: np.ndarray,
    maske_b: np.ndarray,
    gsd: float,
    en_cok_m: float,
) -> tuple[float, float, float]:
    """A'daki P noktasi iceriginin b'de P+(dx dogu, dy kuzey) konumunda bulundugu kaymayi ve tepe oranini verir.

    a ve b rgb dizisi ya da (gx, gy) egim cifti olabilir.
    """
    ga, gb = _alan(a), _alan(b)
    h, w = ga[0].shape
    pencere = np.outer(np.hanning(h), np.hanning(w))
    fa = _cift_aci(ga, maske_a, pencere)
    fb = _cift_aci(gb, maske_b, pencere)
    r = int(min(np.floor(en_cok_m / gsd), h - 1, w - 1))
    if r < 1:
        return float("nan"), float("nan"), 0.0
    # Yalniz +-r piksellik gecikme okunur; r kadar dolgu sarma hatasini onlemeye yeter
    ph, pw = sfft.next_fast_len(h + r + 1), sfft.next_fast_len(w + r + 1)
    c = sfft.ifft2(np.conj(sfft.fft2(fa, s=(ph, pw))) * sfft.fft2(fb, s=(ph, pw))).real
    satir = np.arange(-r, r + 1)
    kesit = c[np.ix_(satir % ph, satir % pw)]  # [satir kaymasi, sutun kaymasi]
    dr, dc = np.meshgrid(satir, satir, indexing="ij")
    ic = (dr**2 + dc**2) * gsd**2 <= en_cok_m**2
    kesit = np.where(ic, kesit, -np.inf)
    i, j = np.unravel_index(int(np.argmax(kesit)), kesit.shape)
    en_iyi = float(kesit[i, j])
    uzak = ((dr - dr[i, j]) ** 2 + (dc - dc[i, j]) ** 2) * gsd**2 > _YARICAP_M**2
    ikinci = float(np.max(np.where(uzak & ic, kesit, -np.inf)))
    if not np.isfinite(en_iyi) or en_iyi <= 0:
        return float("nan"), float("nan"), 0.0
    oran = np.inf if ikinci <= 0 else en_iyi / ikinci

    def parabol(m1: float, m0: float, p1: float) -> float:
        payda = m1 - 2 * m0 + p1
        return 0.0 if payda >= 0 or not np.isfinite(payda) else float(np.clip(0.5 * (m1 - p1) / payda, -1, 1))

    ds = dsut = 0.0
    if 0 < i < kesit.shape[0] - 1:
        ds = parabol(kesit[i - 1, j], en_iyi, kesit[i + 1, j])
    if 0 < j < kesit.shape[1] - 1:
        dsut = parabol(kesit[i, j - 1], en_iyi, kesit[i, j + 1])
    kay_satir = satir[i] + ds
    kay_sutun = satir[j] + dsut
    return float(kay_sutun * gsd), float(-kay_satir * gsd), float(oran)


@dataclass(frozen=True)
class KaymaSonucu:
    """Bolge kaymasi sonucu."""

    dx_m: float
    dy_m: float
    blok_sayisi: int
    kullanilan: int
    artik_p90_m: float
    bloklar: list[dict]


def bolge_kaymasi(
    a: np.ndarray,
    b: np.ndarray,
    maske_a: np.ndarray,
    maske_b: np.ndarray,
    gsd: float,
    x0: float,
    y0: float,
    blok_m: float = 200,
    adim_m: float = 100,
    en_cok_m: float = 45,
    en_az_tepe: float = 1.15,
    en_az_dolu: float = 0.7,
) -> KaymaSonucu:
    """Blok blok kayma olcer ve 3 m icindeki en buyuk kumenin medyanini dondurur; 3 blok uzlasmazsa nan."""
    ga, gb = egim_goruntusu(a), egim_goruntusu(b)
    ma, mb = np.asarray(maske_a, dtype=bool), np.asarray(maske_b, dtype=bool)
    h, w = ma.shape
    bp = int(round(blok_m / gsd))
    ap = max(1, int(round(adim_m / gsd)))
    bloklar: list[dict] = []
    for r0 in range(0, h - bp + 1, ap):
        for c0 in range(0, w - bp + 1, ap):
            s = (slice(r0, r0 + bp), slice(c0, c0 + bp))
            e = x0 + (c0 + bp / 2) * gsd
            n = y0 - (r0 + bp / 2) * gsd
            dolu = min(ma[s].mean(), mb[s].mean())
            dx = dy = oran = float("nan")
            kullan = False
            if dolu >= en_az_dolu:
                dx, dy, oran = blok_kaymasi((ga[0][s], ga[1][s]), (gb[0][s], gb[1][s]), ma[s], mb[s], gsd, en_cok_m)
                kullan = bool(np.isfinite(dx) and oran >= en_az_tepe)
            bloklar.append({"e": e, "n": n, "dx": dx, "dy": dy, "tepe_orani": oran, "kullanildi": kullan})
    idx = [i for i, d in enumerate(bloklar) if d["kullanildi"]]
    nan = float("nan")
    if not idx:
        return KaymaSonucu(nan, nan, len(bloklar), 0, nan, bloklar)
    k = np.array([[bloklar[i]["dx"], bloklar[i]["dy"]] for i in idx])
    uzak = np.hypot(k[:, None, 0] - k[None, :, 0], k[:, None, 1] - k[None, :, 1])
    komsu = uzak <= _YARICAP_M
    sayilar = komsu.sum(axis=1)
    en_iyi = int(np.argmax(sayilar))
    uye = komsu[en_iyi]
    sayi = int(uye.sum())
    for i, d in enumerate(idx):
        bloklar[d]["kullanildi"] = bool(uye[i])
    if sayi < 3:
        return KaymaSonucu(nan, nan, len(bloklar), sayi, nan, bloklar)
    med = np.median(k[uye], axis=0)
    artik = np.hypot(k[uye, 0] - med[0], k[uye, 1] - med[1])
    return KaymaSonucu(float(med[0]), float(med[1]), len(bloklar), sayi, float(np.percentile(artik, 90)), bloklar)
