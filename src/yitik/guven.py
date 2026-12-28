"""Harita eslestirme konumlarinda guven, hata olcegi ve koruma siniri (PL) hesabi."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression, QuantileRegressor

from yitik.istatistik import bolunmus_conformal, crc_esigi, grup_ortalamasi

ADAY_OZELLIKLERI: tuple[str, ...] = (
    "log_ic",
    "ic_orani",
    "log_eslesme",
    "rms",
    "yayilim",
    "aday_skoru",
    "skor_sirasi",
    "ic_payi",
    "destek",
    "yaw_fark",
    "h_fark",
)

_DESTEK_YARICAPI_M = 25.0
_MIN_KUTU_ORNEK = 40
_OLCEK_KANTILI = 0.8


def _aci_farki(a: float, b: float) -> float:
    """Iki radyan aci arasindaki en kisa mutlak farki [0, pi] araliginda verir."""
    return abs((a - b + math.pi) % (2.0 * math.pi) - math.pi)


def _grup_agirliklari(grup: np.ndarray) -> np.ndarray:
    """Her gruba esit toplam agirlik veren ornek agirliklarini (toplami n) hesaplar."""
    g = np.asarray(grup)
    n = g.size
    if n == 0:
        return np.empty(0, dtype=np.float64)
    _, ters, sayim = np.unique(g, return_inverse=True, return_counts=True)
    grup_sayisi = sayim.size
    return (float(n) / (float(grup_sayisi) * sayim[ters])).astype(np.float64)


def _agirlikli_kantil(deger: np.ndarray, agirlik: np.ndarray, kantil: float) -> float:
    """Pozitif agirlikli orneklerin istenen kantilini dogrusal ara degerleme ile hesaplar."""
    sira = np.argsort(deger, kind="mergesort")
    d = deger[sira]
    w = agirlik[sira]
    toplam = float(np.sum(w))
    if toplam <= 0.0:
        return float(np.quantile(d, kantil))
    kum = np.cumsum(w) - 0.5 * w
    return float(np.interp(kantil * toplam, kum, d))


def _azalan_havuz(degerler: np.ndarray, agirliklar: np.ndarray) -> np.ndarray:
    """Bitisik ihlalcileri birlestirerek agirlikli artmayan dizi uretir."""
    yigin: list[list[float | int]] = []
    for v, w in zip(degerler, agirliklar, strict=True):
        yigin.append([float(v), float(w), 1])
        while len(yigin) >= 2 and float(yigin[-2][0]) < float(yigin[-1][0]):
            ust = yigin.pop()
            alt = yigin.pop()
            w_top = float(alt[1]) + float(ust[1])
            ort = (float(alt[0]) * float(alt[1]) + float(ust[0]) * float(ust[1])) / max(w_top, 1e-12)
            yigin.append([ort, w_top, int(alt[2]) + int(ust[2])])
    sonuc = np.empty(degerler.size, dtype=np.float64)
    konum = 0
    for blok in yigin:
        adet = int(blok[2])
        sonuc[konum : konum + adet] = float(blok[0])
        konum += adet
    return sonuc


def aday_ozellikleri(
    kare: dict[str, Any],
    olc_yaw: float,
    olc_h: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Karedeki konumu cozulmus adaylarin ozellik matrisi, konum ve indekslerini dondurur."""
    adaylar: list[dict[str, Any]] = kare.get("adaylar", [])
    d = len(ADAY_OZELLIKLERI)
    if not adaylar:
        return (
            np.empty((0, d), dtype=np.float64),
            np.empty((0, 2), dtype=np.float64),
            np.empty(0, dtype=np.int64),
        )

    skorlar = np.array([float(a["skor"]) for a in adaylar], dtype=np.float64)
    sira_idx = np.argsort(-skorlar, kind="stable")
    sira = np.empty(len(adaylar), dtype=np.float64)
    sira[sira_idx] = np.arange(len(adaylar), dtype=np.float64)

    gecerli_idx = [i for i, a in enumerate(adaylar) if a.get("konum") is not None]
    m = len(gecerli_idx)
    if m == 0:
        return (
            np.empty((0, d), dtype=np.float64),
            np.empty((0, 2), dtype=np.float64),
            np.empty(0, dtype=np.int64),
        )

    konumlar = np.empty((m, 2), dtype=np.float64)
    icler = np.empty(m, dtype=np.float64)
    for k, i in enumerate(gecerli_idx):
        knm = adaylar[i]["konum"]
        konumlar[k, 0] = float(knm["e"])
        konumlar[k, 1] = float(knm["n"])
        icler[k] = max(float(knm["ic"]), 0.0)

    toplam_ic = float(np.sum(icler))
    fark = konumlar[:, None, :] - konumlar[None, :, :]
    mesafe = np.hypot(fark[:, :, 0], fark[:, :, 1])
    yakin_ic = (mesafe <= _DESTEK_YARICAPI_M) @ icler

    x = np.empty((m, d), dtype=np.float64)
    for k, i in enumerate(gecerli_idx):
        aday = adaylar[i]
        knm = aday["konum"]
        ic_deger = icler[k]
        ic_payi = ic_deger / toplam_ic if toplam_ic > 0.0 else 0.0
        destek = float(yakin_ic[k]) / toplam_ic if toplam_ic > 0.0 else 0.0
        x[k] = (
            math.log1p(ic_deger),
            float(knm["ic_orani"]),
            math.log1p(max(float(aday["eslesme"]), 0.0)),
            float(knm["rms"]),
            float(knm["yayilim"]),
            float(aday["skor"]),
            float(sira[i]),
            ic_payi,
            destek,
            _aci_farki(float(knm["yaw"]), float(olc_yaw)),
            abs(float(knm["h"]) - float(olc_h)),
        )

    return x, konumlar, np.array(gecerli_idx, dtype=np.int64)


class OlasilikModeli:
    """Standartlastirilmis ozellikler uzerinde L2 lojistik regresyon olasilik modeli."""

    def __init__(self) -> None:
        self.mean: np.ndarray = np.empty(0, dtype=np.float64)
        self.scale: np.ndarray = np.empty(0, dtype=np.float64)
        self.coef: np.ndarray = np.empty(0, dtype=np.float64)
        self.intercept: float = 0.0

    def uydur(self, x: np.ndarray, y: np.ndarray, grup: np.ndarray) -> OlasilikModeli:
        """Grup agirlikli L2 lojistik regresyonu egitir; tek sinifta sabit olasilik uretir."""
        xa = np.asarray(x, dtype=np.float64)
        ya = np.asarray(y, dtype=bool)
        n, d = xa.shape
        if n == 0:
            self.mean = np.zeros(d, dtype=np.float64)
            self.scale = np.ones(d, dtype=np.float64)
            self.coef = np.zeros(d, dtype=np.float64)
            self.intercept = 0.0
            return self

        self.mean = np.mean(xa, axis=0).astype(np.float64)
        std = np.std(xa, axis=0).astype(np.float64)
        self.scale = np.where(std < 1e-12, 1.0, std)

        if np.all(ya) or not np.any(ya):
            self.coef = np.zeros(d, dtype=np.float64)
            self.intercept = 50.0 if bool(ya[0]) else -50.0
            return self

        xs = (xa - self.mean) / self.scale
        agirlik = _grup_agirliklari(grup)
        model = LogisticRegression(max_iter=1000)
        model.fit(xs, ya.astype(np.int64), sample_weight=agirlik)
        self.coef = np.asarray(model.coef_[0], dtype=np.float64)
        self.intercept = float(model.intercept_[0])
        return self

    def olasilik(self, x: np.ndarray) -> np.ndarray:
        """Saklanan parametrelerle [0, 1] araliginda olasilik tahminleri hesaplar."""
        xa = np.asarray(x, dtype=np.float64)
        if xa.shape[0] == 0:
            return np.empty(0, dtype=np.float64)
        z = ((xa - self.mean) / self.scale) @ self.coef + self.intercept
        z = np.clip(z, -500.0, 500.0)
        return (1.0 / (1.0 + np.exp(-z))).astype(np.float64)

    def sozluk(self) -> dict[str, Any]:
        """Model parametrelerini JSON uyumlu sozluge donusturur."""
        return {
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "coef": self.coef.tolist(),
            "intercept": float(self.intercept),
        }

    @classmethod
    def sozlukten(cls, veri: dict[str, Any]) -> OlasilikModeli:
        """JSON uyumlu sozlukten olasilik modelini yeniden olusturur."""
        model = cls()
        model.mean = np.asarray(veri["mean"], dtype=np.float64)
        model.scale = np.asarray(veri["scale"], dtype=np.float64)
        model.coef = np.asarray(veri["coef"], dtype=np.float64)
        model.intercept = float(veri["intercept"])
        return model


class OlcekModeli:
    """Secilen konum icin metre cinsinden pozitif hata olcegi sigma(x) tahmin eder."""

    def __init__(self, tur: str = "ic") -> None:
        if tur not in {"ic", "dogrusal", "sabit"}:
            raise ValueError(f"bilinmeyen olcek turu: {tur}")
        self.tur: str = tur
        self.sinirlar: np.ndarray = np.empty(0, dtype=np.float64)
        self.degerler: np.ndarray = np.array([1.0], dtype=np.float64)
        self.mean: np.ndarray = np.empty(0, dtype=np.float64)
        self.scale: np.ndarray = np.empty(0, dtype=np.float64)
        self.coef: np.ndarray = np.empty(0, dtype=np.float64)
        self.intercept: float = math.log1p(1.0)

    def uydur(
        self,
        x: np.ndarray,
        ic: np.ndarray,
        hata: np.ndarray,
        grup: np.ndarray,
    ) -> OlcekModeli:
        """Gecerli (nan olmayan) hatalar uzerinde grup agirlikli olcek modelini egitir."""
        if self.tur == "sabit":
            return self

        xa = np.asarray(x, dtype=np.float64)
        ica = np.asarray(ic, dtype=np.float64)
        ha = np.asarray(hata, dtype=np.float64)
        ga = np.asarray(grup)

        if self.tur == "ic":
            gecerli = np.isfinite(ha) & np.isfinite(ica)
            if not np.any(gecerli):
                self.sinirlar = np.empty(0, dtype=np.float64)
                self.degerler = np.array([1.0], dtype=np.float64)
                return self
            self._uydur_ic(ica[gecerli], ha[gecerli], ga[gecerli])
            return self

        gecerli = np.isfinite(ha) & np.all(np.isfinite(xa), axis=1)
        d = xa.shape[1]
        if not np.any(gecerli):
            self.mean = np.zeros(d, dtype=np.float64)
            self.scale = np.ones(d, dtype=np.float64)
            self.coef = np.zeros(d, dtype=np.float64)
            self.intercept = math.log1p(1.0)
            return self

        xv = xa[gecerli]
        hv = ha[gecerli]
        gv = ga[gecerli]
        self.mean = np.mean(xv, axis=0).astype(np.float64)
        std = np.std(xv, axis=0).astype(np.float64)
        self.scale = np.where(std < 1e-12, 1.0, std)
        xs = (xv - self.mean) / self.scale
        y = np.log1p(np.maximum(hv, 0.0))
        agirlik = _grup_agirliklari(gv)
        reg = QuantileRegressor(quantile=_OLCEK_KANTILI, alpha=1e-3, solver="highs")
        reg.fit(xs, y, sample_weight=agirlik)
        self.coef = np.asarray(reg.coef_, dtype=np.float64)
        self.intercept = float(reg.intercept_)
        return self

    def _uydur_ic(self, ic: np.ndarray, hata: np.ndarray, grup: np.ndarray) -> None:
        """Inlier sayisina gore en az 40 ornekli kutularda artmayan 0.8 kantil adimi uydurur."""
        agirlik = _grup_agirliklari(grup)
        sira = np.argsort(ic, kind="mergesort")
        ic_s = ic[sira]
        h_s = np.maximum(hata[sira], 0.0)
        w_s = agirlik[sira]

        tekil, baslangic, sayim = np.unique(ic_s, return_index=True, return_counts=True)
        n = ic_s.size
        kutu_bas = 0
        kutu_adet = 0
        kalan = n
        sinirlar: list[float] = []
        kantiller: list[float] = []
        kutu_agirlik: list[float] = []

        for j in range(tekil.size):
            adet = int(sayim[j])
            kutu_adet += adet
            kalan -= adet
            if kutu_adet >= _MIN_KUTU_ORNEK and kalan >= _MIN_KUTU_ORNEK:
                bitis = int(baslangic[j]) + adet
                kantiller.append(_agirlikli_kantil(h_s[kutu_bas:bitis], w_s[kutu_bas:bitis], _OLCEK_KANTILI))
                kutu_agirlik.append(float(np.sum(w_s[kutu_bas:bitis])))
                sinirlar.append(0.5 * (float(tekil[j]) + float(tekil[j + 1])))
                kutu_bas = bitis
                kutu_adet = 0

        kantiller.append(_agirlikli_kantil(h_s[kutu_bas:n], w_s[kutu_bas:n], _OLCEK_KANTILI))
        kutu_agirlik.append(float(np.sum(w_s[kutu_bas:n])))

        havuz = _azalan_havuz(
            np.asarray(kantiller, dtype=np.float64),
            np.asarray(kutu_agirlik, dtype=np.float64),
        )
        self.sinirlar = np.asarray(sinirlar, dtype=np.float64)
        self.degerler = np.maximum(havuz, 1e-3)

    def olcek(self, x: np.ndarray, ic: np.ndarray) -> np.ndarray:
        """Verilen kareler icin pozitif hata olcegini (metre) dondurur."""
        ica = np.asarray(ic, dtype=np.float64)
        if self.tur == "sabit":
            return np.ones(ica.shape[0], dtype=np.float64)
        if self.tur == "ic":
            if ica.shape[0] == 0:
                return np.empty(0, dtype=np.float64)
            idx = np.searchsorted(self.sinirlar, ica, side="right")
            return self.degerler[idx].astype(np.float64)

        xa = np.asarray(x, dtype=np.float64)
        if xa.shape[0] == 0:
            return np.empty(0, dtype=np.float64)
        tahmin = ((xa - self.mean) / self.scale) @ self.coef + self.intercept
        sigma = np.expm1(np.clip(tahmin, -20.0, 20.0))
        return np.clip(sigma, 1.0, 2000.0).astype(np.float64)

    def sozluk(self) -> dict[str, Any]:
        """Olcek modeli parametrelerini JSON uyumlu sozluk olarak dondurur."""
        if self.tur == "sabit":
            return {"tur": "sabit"}
        if self.tur == "ic":
            return {
                "tur": "ic",
                "sinirlar": self.sinirlar.tolist(),
                "degerler": self.degerler.tolist(),
            }
        return {
            "tur": "dogrusal",
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "coef": self.coef.tolist(),
            "intercept": float(self.intercept),
        }

    @classmethod
    def sozlukten(cls, veri: dict[str, Any]) -> OlcekModeli:
        """JSON uyumlu sozlukten olcek modelini olusturur."""
        tur = str(veri["tur"])
        model = cls(tur)
        if tur == "ic":
            model.sinirlar = np.asarray(veri["sinirlar"], dtype=np.float64)
            model.degerler = np.asarray(veri["degerler"], dtype=np.float64)
        elif tur == "dogrusal":
            model.mean = np.asarray(veri["mean"], dtype=np.float64)
            model.scale = np.asarray(veri["scale"], dtype=np.float64)
            model.coef = np.asarray(veri["coef"], dtype=np.float64)
            model.intercept = float(veri["intercept"])
        return model


@dataclass(frozen=True)
class SinirSonucu:
    """Koruma siniri (PL) dizisi ve disarida birakilan grup basina kalibrasyon esigi."""

    pl: np.ndarray
    esik: dict[Any, float]


def loro_sinir(
    x: np.ndarray,
    ic: np.ndarray,
    hata: np.ndarray,
    grup: np.ndarray,
    olcek_turu: str,
    kalibrasyon: str,
    alfa: float,
) -> SinirSonucu:
    """Bir bolge disarida birakarak (LORO) sizintisiz koruma siniri (PL) hesaplar."""
    if kalibrasyon not in {"crc", "bolunmus"}:
        raise ValueError(f"bilinmeyen kalibrasyon yontemi: {kalibrasyon}")

    xa = np.asarray(x, dtype=np.float64)
    ica = np.asarray(ic, dtype=np.float64)
    ha = np.asarray(hata, dtype=np.float64)
    ga = np.asarray(grup)

    gruplar = list(dict.fromkeys(ga.tolist()))
    pl = np.full(ha.shape[0], np.inf, dtype=np.float64)
    esik: dict[Any, float] = {}

    for g in gruplar:
        maske_g = ga == g
        diger_gruplar = [h for h in gruplar if h != g]
        puanlar: dict[Any, np.ndarray] = {}
        for h in diger_gruplar:
            maske_h = ga == h
            maske_egitim = (~maske_g) & (~maske_h)
            ic_model = OlcekModeli(olcek_turu).uydur(
                xa[maske_egitim], ica[maske_egitim], ha[maske_egitim], ga[maske_egitim]
            )
            olcek_h = ic_model.olcek(xa[maske_h], ica[maske_h])
            hata_h = ha[maske_h]
            with np.errstate(invalid="ignore", divide="ignore"):
                puanlar[h] = np.where(np.isnan(hata_h), 0.0, hata_h / olcek_h)

        lam = crc_esigi(puanlar, alfa) if kalibrasyon == "crc" else bolunmus_conformal(puanlar, alfa)
        esik[g] = float(lam)

        if math.isfinite(lam):
            maske_diger = ~maske_g
            tam_model = OlcekModeli(olcek_turu).uydur(
                xa[maske_diger], ica[maske_diger], ha[maske_diger], ga[maske_diger]
            )
            olcek_g = tam_model.olcek(xa[maske_g], ica[maske_g])
            pl[maske_g] = np.where(np.isnan(ha[maske_g]), np.inf, lam * olcek_g)

    return SinirSonucu(pl=pl, esik=esik)


def _nan_none(deger: float) -> float | None:
    """NaN degerini None olarak, digerlerini float olarak dondurur."""
    return None if math.isnan(deger) else float(deger)


def sinir_ozeti(
    pl: np.ndarray,
    hata: np.ndarray,
    grup: np.ndarray,
    al: float = 25.0,
) -> dict[str, Any]:
    """Koruma siniri icin grup ortalamali ve grup bazli asim, kullanim ve guven ozetini verir."""
    pla = np.asarray(pl, dtype=np.float64)
    ha = np.asarray(hata, dtype=np.float64)
    ga = np.asarray(grup)

    cevapli = ~np.isnan(ha)
    with np.errstate(invalid="ignore"):
        kabul = cevapli & (pla <= al)
        asim_ind = (cevapli & (ha > pla)).astype(np.float64)
        kull_ind = kabul.astype(np.float64)
        yg_ind = (kabul & (ha > al)).astype(np.float64)
        kyg_ind = np.where(kabul, (ha > al).astype(np.float64), np.nan)
        basari_ind = (kabul & (ha <= al)).astype(np.float64)

    asim_ort, asim_g = grup_ortalamasi(asim_ind, ga)
    cevapli_asim = grup_ortalamasi(np.where(cevapli, asim_ind, np.nan), ga)[0]  # cevapsiz kare orani seyreltmez
    kull_ort, kull_g = grup_ortalamasi(kull_ind, ga)
    yg_ort, yg_g = grup_ortalamasi(yg_ind, ga)
    kyg_ort, kyg_g = grup_ortalamasi(kyg_ind, ga)
    basari_ort, basari_g = grup_ortalamasi(basari_ind, ga)

    medyan_g: dict[Any, float | None] = {}
    sonlu_medyanlar: list[float] = []
    for ad in dict.fromkeys(ga.tolist()):
        sonlu = pla[(ga == ad) & np.isfinite(pla)]
        if sonlu.size > 0:
            med = float(np.median(sonlu))
            medyan_g[ad] = med
            sonlu_medyanlar.append(med)
        else:
            medyan_g[ad] = None

    medyan_ort = float(np.mean(sonlu_medyanlar)) if sonlu_medyanlar else None
    en_kotu_asim = float(max(asim_g.values())) if asim_g else float("nan")

    gruplar_ozet: dict[Any, dict[str, float | None]] = {}
    for ad in asim_g:
        gruplar_ozet[ad] = {
            "asim": asim_g[ad],
            "kullanilabilirlik": kull_g[ad],
            "yanlis_guven": yg_g[ad],
            "kosullu_yanlis_guven": _nan_none(kyg_g[ad]),
            "kabul_dogru": basari_g[ad],
            "medyan_pl": medyan_g[ad],
        }

    return {
        "asim": asim_ort,
        "kullanilabilirlik": kull_ort,
        "yanlis_guven": yg_ort,
        "kosullu_yanlis_guven": _nan_none(kyg_ort),
        "kabul_dogru": basari_ort,
        "cevapli_asim": _nan_none(cevapli_asim),
        "en_kotu_asim": en_kotu_asim,
        "medyan_pl": medyan_ort,
        "gruplar": gruplar_ozet,
    }


def dogru_esik(
    puan: np.ndarray,
    hata: np.ndarray,
    grup: np.ndarray,
    al: float,
    hedef: float,
) -> float:
    """Grup ortalamali yanlis guveni hedef altinda tutan en kucuk puan esigini bulur."""
    pa = np.asarray(puan, dtype=np.float64)
    ha = np.asarray(hata, dtype=np.float64)
    ga = np.asarray(grup)
    n = pa.size
    if n == 0 or hedef < 0.0:
        return float("inf")

    _, ters, sayim = np.unique(ga, return_inverse=True, return_counts=True)
    agirlik = 1.0 / (float(sayim.size) * sayim[ters].astype(np.float64))

    with np.errstate(invalid="ignore"):
        yanlis = (~np.isnan(ha)) & (ha > al) & (~np.isnan(pa))
    wf = np.where(yanlis, agirlik, 0.0)

    sonlu = np.isfinite(pa)
    if not np.any(sonlu):
        return float("inf")

    esikler = np.unique(pa[sonlu])
    idx = np.searchsorted(esikler, pa[sonlu])
    kutu_w = np.bincount(idx, weights=wf[sonlu], minlength=esikler.size)
    art_sonsuz_w = float(np.sum(wf[np.isposinf(pa)]))
    yg = np.cumsum(kutu_w[::-1])[::-1] + art_sonsuz_w

    uygun = np.flatnonzero(yg <= hedef + 1e-12)
    if uygun.size == 0:
        return float("inf")
    return float(esikler[uygun[0]])
