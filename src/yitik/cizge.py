"""Dogrusal saglam poz-grafigi yumusatici: tek ucusun konumlari (yalnizca konum)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solveh_banded


@dataclass(frozen=True)
class YumusakYol:
    """Yumusatilmis yol, eksen basina sonsal std, olcum agirliklari ve capa sayisi."""

    konum: np.ndarray
    std_m: np.ndarray
    olcum_agirligi: np.ndarray
    capa_sayisi: int


def _ters_kosegen(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Simetrik uc-kosegen matrisin tersinin kosegenini O(n) hesaplar (a: kosegen, b: ust kosegen)."""
    n = len(a)
    ileri = np.empty(n)
    geri = np.empty(n)
    ileri[0] = a[0]
    for i in range(1, n):
        ileri[i] = a[i] - b[i - 1] ** 2 / ileri[i - 1]
    geri[-1] = a[-1]
    for i in range(n - 2, -1, -1):
        geri[i] = a[i] - b[i] ** 2 / geri[i + 1]
    return 1.0 / (ileri + geri - a)


def yumusat(
    artimlar: np.ndarray,
    olcum: np.ndarray,
    olcum_std: np.ndarray,
    odometri_std_m: float = 0.6,
    odometri_oran: float = 0.03,
    esik: float = 3.0,
    tekrar: int = 30,
    on_konum: np.ndarray | None = None,
    on_std_m: float = 200.0,
) -> YumusakYol:
    """Geman-McClure GNC ile yanlis olcumleri kapatan, global donme ve olcek kestiren yumusatici."""
    u = np.asarray(artimlar, dtype=np.float64).reshape(-1, 2)
    z = np.asarray(olcum, dtype=np.float64).reshape(-1, 2)
    n = len(z)
    sz = np.broadcast_to(np.asarray(olcum_std, dtype=np.float64), (n,)).copy()
    sz = np.maximum(sz, 1e-6)
    var_o = odometri_std_m**2 + (odometri_oran * np.hypot(u[:, 0], u[:, 1])) ** 2
    c = 1.0 / var_o
    gecerli = np.isfinite(z).all(axis=1)
    z0 = np.where(gecerli[:, None], z, 0.0)
    if on_konum is not None:
        merkez = np.asarray(on_konum, dtype=np.float64).reshape(2)
    elif gecerli.any():
        merkez = z0[np.argmax(gecerli)]
    else:
        merkez = np.zeros(2)
    onsel = 1.0 / on_std_m**2
    w = gecerli.astype(np.float64)
    a = 1.0 + 0j
    mu0 = 1e3 * esik**2
    mular = np.geomspace(mu0, esik**2, max(tekrar, 2))

    def cozum(w: np.ndarray, a: complex) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        diag = np.zeros(n)
        diag[:-1] += c
        diag[1:] += c
        diag += w / sz**2
        diag[0] += onsel
        rhs = (w / sz**2)[:, None] * z0
        rhs[0] += onsel * merkez
        ua = (u[:, 0] + 1j * u[:, 1]) * a
        t = np.stack([ua.real, ua.imag], axis=1) * c[:, None]
        rhs[:-1] -= t
        rhs[1:] += t
        ust = -c
        if n == 1:
            x = rhs / diag[:, None]
        else:
            ab = np.zeros((2, n))
            ab[0, 1:] = ust
            ab[1] = diag
            x = solveh_banded(ab, rhs)
        return x, diag, ust

    x = np.zeros((n, 2))
    for mu in mular:
        x, _, _ = cozum(w, a)
        if n > 1:
            d = x[1:] - x[:-1]
            dz = d[:, 0] + 1j * d[:, 1]
            uz = u[:, 0] + 1j * u[:, 1]
            payda = float((c * np.abs(uz) ** 2).sum())
            if payda > 1e-12:
                a = complex((c * np.conj(uz) * dz).sum() / payda)
                aci = float(np.clip(np.angle(a), -np.deg2rad(5.0), np.deg2rad(5.0)))
                olc = float(np.clip(abs(a), 0.92, 1.08))
                a = olc * np.exp(1j * aci)
        r2 = ((x - z0) ** 2).sum(axis=1) / sz**2
        w = np.where(gecerli, (mu / (mu + r2)) ** 2, 0.0)
    x, diag, ust = cozum(w, a)
    r2 = ((x - z0) ** 2).sum(axis=1) / sz**2
    w = np.where(gecerli, (esik**2 / (esik**2 + r2)) ** 2, 0.0)
    _, diag, ust = cozum(w, a)
    tersd = _ters_kosegen(diag, ust) if n > 1 else 1.0 / diag
    return YumusakYol(x, np.sqrt(tersd), w, int((w > 0.5).sum()))


def tutarlilik_sayisi(artimlar: np.ndarray, olcum: np.ndarray, pencere: int = 6, esik_m: float = 8.0) -> np.ndarray:
    """Her olcum icin pencere icinde odometriyle uyumlu diger olcum sayisini verir (olcum yoksa -1)."""
    u = np.asarray(artimlar, dtype=np.float64).reshape(-1, 2)
    z = np.asarray(olcum, dtype=np.float64).reshape(-1, 2)
    n = len(z)
    kum = np.vstack([np.zeros((1, 2)), np.cumsum(u, axis=0)])
    var = np.isfinite(z).all(axis=1)
    sonuc = np.full(n, -1, dtype=np.int64)
    for i in np.flatnonzero(var):
        say = 0
        for j in range(max(0, i - pencere), min(n, i + pencere + 1)):
            if j == i or not var[j]:
                continue
            fark = (z[j] - z[i]) - (kum[j] - kum[i])
            if float(np.hypot(fark[0], fark[1])) <= esik_m:
                say += 1
        sonuc[i] = say
    return sonuc
