"""Art arda iki kareden yer degistirme: ortak noktalar olculen egim, yukseklik ve pusulayla yere indirilir."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

from yitik.kamera import Kamera, Poz, yere_izdusur
from yitik.konum import konum_coz

EGIM_STD = math.radians(0.7)
ESIK_M, EN_AZ_IC = 2.0, 12
TEKRAR = 200  # ardisik karede eslesmelerin cogu dogru; 2000 deneme ayni sonucu yedi kat yavas veriyor
SAGLAM_IC = 100  # gercek ucusta dogru hareketler en az 214, ortak yer gormeyen kareler en cok 36 nokta verdi (ADR 0023)
DONUS = math.radians(45)  # pusula bundan cok donduyse son hizin yonu artik bilgi vermez
HIZ_DEGISIM_STD_M = 4.0  # goruntu yokken adim basina: donus ve hizlanma, son hizdan bu kadar saptirabilir


@dataclass(frozen=True)
class Hareket:
    """Kameranin (E, N) yer degistirmesi ve eksen basina rastgele hatasi; pusula ve yukseklik yanlisi std'ye girmez."""

    artim: np.ndarray
    std_m: float
    yaw_farki: float
    ic_sayisi: int


@dataclass(frozen=True)
class Adim:
    """Filtreye verilecek hareket ve kaynagi: ilk, goruntu ya da tahmin (son hiz)."""

    artim: np.ndarray
    std_m: float
    kaynak: str


def hareket_olc(kamera: Kamera, uv_a: np.ndarray, uv_b: np.ndarray, a: Poz, b: Poz) -> Hareket | None:
    """Eslesen piksellerden b karesinin a karesine gore yerini cozer; pozlarin e ve n alanlari kullanilmaz."""
    if len(uv_a) < EN_AZ_IC:
        return None
    yer = yere_izdusur(kamera, Poz(0.0, 0.0, a.h, a.yaw, a.pitch, a.roll), uv_a)
    k = konum_coz(kamera, uv_b, yer, b.pitch, b.roll, b.h, b.yaw, esik_m=ESIK_M, tekrar=TEKRAR, en_az_ic=EN_AZ_IC)
    if k is None:
        return None
    # iki karenin egim hatasi bagimsiz; her biri kamerayi yukseklik x aci kadar kaydirir
    std = math.sqrt((a.h**2 + b.h**2) * EGIM_STD**2 + float(k.kovaryans[0, 0]))
    fark = math.atan2(math.sin(k.yaw - a.yaw), math.cos(k.yaw - a.yaw))
    return Hareket(np.array([k.e, k.n]), std, fark, k.ic_sayisi)


class GoruntuHareketi:
    """Kareler geldikce hareketi verir; goruntu kaybolunca son hizi surdurur, donunce aradaki farki duzeltir."""

    def __init__(
        self, kamera: Kamera, esle: Callable[[Any, Any], tuple[np.ndarray, np.ndarray]], en_az_ic: int = EN_AZ_IC
    ) -> None:
        """esle: iki karenin ozelliklerinden eslesen pikselleri verir; en_az_ic: daha azi hareket sayilmaz."""
        self._kamera, self._esle, self._en_az_ic = kamera, esle, en_az_ic
        self._sure = 0.0  # son saglam hareketin suresi
        self._son: tuple[Any, Poz] | None = None  # son saglam kare
        self._hiz = np.zeros(2)
        self._tahmini = np.zeros(2)  # son saglam kareden beri olculmeden bildirilen yol
        self._olcumsuz = 0

    def ilerle(self, ozellik: Any | None, olcum: Poz, sure_s: float | None = None) -> Adim:
        """Bir adim: ozellik None ise goruntu yoktur. sure_s: onceki kareden beri gecen sure; biliniyorsa
        olculemeyen adimin belirsizligi ona gore buyur (ucus hatti donusleri)."""
        if self._son is None:
            if ozellik is not None:
                self._son = (ozellik, olcum)
            return Adim(np.zeros(2), 0.0, "ilk")
        h, onceki = None, self._son[1]
        if ozellik is not None:
            h = hareket_olc(self._kamera, *self._esle(self._son[0], ozellik), onceki, olcum)
            self._son = (ozellik, olcum)
            if h is not None and h.ic_sayisi < self._en_az_ic:
                h = None
        if h is not None:
            self._sure = sure_s or 0.0
            artim = h.artim - self._tahmini
            self._hiz = h.artim / (self._olcumsuz + 1)
            self._tahmini, self._olcumsuz = np.zeros(2), 0
            return Adim(artim, h.std_m, "goruntu")
        if sure_s and self._sure and ozellik is not None and not self._olcumsuz:
            yol = float(np.hypot(*self._hiz)) * sure_s / self._sure
            if abs(math.remainder(olcum.yaw - onceki.yaw, 2 * math.pi)) > DONUS:
                return Adim(np.zeros(2), 0.7 * yol, "tahmin")
            return Adim(self._hiz * sure_s / self._sure, max(HIZ_DEGISIM_STD_M, 0.25 * yol), "tahmin")
        self._olcumsuz += 1
        std = HIZ_DEGISIM_STD_M * self._olcumsuz
        self._tahmini = np.zeros(2) if ozellik is not None else self._tahmini + self._hiz
        if ozellik is not None:
            self._olcumsuz = 0
        return Adim(self._hiz.copy(), std, "tahmin")
