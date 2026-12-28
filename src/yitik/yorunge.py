"""Gecerli ucus alaninda nokta, yorunge ve gurultulu odometri uretimi."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np


def gecerli_merkezler(
    maske: np.ndarray,
    x0: float,
    y0: float,
    gsd: float,
    yaricap_m: float,
) -> np.ndarray:
    """Verilen yaricapin gecerli alana sigdigi piksel merkezlerini dondurur."""
    del x0, y0
    maske_bool = np.asarray(maske, dtype=bool)
    r_px = int(math.ceil(yaricap_m / gsd))
    if r_px <= 0:
        return maske_bool.copy()
    yukseklik, genislik = maske_bool.shape
    if yukseklik <= 2 * r_px or genislik <= 2 * r_px:
        return np.zeros_like(maske_bool, dtype=bool)

    cekirdek = np.ones((2 * r_px + 1, 2 * r_px + 1), dtype=np.uint8)
    asinmis = cv2.erode(
        maske_bool.astype(np.uint8),
        cekirdek,
        borderType=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    return asinmis > 0


def kare_noktalari(
    maske: np.ndarray,
    x0: float,
    y0: float,
    gsd: float,
    yaricap_m: float,
    adet: int,
    en_az_aralik_m: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Gecerli merkezler icinden minimum aralikli rastgele EN noktalari secer."""
    if adet <= 0:
        return np.empty((0, 2), dtype=np.float64)

    gecerli = gecerli_merkezler(maske, x0, y0, gsd, yaricap_m)
    satirlar, sutunlar = np.nonzero(gecerli)
    toplam = len(satirlar)
    if toplam == 0:
        return np.empty((0, 2), dtype=np.float64)

    if en_az_aralik_m <= 0.0:
        secim = rng.choice(toplam, size=min(adet, toplam), replace=False)
        dogu = x0 + (sutunlar[secim] + 0.5) * gsd
        kuzey = y0 - (satirlar[secim] + 0.5) * gsd
        return np.column_stack([dogu, kuzey]).astype(np.float64, copy=False)

    indeksler = (
        rng.permutation(toplam)
        if toplam <= 200_000
        else rng.integers(0, toplam, size=min(toplam, max(adet * 100, 50_000)))
    )
    hucre = float(en_az_aralik_m)
    min_kare = hucre * hucre
    izgara: dict[tuple[int, int], list[tuple[float, float]]] = {}
    secilen: list[tuple[float, float]] = []

    for idx in indeksler:
        e = x0 + (float(sutunlar[idx]) + 0.5) * gsd
        n = y0 - (float(satirlar[idx]) + 0.5) * gsd
        gx = int(math.floor(e / hucre))
        gy = int(math.floor(n / hucre))

        uygun = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for pe, pn in izgara.get((gx + dx, gy + dy), ()):
                    if (e - pe) ** 2 + (n - pn) ** 2 < min_kare:
                        uygun = False
                        break
                if not uygun:
                    break
            if not uygun:
                break

        if uygun:
            secilen.append((e, n))
            izgara.setdefault((gx, gy), []).append((e, n))
            if len(secilen) >= adet:
                break

    if not secilen:
        return np.empty((0, 2), dtype=np.float64)
    return np.asarray(secilen, dtype=np.float64).reshape(-1, 2)


def yorunge_uret(
    maske: np.ndarray,
    x0: float,
    y0: float,
    gsd: float,
    yaricap_m: float,
    uzunluk_m: float,
    adim_m: float,
    rng: np.random.Generator,
    deneme: int = 200,
) -> np.ndarray | None:
    """Gecerli merkezler icinde sabit adimli ve yumusak donuslu ucus yorungesi uretir."""
    if uzunluk_m <= 0.0 or adim_m <= 0.0:
        return None

    gecerli = gecerli_merkezler(maske, x0, y0, gsd, yaricap_m)
    satirlar, sutunlar = np.nonzero(gecerli)
    if len(satirlar) == 0:
        return None

    yukseklik, genislik = gecerli.shape
    mesafe_haritasi = cv2.distanceTransform(gecerli.astype(np.uint8), cv2.DIST_L2, 5) * gsd
    hedef_adim = max(1, int(round(uzunluk_m / adim_m)))
    en_az_adim = max(1, int(math.ceil(0.5 * uzunluk_m / adim_m)))
    maks_donus = math.radians(20.0) - 1e-9
    aday_donusler = np.linspace(-maks_donus, maks_donus, 17)

    def _mesafe_al(e: float, n: float) -> float:
        sutun = int(math.floor((e - x0) / gsd))
        satir = int(math.floor((y0 - n) / gsd))
        if satir < 0 or satir >= yukseklik or sutun < 0 or sutun >= genislik:
            return -1.0
        if not gecerli[satir, sutun]:
            return -1.0
        return float(mesafe_haritasi[satir, sutun])

    en_iyi: list[tuple[float, float]] = []
    for _ in range(deneme):
        bas_idx = int(rng.integers(0, len(satirlar)))
        e = x0 + (float(sutunlar[bas_idx]) + 0.5) * gsd
        n = y0 - (float(satirlar[bas_idx]) + 0.5) * gsd
        yon = float(rng.uniform(0.0, 2.0 * math.pi))
        noktalar: list[tuple[float, float]] = [(e, n)]

        for _ in range(hedef_adim):
            donus = float(np.clip(rng.normal(0.0, maks_donus * 0.45), -maks_donus, maks_donus))
            yeni_yon = yon + donus
            ne = e + adim_m * math.sin(yeni_yon)
            nn = n + adim_m * math.cos(yeni_yon)
            aciklik = _mesafe_al(ne, nn)

            if aciklik < 1.5 * adim_m:
                en_iyi_aday: tuple[float, float, float, float] | None = None
                for aday_d in aday_donusler:
                    ayon = yon + float(aday_d)
                    ae = e + adim_m * math.sin(ayon)
                    an = n + adim_m * math.cos(ayon)
                    a_mesafe = _mesafe_al(ae, an)
                    if a_mesafe < 0.0:
                        continue
                    ileri_e = ae + adim_m * math.sin(ayon)
                    ileri_n = an + adim_m * math.cos(ayon)
                    ileri_mesafe = max(0.0, _mesafe_al(ileri_e, ileri_n))
                    puan = a_mesafe + 0.5 * ileri_mesafe
                    if en_iyi_aday is None or puan > en_iyi_aday[0]:
                        en_iyi_aday = (puan, ae, an, ayon)
                if en_iyi_aday is None:
                    break
                _, ne, nn, yeni_yon = en_iyi_aday

            noktalar.append((ne, nn))
            e, n, yon = ne, nn, yeni_yon

        if len(noktalar) > len(en_iyi):
            en_iyi = noktalar
        if len(en_iyi) - 1 >= hedef_adim:
            return np.asarray(en_iyi, dtype=np.float64)

    if len(en_iyi) - 1 >= en_az_adim:
        return np.asarray(en_iyi, dtype=np.float64)
    return None


@dataclass(frozen=True)
class OdometriModeli:
    """Olcek, yon kaymasi ve beyaz gurultu iceren odometri hata modeli."""

    olcek_std: float = 0.02
    yon_kayma_std: float = float(np.deg2rad(0.5))
    beyaz_std_m: float = 0.3


def odometri_uret(
    yol: np.ndarray,
    model: OdometriModeli,
    rng: np.random.Generator,
) -> np.ndarray:
    """Verilen EN yorungesinden gurultulu odometri artimlari uretir."""
    yol_dizi = np.asarray(yol, dtype=np.float64)
    if len(yol_dizi) < 2:
        return np.empty((0, 2), dtype=np.float64)

    gercek = np.diff(yol_dizi, axis=0)
    adim_sayisi = len(gercek)

    olcek = 1.0 + float(rng.normal(0.0, model.olcek_std)) if model.olcek_std > 0.0 else 1.0
    if model.yon_kayma_std > 0.0:
        aci = np.cumsum(rng.normal(0.0, model.yon_kayma_std, size=adim_sayisi))
    else:
        aci = np.zeros(adim_sayisi, dtype=np.float64)

    kos = np.cos(aci)
    sin = np.sin(aci)
    de = kos * gercek[:, 0] - sin * gercek[:, 1]
    dn = sin * gercek[:, 0] + kos * gercek[:, 1]
    donmus = np.column_stack([de, dn])

    if model.beyaz_std_m > 0.0:
        gurultu = rng.normal(0.0, model.beyaz_std_m, size=(adim_sayisi, 2))
    else:
        gurultu = 0.0
    return olcek * donmus + gurultu


def yollari_topla(baslangic: np.ndarray, artimlar: np.ndarray) -> np.ndarray:
    """Baslangic konumu ve artimlari toplayarak tam EN yorungesini olusturur."""
    bas = np.asarray(baslangic, dtype=np.float64).reshape(1, 2)
    art = np.asarray(artimlar, dtype=np.float64).reshape(-1, 2)
    if len(art) == 0:
        return bas.copy()
    return np.vstack([bas, bas + np.cumsum(art, axis=0)])
