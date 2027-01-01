"""Yerlesim skor haritasini filtrenin kanitina cevirir (ADR 0023): tek yer secmeden butun yerler birlikte tartilir."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

EN_AZ_YER = 50


@dataclass(frozen=True)
class KanitAyari:
    """z: yerin skorunun, arama alanindaki ortalamadan kac yayilim yukarida oldugu. Gelistirme verisinde secildi."""

    egim: float = 2.5  # z bir artinca log olabilirlik ne kadar artar
    kayma: float = 4.5
    taban: float = 0.1  # benzerlik yaniltirsa bile hicbir yer bundan cok ceza almaz
    agirlik: float = 0.25  # dort karelik goruste ard arda kareler ayni yeri gorur; her biri ceyrek sayilir
    yaricap_m: float = 300.0

    @property
    def disari(self) -> float:
        return self.agirlik * float(np.log(self.taban))


def cevre(skor: np.ndarray, x0: float, y0: float, hucre: float, merkez, yaricap_m: float = 300.0):
    """Yaricap icindeki skorlarin z degeri ve sol ust kosesi; disarisi ve skoru olmayan yer nan, yetersizse bos."""
    s, t, n = (y0 - merkez[1]) / hucre, (merkez[0] - x0) / hucre, int(yaricap_m / hucre) + 1
    i0, j0 = max(0, int(s) - n), max(0, int(t) - n)
    p = skor[i0 : max(0, int(s) + n + 2), j0 : max(0, int(t) + n + 2)].astype(np.float32)
    ii, jj = np.ogrid[i0 : i0 + p.shape[0], j0 : j0 + p.shape[1]]
    p = np.where(np.isfinite(p) & (np.hypot(ii - s, jj - t) * hucre <= yaricap_m), p, np.nan)
    if np.isfinite(p).sum() < EN_AZ_YER:
        return p[:0], 0.0, 0.0
    return (p - np.nanmean(p)) / max(float(np.nanstd(p)), 1e-6), x0 + j0 * hucre, y0 - i0 * hucre


def log_kanit(z: np.ndarray, a: KanitAyari) -> np.ndarray:
    """z degerinden log olabilirlik orani; skoru olmayan yer en dusuk degeri alir."""
    k = a.agirlik * np.log(a.taban + (1 - a.taban) * np.exp(np.minimum(a.egim * z - a.kayma, 20.0)))
    return np.where(np.isfinite(k), k, a.disari)


def uygula(filtre, skor: np.ndarray, x0: float, y0: float, hucre: float, a: KanitAyari) -> bool:
    """Skor haritasini filtrenin bulundugu yerin cevresinde kanit olarak isler; yeterli yer yoksa dokunmaz."""
    d = filtre.kestirim()
    z, e0, n0 = cevre(skor, x0, y0, hucre, (d.e, d.n), a.yaricap_m)
    if not len(z) or min(z.shape) < 2:
        return False
    filtre.guncelle_harita(log_kanit(z, a), e0, n0, hucre, a.disari)
    return True
