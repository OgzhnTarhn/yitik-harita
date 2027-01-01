"""Otopilot koprusu (ADR 0024): gec gelen harita konumunu, aradaki goruntu hareketiyle simdiki ana tasir."""

import math
from bisect import bisect_right
from dataclasses import dataclass

import cv2
import numpy as np
from pyproj import Transformer

from .hareket import hareket_olc
from .kamera import Kamera, Poz

DERECE_M = 111318.84502145034  # ArduPilot'un yerel duzlemindeki metre/derece
SAKLANAN_S = 30.0
SIFIRLAMA_M = 15.0  # harita duzeltmesi bundan buyukse otopilota "konum sicradi" denir
KAYMA_ORANI, IVME_MS2 = 0.05, 1.0  # kare geldikten sonraki yolda ve olculmeyen surede buyuyen hata


class YerelCerceve:
    """Harita (UTM) konumu <-> otopilotun baslangic noktasina gore kuzey/dogu metresi ve enlem/boylam."""

    def __init__(self, epsg: int, enlem: float, boylam: float) -> None:
        self.enlem, self.boylam = enlem, boylam
        self._dunya = Transformer.from_crs(epsg, 4326, always_xy=True)
        self._harita = Transformer.from_crs(4326, epsg, always_xy=True)

    def dunya(self, en) -> tuple[float, float]:
        """(E, N) -> (enlem, boylam)."""
        boylam, enlem = self._dunya.transform(float(en[0]), float(en[1]))
        return enlem, boylam

    def harita(self, enlem: float, boylam: float) -> np.ndarray:
        return np.array(self._harita.transform(boylam, enlem))

    def yerel(self, en) -> np.ndarray:
        """(E, N) -> baslangica gore (kuzey, dogu) metre."""
        enlem, boylam = self.dunya(en)
        kucultme = math.cos(math.radians((enlem + self.enlem) / 2))
        return np.array([(enlem - self.enlem) * DERECE_M, (boylam - self.boylam) * DERECE_M * kucultme])

    def yakinsama(self, en) -> float:
        """Harita kuzeyinin gercek kuzeye gore acisi (radyan); otopilotun yonu gercek kuzeyedir."""
        a, b = self.yerel(en), self.yerel(np.asarray(en, float) + [0.0, 100.0])
        return math.atan2(b[1] - a[1], b[0] - a[0])


@dataclass(frozen=True)
class Tahmin:
    """Simdiki ana tasinmis konum; sifirlama her sicramada bir artar."""

    en: np.ndarray
    hiz: np.ndarray
    std_m: float
    sifirlama: int


class KonumKoprusu:
    """Motor karenin cekildigi anin konumunu verir; kopru o andan bu yana olculen yolu ekler."""

    def __init__(self, t: float, en, std_m: float) -> None:
        self._zaman, self._yol = [t], [np.zeros(2)]
        self._hiz, self._sifirlama = np.zeros(2), 0
        self._kok = (t, np.asarray(en, float), std_m)

    def _yol_al(self, t: float) -> np.ndarray:
        """Baslangictan t anina kadar gidilen yol: olcumler arasi dogrusal, son olcumden sonra son hizla."""
        i = bisect_right(self._zaman, t)
        if i == len(self._zaman):
            return self._yol[-1] + self._hiz * (t - self._zaman[-1])
        if i == 0:
            return self._yol[0]
        a, b = self._zaman[i - 1], self._zaman[i]
        return self._yol[i - 1] + (self._yol[i] - self._yol[i - 1]) * (t - a) / (b - a)

    def hareket(self, t: float, artim) -> None:
        """Son cagridan t anina kadar olculen yol; None ise olculemedi, son hiz surdurulur."""
        sure = t - self._zaman[-1]
        if sure <= 0:
            return
        artim = self._hiz * sure if artim is None else np.asarray(artim, float)
        self._hiz = artim / sure
        self._zaman.append(t)
        self._yol.append(self._yol[-1] + artim)
        while t - self._zaman[0] > SAKLANAN_S:
            self._zaman.pop(0)
            self._yol.pop(0)

    def artim(self, t0: float, t1: float) -> np.ndarray:
        """Iki an arasindaki yol; motora giden kareler arasi hareket."""
        return self._yol_al(t1) - self._yol_al(t0)

    def kare(self, t0: float, en, std_m: float) -> None:
        """Motorun t0 aninda cekilen kare icin verdigi konum."""
        onceki = self.simdi(t0).en
        if np.hypot(*(np.asarray(en, float) - onceki)) > SIFIRLAMA_M:
            self._sifirlama += 1
        self._kok = (t0, np.asarray(en, float), std_m)

    def simdi(self, t: float) -> Tahmin:
        t0, en, std = self._kok
        yol, kor = self._yol_al(t) - self._yol_al(t0), max(0.0, t - self._zaman[-1])
        std = math.sqrt(std**2 + (KAYMA_ORANI * float(np.hypot(*yol))) ** 2 + (IVME_MS2 * kor**2 / 2) ** 2)
        return Tahmin(en + yol, self._hiz.copy(), std, self._sifirlama)


class AkisHareketi:
    """Sik gelen kareler arasindaki yer degistirme: optik akisla izlenen noktalar, egim ve yukseklik olcumuyle."""

    def __init__(self, kamera: Kamera, nokta: int = 300) -> None:
        self._kamera, self._nokta, self._son = kamera, nokta, None

    def ekle(self, kare: np.ndarray, olcum: Poz) -> np.ndarray | None:
        """Onceki kareden bu kareye (dogu, kuzey) yol; ilk karede ya da olculemezse None."""
        gri, son = cv2.cvtColor(kare, cv2.COLOR_RGB2GRAY), self._son
        self._son = (gri, olcum)
        if son is None:
            return None
        a = cv2.goodFeaturesToTrack(son[0], self._nokta, 0.01, 10)
        if a is None:
            return None
        b, tamam, _ = cv2.calcOpticalFlowPyrLK(son[0], gri, a, None, winSize=(21, 21), maxLevel=4)
        ic = tamam.ravel() == 1
        h = hareket_olc(
            self._kamera, a[ic].reshape(-1, 2).astype(float), b[ic].reshape(-1, 2).astype(float), son[1], olcum
        )
        return None if h is None else h.artim
