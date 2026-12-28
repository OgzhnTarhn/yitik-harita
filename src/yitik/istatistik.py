"""Istatistik yardimcilari: oranlar, grup bootstrap, konformal esikler ve risk-kapsama egrisi."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

_TOL = 1e-9


@dataclass(frozen=True)
class Oranlar:
    """Basari, yanlis guven ve hata ozetleri."""

    basari: float
    yanlis_guven: float
    kosullu_yanlis_guven: float
    kullanilabilirlik: float
    medyan_hata: float
    p95_hata: float
    n: int


def oranlar(hata: np.ndarray, kabul: np.ndarray, al: float = 25.0) -> Oranlar:
    """Hata ve kabul dizilerinden oranlari hesaplar; nan hata cevap yok demektir."""
    h = np.asarray(hata, dtype=np.float64)
    k = np.asarray(kabul, dtype=bool)
    if h.shape != k.shape:
        raise ValueError("hata ve kabul ayni sekilde olmali")
    cevapli = ~np.isnan(h)
    if np.any(k & ~cevapli):
        raise ValueError("cevapsiz (nan) kare kabul edilemez")
    n = int(h.size)
    if n == 0:
        nan = float("nan")
        return Oranlar(nan, nan, nan, nan, nan, nan, 0)
    with np.errstate(invalid="ignore"):
        basarili = cevapli & (h <= al)
        yanlis = k & cevapli & (h > al)
    n_kabul = int(k.sum())
    kosullu = float(yanlis.sum() / n_kabul) if n_kabul else float("nan")
    if cevapli.any():
        medyan = float(np.median(h[cevapli]))
        p95 = float(np.percentile(h[cevapli], 95))
    else:
        medyan = p95 = float("nan")
    return Oranlar(
        basari=float(basarili.sum() / n),
        yanlis_guven=float(yanlis.sum() / n),
        kosullu_yanlis_guven=kosullu,
        kullanilabilirlik=float(n_kabul / n),
        medyan_hata=medyan,
        p95_hata=p95,
        n=n,
    )


def _grup_degerleri(degerler: np.ndarray, gruplar: np.ndarray) -> dict:
    """Grup basina nan'siz ortalamayi hesaplar."""
    d = np.asarray(degerler, dtype=np.float64)
    g = np.asarray(gruplar)
    sonuc = {}
    for ad in dict.fromkeys(g.tolist()):
        v = d[g == ad]
        v = v[~np.isnan(v)]
        sonuc[ad] = float(v.mean()) if v.size else float("nan")
    return sonuc


def _nan_ortalama(v: list[float] | np.ndarray) -> float:
    a = np.asarray(v, dtype=np.float64)
    a = a[~np.isnan(a)]
    return float(a.mean()) if a.size else float("nan")


def grup_ortalamasi(degerler: np.ndarray, gruplar: np.ndarray) -> tuple[float, dict]:
    """Grup ici ortalamalarin (nan yok sayilir) grup ortalamasini ve grup sozlugunu dondurur."""
    sozluk = _grup_degerleri(degerler, gruplar)
    return _nan_ortalama(list(sozluk.values())), sozluk


def grup_bootstrap(
    degerler: np.ndarray,
    gruplar: np.ndarray,
    tekrar: int = 2000,
    tohum: int = 0,
    eslenik: np.ndarray | None = None,
) -> tuple[float, float, float]:
    """Gruplari yerine koyarak ornekler ve yuzde 95 yuzdelik araligini verir; eslenik varsa farki kullanir."""
    d = np.asarray(degerler, dtype=np.float64)
    if eslenik is not None:
        d = d - np.asarray(eslenik, dtype=np.float64)
    tahmin, sozluk = grup_ortalamasi(d, gruplar)
    v = np.array(list(sozluk.values()), dtype=np.float64)
    rng = np.random.default_rng(tohum)
    idx = rng.integers(0, v.size, size=(tekrar, v.size))
    ornek = v[idx]
    gecerli = ~np.isnan(ornek)
    sayi = gecerli.sum(axis=1)
    toplam = np.where(gecerli, ornek, 0.0).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ort = np.where(sayi > 0, toplam / np.maximum(sayi, 1), np.nan)
    alt, ust = np.nanpercentile(ort, [2.5, 97.5])
    return tahmin, float(alt), float(ust)


def crc_esigi(puanlar: dict[str, np.ndarray], alfa: float) -> float:
    """Bolge duzeyinde konformal risk kontrolu ile en kucuk gecerli esigi bulur; olmazsa sonsuz."""
    bolgeler = [np.asarray(p, dtype=np.float64) for p in puanlar.values() if np.size(p) > 0]
    bolgeler = [np.where(np.isnan(p), np.inf, p) for p in bolgeler]
    k = len(bolgeler)
    if k == 0:
        return float("inf")
    sinir = alfa * (k + 1)
    tum = np.concatenate(bolgeler)
    adaylar = np.unique(np.concatenate([[0.0], tum[np.isfinite(tum)]]))
    for lam in adaylar:
        toplam = sum(float(np.mean(p > lam)) for p in bolgeler)
        if toplam + 1.0 <= sinir + _TOL:
            return float(lam)
    return float("inf")


def bolunmus_conformal(puanlar: dict[str, np.ndarray], alfa: float) -> float:
    """Kare duzeyinde klasik bolunmus konformal kantili dondurur; olmazsa sonsuz."""
    parcalar = [np.asarray(p, dtype=np.float64).ravel() for p in puanlar.values()]
    tum = np.concatenate(parcalar) if parcalar else np.empty(0)
    n = tum.size
    if n == 0:
        return float("inf")
    sira = math.ceil(round((n + 1) * (1.0 - alfa), 9))
    if sira > n:
        return float("inf")
    tum = np.where(np.isnan(tum), np.inf, tum)
    return float(np.sort(tum)[max(sira, 1) - 1])


def risk_kapsama_egrisi(guven: np.ndarray, hatali: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Guvene gore azalan siralamada kapsama ve kumulatif risk dizilerini verir; esitlikler tek blok sayilir."""
    g = np.asarray(guven, dtype=np.float64)
    h = np.asarray(hatali, dtype=np.float64)
    n = g.size
    if n == 0:
        return np.empty(0), np.empty(0)
    sira = np.argsort(-g, kind="stable")
    gs = g[sira]
    kum = np.cumsum(h[sira])
    son = np.flatnonzero(np.append(gs[1:] != gs[:-1], True))
    adet = son + 1
    return adet / n, kum[son] / adet


def aurc(guven: np.ndarray, hatali: np.ndarray) -> float:
    """Risk-kapsama egrisinin altindaki alani dondurur; kucuk deger daha iyi siralama demektir.

    Esit puanli kareler rastgele siralanmis sayilir ve beklenen alan alinir; boylece tam sayili puan cezalanmaz.
    """
    g, h = np.asarray(guven, dtype=np.float64), np.asarray(hatali, dtype=np.float64)
    if g.size == 0:
        return float("nan")
    _, blok = np.unique(-g, return_inverse=True)
    beklenen = (np.bincount(blok, weights=h) / np.bincount(blok))[np.sort(blok)]
    return float(np.mean(np.cumsum(beklenen) / np.arange(1, g.size + 1)))
