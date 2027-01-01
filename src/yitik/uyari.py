"""Operatore verilen uyarilar: GPS ile harita uyusuyor mu (ADR 0018), harita bu bolgede ise yariyor mu (ADR 0021)."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class GpsAyari:
    """Kural gelistirme ucuslarinda secildi; olcum baska ucuslarda yapildi."""

    taban_m: float = 4.0  # GPS'in kendi hatasi ve haritanin yere oturma hatasi
    kat: float = 2.7  # iki kare ust uste beklenen farkin bu kadar katini asarsa uyar
    ani_kat: float = 3.2  # tek karede bunu asarsa beklemeden uyar
    gecersiz_std_m: float = 25.0  # konum zaten bilinmiyorken (2 x std > 50 m) karsilastirma yapilmaz
    etkin_sinir_m: float = 20.0  # sinir bundan buyukken denetim zayiftir; ekran bunu soyler


@dataclass(frozen=True)
class GpsDurumu:
    fark_m: float
    sinir_m: float
    uyari: bool
    etkin: bool


class GpsDenetimi:
    """GPS konumunu kameranin buldugu konumla karsilastirir.

    GPS filtreye HIC girmez; girseydi filtre yanlis GPS'i izler ve fark gorunmezdi.
    """

    def __init__(self, ayar: GpsAyari | None = None) -> None:
        self.ayar = ayar or GpsAyari()
        self._onceki = False

    def kare(self, tahmin: tuple[float, float], std_m: float, gps: tuple[float, float]) -> GpsDurumu:
        a = self.ayar
        fark, beklenen = math.dist(tahmin, gps), math.hypot(std_m, a.taban_m)
        gecerli = std_m <= a.gecersiz_std_m
        asti = gecerli and fark > a.kat * beklenen
        uyari = asti and (self._onceki or fark > a.ani_kat * beklenen)
        self._onceki = asti
        return GpsDurumu(fark, a.kat * beklenen, uyari, a.kat * beklenen <= a.etkin_sinir_m)


@dataclass(frozen=True)
class BolgeAyari:
    """Son `kare` karenin en az `en_az` tanesi haritada `esik` olasilikla bulunmali."""

    kare: int
    esik: float
    en_az: int


class BolgeDenetimi:
    """Tek tuk kotu kareyi degil, haritanin bir bolgede hic tutmadigini yakalar."""

    def __init__(self, ayar: BolgeAyari) -> None:
        self.ayar = ayar
        self._son: deque[bool] = deque(maxlen=ayar.kare)

    def kare(self, olasilik: float) -> bool:
        """Karenin en yuksek aday olasiligini alir; uyari surerken dogru doner."""
        self._son.append(olasilik >= self.ayar.esik)
        return len(self._son) == self.ayar.kare and sum(self._son) < self.ayar.en_az
