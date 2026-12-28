"""Yercekimi hizali 4-DOF konum cozucu ve benzerlik en kucuk kareler kestirimi."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from yitik.kamera import Kamera

_VARSAYILAN_YAW_TOLERANS = math.pi / 6.0


@dataclass(frozen=True)
class KonumSonucu:
    """4-DOF konum cozumu sonucu ve belirsizlik metrikleri."""

    e: float
    n: float
    h: float
    yaw: float
    ic_sayisi: int
    ic_orani: float
    rms_m: float
    kovaryans: np.ndarray
    yayilim: float
    ic_maske: np.ndarray


def benzerlik_en_kucuk_kareler(rg: np.ndarray, en: np.ndarray) -> tuple[float, float, float, float]:
    """Merkezlenmis koordinatlarda E = e0 + a*r + b*g, N = n0 + a*g - b*r sistemini cozer."""
    rg_dizi = np.asarray(rg, dtype=np.float64).reshape(-1, 2)
    en_dizi = np.asarray(en, dtype=np.float64).reshape(-1, 2)
    if len(rg_dizi) < 2 or len(rg_dizi) != len(en_dizi):
        raise ValueError("En az iki eslesme noktasi gereklidir.")

    r_ort = float(np.mean(rg_dizi[:, 0]))
    g_ort = float(np.mean(rg_dizi[:, 1]))
    e_ort = float(np.mean(en_dizi[:, 0]))
    n_ort = float(np.mean(en_dizi[:, 1]))

    dr = rg_dizi[:, 0] - r_ort
    dg = rg_dizi[:, 1] - g_ort
    de = en_dizi[:, 0] - e_ort
    dn = en_dizi[:, 1] - n_ort

    payda = float(np.sum(dr * dr + dg * dg))
    if payda <= 1e-15:
        raise ValueError("Noktalar cok yakin veya tekil.")

    a = float(np.sum(dr * de + dg * dn)) / payda
    b = float(np.sum(dg * de - dr * dn)) / payda
    e0 = e_ort - a * r_ort - b * g_ort
    n0 = n_ort - a * g_ort + b * r_ort
    return e0, n0, a, b


def _tekil_indeksler(uv: np.ndarray, en: np.ndarray) -> np.ndarray:
    """Haritada 0.5 m ve pikselde 1 px yuvarlama ile kopya eslesmeleri eler."""
    anahtarlar = np.column_stack(
        [
            np.rint(uv[:, 0]).astype(np.int64),
            np.rint(uv[:, 1]).astype(np.int64),
            np.rint(en[:, 0] * 2.0).astype(np.int64),
            np.rint(en[:, 1] * 2.0).astype(np.int64),
        ]
    )
    _, indeksler = np.unique(anahtarlar, axis=0, return_index=True)
    return np.sort(indeksler)


def _kapi_uygun_mu(
    h: float,
    yaw: float,
    h_olcum: float | None,
    yaw_olcum: float | None,
    h_tolerans: float,
    yaw_tolerans: float,
) -> bool:
    """Yukseklik ve pusula kapilarini tek bir cozum icin denetler."""
    if h <= 1e-6:
        return False
    if h_olcum is not None and abs(h - h_olcum) > h_tolerans * h_olcum:
        return False
    if yaw_olcum is not None:
        dyaw = math.atan2(math.sin(yaw - yaw_olcum), math.cos(yaw - yaw_olcum))
        if abs(dyaw) > yaw_tolerans:
            return False
    return True


def _yayilim_hesapla(uv_ic: np.ndarray, kamera: Kamera) -> float:
    """Ic noktalarin disbukey zarf alaninin goruntu alanina oranini dondurur."""
    if len(uv_ic) < 3:
        return 0.0
    zarf = cv2.convexHull(uv_ic.astype(np.float32))
    alan = float(cv2.contourArea(zarf))
    goruntu_alani = float(kamera.genislik * kamera.yukseklik)
    return alan / goruntu_alani if goruntu_alani > 0.0 else 0.0


def konum_coz(
    kamera: Kamera,
    uv: np.ndarray,
    en: np.ndarray,
    pitch: float,
    roll: float,
    h_olcum: float | None = None,
    yaw_olcum: float | None = None,
    esik_m: float = 3.0,
    tekrar: int = 2000,
    h_tolerans: float = 0.25,
    yaw_tolerans: float = _VARSAYILAN_YAW_TOLERANS,
    en_az_ic: int = 6,
    tohum: int = 0,
) -> KonumSonucu | None:
    """2-nokta RANSAC ve yinelemeli en kucuk kareler ile 4-DOF konum cozer."""
    uv_tum = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
    en_tum = np.asarray(en, dtype=np.float64).reshape(-1, 2)
    if len(uv_tum) != len(en_tum) or len(uv_tum) < max(2, en_az_ic):
        return None

    tekil_idx = _tekil_indeksler(uv_tum, en_tum)
    m = len(tekil_idx)
    if m < max(2, en_az_ic):
        return None

    uv_u = uv_tum[tekil_idx]
    en_u = en_tum[tekil_idx]
    rg_u = kamera.birim_yer(uv_u, pitch, roll)

    r = rg_u[:, 0]
    g = rg_u[:, 1]
    e_k = en_u[:, 0]
    n_k = en_u[:, 1]

    rng = np.random.default_rng(tohum)
    i1 = rng.integers(0, m, size=tekrar)
    i2 = rng.integers(0, m - 1, size=tekrar)
    i2 = np.where(i2 >= i1, i2 + 1, i2)

    dr = r[i2] - r[i1]
    dg = g[i2] - g[i1]
    de = e_k[i2] - e_k[i1]
    dn = n_k[i2] - n_k[i1]
    payda = dr * dr + dg * dg

    gecerli = payda > 1e-12
    if not np.any(gecerli):
        return None

    i1 = i1[gecerli]
    dr = dr[gecerli]
    dg = dg[gecerli]
    de = de[gecerli]
    dn = dn[gecerli]
    payda = payda[gecerli]

    a_h = (dr * de + dg * dn) / payda
    b_h = (dg * de - dr * dn) / payda
    h_h = np.hypot(a_h, b_h)
    yaw_h = np.arctan2(b_h, a_h)

    kapi_ok = h_h > 1e-6
    if h_olcum is not None:
        kapi_ok &= np.abs(h_h - h_olcum) <= h_tolerans * h_olcum
    if yaw_olcum is not None:
        dyaw = np.arctan2(np.sin(yaw_h - yaw_olcum), np.cos(yaw_h - yaw_olcum))
        kapi_ok &= np.abs(dyaw) <= yaw_tolerans

    if not np.any(kapi_ok):
        return None

    i1 = i1[kapi_ok]
    a_h = a_h[kapi_ok]
    b_h = b_h[kapi_ok]
    e0_h = e_k[i1] - a_h * r[i1] - b_h * g[i1]
    n0_h = n_k[i1] - a_h * g[i1] + b_h * r[i1]

    esik2 = esik_m * esik_m
    parca_boyutu = max(1, int(50_000_000 // max(1, m * 32)))

    en_iyi_sayi = -1
    en_iyi_ort = math.inf
    en_iyi_param: tuple[float, float, float, float] | None = None

    hipotez_sayisi = len(a_h)
    for bas in range(0, hipotez_sayisi, parca_boyutu):
        son = min(hipotez_sayisi, bas + parca_boyutu)
        ea = e0_h[bas:son, None] + a_h[bas:son, None] * r[None, :] + b_h[bas:son, None] * g[None, :]
        na = n0_h[bas:son, None] + a_h[bas:son, None] * g[None, :] - b_h[bas:son, None] * r[None, :]
        dist2 = (ea - e_k[None, :]) ** 2 + (na - n_k[None, :]) ** 2
        ic = dist2 <= esik2
        sayilar = ic.sum(axis=1)

        maks_parca = int(sayilar.max())
        if maks_parca < en_iyi_sayi:
            continue

        adaylar = np.flatnonzero(sayilar == maks_parca)
        for idx_p in adaylar:
            s_adet = int(sayilar[idx_p])
            if s_adet == 0:
                continue
            ort_hata = float(np.sqrt(dist2[idx_p, ic[idx_p]]).mean())
            if s_adet > en_iyi_sayi or (s_adet == en_iyi_sayi and ort_hata < en_iyi_ort):
                en_iyi_sayi = s_adet
                en_iyi_ort = ort_hata
                g_idx = bas + int(idx_p)
                en_iyi_param = (float(e0_h[g_idx]), float(n0_h[g_idx]), float(a_h[g_idx]), float(b_h[g_idx]))

    if en_iyi_param is None or en_iyi_sayi < 2:
        return None

    e0, n0, a, b = en_iyi_param
    dist2_son = (e0 + a * r + b * g - e_k) ** 2 + (n0 + a * g - b * r - n_k) ** 2
    ic_u = dist2_son <= esik2

    for _ in range(5):
        if int(ic_u.sum()) < 2:
            return None
        try:
            e0, n0, a, b = benzerlik_en_kucuk_kareler(rg_u[ic_u], en_u[ic_u])
        except ValueError:
            return None
        dist2_son = (e0 + a * r + b * g - e_k) ** 2 + (n0 + a * g - b * r - n_k) ** 2
        yeni_ic = dist2_son <= esik2
        if np.array_equal(yeni_ic, ic_u):
            break
        ic_u = yeni_ic

    ic_sayisi = int(ic_u.sum())
    if ic_sayisi < en_az_ic:
        return None

    try:
        e0, n0, a, b = benzerlik_en_kucuk_kareler(rg_u[ic_u], en_u[ic_u])
    except ValueError:
        return None

    h = math.hypot(a, b)
    yaw = math.atan2(b, a)
    if not _kapi_uygun_mu(h, yaw, h_olcum, yaw_olcum, h_tolerans, yaw_tolerans):
        return None

    dist2_son = (e0 + a * r + b * g - e_k) ** 2 + (n0 + a * g - b * r - n_k) ** 2
    rms_m = float(np.sqrt(np.mean(dist2_son[ic_u])))

    r_ic = r[ic_u]
    g_ic = g[ic_u]
    r_ort = float(np.mean(r_ic))
    g_ort = float(np.mean(g_ic))
    payda_ic = float(np.sum((r_ic - r_ort) ** 2 + (g_ic - g_ort) ** 2))
    if payda_ic <= 1e-15:
        return None

    sigma2 = max(rms_m, 0.3) ** 2
    var_en = sigma2 * (1.0 / ic_sayisi + (r_ort * r_ort + g_ort * g_ort) / payda_ic)
    kovaryans = np.array([[var_en, 0.0], [0.0, var_en]], dtype=np.float64)

    ic_maske = np.zeros(len(uv_tum), dtype=bool)
    ic_maske[tekil_idx[ic_u]] = True

    return KonumSonucu(
        e=e0,
        n=n0,
        h=h,
        yaw=yaw,
        ic_sayisi=ic_sayisi,
        ic_orani=float(ic_sayisi / m),
        rms_m=rms_m,
        kovaryans=kovaryans,
        yayilim=_yayilim_hesapla(uv_u[ic_u], kamera),
        ic_maske=ic_maske,
    )
