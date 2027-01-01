"""Goruntuyle geri donus (ADR 0026): giderken gorulen karelerin izi, donuste konumu haritasiz duzeltir."""

import math
from typing import Any

import numpy as np

from .hareket import Hareket

YARICAP_M = 45.0  # izdeki kare bundan uzaksa iki kare yeterince ortak yer gormez
ACI_ORANI = 0.1  # pusula ve yukseklik yanlisi, iki kare arasindaki uzaklikla buyuyen hata yapar
KAPI, KAPI_PAYI_M = 3.0, 15.0  # izin kendi sapmasi kadar pay
EN_AZ_IC = 150  # kesifte yanlis bir eslesme 105 nokta verdi; yan yana seritlerde dogrular cogunlukla 150-1000
AZ, COK, BELIRSIZ_M = 3, 12, 10.0  # donus virajinda yol olculemeyince daha cok kareye bakilir


class DonusIzi:
    """Gidiste goruntu hareketiyle yerlesen kareler; donuste konum izin kendi cercevesinde tutulur.

    Iz gercek yerinden saparak buyur ama basi baslangic noktasidir: ize gore dogru kalan arac eve doner.
    """

    def __init__(self, en) -> None:
        self.konum, self._var = np.asarray(en, float).copy(), 0.0
        self._yer: list[np.ndarray] = []
        self.kareler: list[Any] = []

    @property
    def std_m(self) -> float:
        return math.sqrt(self._var)

    def ilerle(self, artim, std_m: float) -> None:
        """Onceki kareden bu yana goruntuden olculen yol."""
        self.konum = self.konum + np.asarray(artim, float)
        self._var += std_m**2

    def birak(self, kare: Any) -> None:
        """Gidiste kareyi ize ekler. Iz kendi cercevesini tanimlar, bu yuzden belirsizlik burada sifirlanir."""
        self._yer.append(self.konum.copy())
        self.kareler.append(kare)
        self._var = 0.0

    def yakin(self) -> list[int]:
        """Simdiki tahmine en yakin iz kareleri, yakindan uzaga; yer belirsizse daha cok kare."""
        if not self._yer:
            return []
        adet = COK if self.std_m > BELIRSIZ_M else AZ
        uzak = np.hypot(*(np.array(self._yer) - self.konum).T)
        return [int(i) for i in np.argsort(uzak)[:adet] if uzak[i] <= YARICAP_M + 2 * self.std_m]

    def duzelt(self, i: int, h: Hareket) -> bool:
        """h: izdeki i. kareden simdiki kareye olculen yol. Az noktaliysa ya da tahminden cok uzaksa alinmaz."""
        if h.ic_sayisi < EN_AZ_IC:
            return False
        fark = self._yer[i] + h.artim - self.konum
        olcum = h.std_m**2 + (ACI_ORANI * float(np.hypot(*h.artim))) ** 2
        if float(np.hypot(*fark)) > KAPI * math.sqrt(self._var + olcum) + KAPI_PAYI_M:
            return False
        k = self._var / (self._var + olcum) if self._var + olcum > 0 else 0.0
        self.konum, self._var = self.konum + k * fark, (1 - k) * self._var
        return True
