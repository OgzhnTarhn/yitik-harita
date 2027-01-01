"""Operatore verilen uyarilar: GPS ile harita uyusuyor mu (ADR 0018)."""

from __future__ import annotations

import math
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
