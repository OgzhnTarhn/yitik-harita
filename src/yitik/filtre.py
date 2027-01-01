"""Parcacik filtresi: odometri artimlarini cok hipotezli harita duzeltmeleriyle birlestirir."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import logsumexp

YON_ARALIGI = float(np.deg2rad(40.0))  # yanlis adayin yonu pusulanin cevresinde bu aralikta duzgun dagilir


@dataclass(frozen=True)
class Olcumler:
    """Aday konumlar (m,2), her adayin dogru olma olasiligi (m,) ve std (m,); artan kutle aykiridir.

    pusula_farki: her aday icin pusulanin yonu eksi goruntuden cozulen yon (rad); verilirse yon yanlisi da duzelir.
    """

    konumlar: np.ndarray
    olasiliklar: np.ndarray
    std_m: np.ndarray
    pusula_farki: np.ndarray | None = None


@dataclass(frozen=True)
class FiltreAyari:
    """Parcacik filtresi ayarlari."""

    parcacik: int = 1500
    olcek_std: float = 0.02
    yon_std: float = float(np.deg2rad(2.0))
    yon_yuruyus: float = float(np.deg2rad(0.5))
    adim_std_m: float = 0.5
    aykiri_yogunluk: float = 1.0 / (600.0 * 600.0)
    yumusatma: float = 1.0  # 1: her karenin kaniti tam sayilir; 0.5 denendi, varsayilan olmadi (ADR 0012)
    rastgele_oran: float = 0.0  # kurtarma payi; 0: kapali, kapali dongude gereksiz durusa yol acti (ADR 0012)
    pusula_std: float = float(np.deg2rad(3.0))  # yalniz pusula_farki verilirse; denendi, urune girmedi (ADR 0020)
    kurtarma_kaniti: float = 2.0  # filtreyi desteklemeyen art arda olcumlerin toplam olasiligi buna varinca kurtar


@dataclass(frozen=True)
class FiltreDurumu:
    """Filtre kestirimi: ortalama, belirsizlik, etkin ornek sayisi ve yogun mod."""

    e: float
    n: float
    std_m: float
    ess: float
    mod_e: float
    mod_n: float
    mod_kutle: float


class ParcacikFiltresi:
    """Her parcacigin kendi olcegi ve yon yanlisi olan parcacik filtresi."""

    def __init__(self, on_konum: np.ndarray, on_std_m: float, ayar: FiltreAyari | None = None, tohum: int = 0) -> None:
        """On konum ve std ile parcaciklari baslatir."""
        self.ayar = ayar or FiltreAyari()
        self._rng = np.random.default_rng(tohum)
        k = self.ayar.parcacik
        on = np.asarray(on_konum, dtype=np.float64).reshape(2)
        self.x = on + self._rng.normal(0.0, on_std_m, size=(k, 2))
        self.olcek = 1.0 + self._rng.normal(0.0, self.ayar.olcek_std, size=k)
        self.yon = self._rng.normal(0.0, self.ayar.yon_std, size=k)
        self.logw = np.full(k, -np.log(k))
        self._karsi_kanit = 0.0

    def ilerle(self, artim_en: np.ndarray, std_m: float = 0.0) -> None:
        """Odometri artimini (E,N) her parcacik icin kendi olcek ve yon yanlisiyla uygular.

        std_m: hareket kaynaginin bu adim icin bildirdigi belirsizlik; ayardaki adim gurultusunden buyukse o kullanilir.
        """
        a = np.asarray(artim_en, dtype=np.float64).reshape(2)
        k = self.x.shape[0]
        self.yon = self.yon + self._rng.normal(0.0, self.ayar.yon_yuruyus, size=k)
        c, s = np.cos(self.yon), np.sin(self.yon)
        de = self.olcek * (c * a[0] - s * a[1])
        dn = self.olcek * (s * a[0] + c * a[1])
        gurultu = self._rng.normal(0.0, max(self.ayar.adim_std_m, std_m), size=(k, 2))
        self.x = self.x + np.stack([de, dn], axis=1) + gurultu

    def _agirlik(self) -> np.ndarray:
        w = np.exp(self.logw - logsumexp(self.logw))
        return w / w.sum()

    def guncelle(self, olcumler: Olcumler | None) -> None:
        """Olcum karisimiyla agirliklari gunceller; gerekirse yeniden ornekler."""
        if olcumler is None or len(olcumler.olasiliklar) == 0:
            return
        z = np.asarray(olcumler.konumlar, dtype=np.float64).reshape(-1, 2)
        p = np.clip(np.asarray(olcumler.olasiliklar, dtype=np.float64), 0.0, 1.0)
        sd = np.maximum(np.asarray(olcumler.std_m, dtype=np.float64), 1e-3)
        aykiri = max(1.0 - float(p.sum()), 0.0)
        d2 = ((self.x[:, None, :] - z[None, :, :]) ** 2).sum(axis=2)
        log_n = -d2 / (2.0 * sd**2) - np.log(2.0 * np.pi * sd**2)
        terimler = np.log(np.maximum(p, 1e-300))[None, :] + log_n
        if olcumler.pusula_farki is not None:
            fark = np.asarray(olcumler.pusula_farki, dtype=np.float64).reshape(1, -1) - self.yon[:, None]
            fark = np.arctan2(np.sin(fark), np.cos(fark))
            # Yonun duzgun dagildigi aykiri duruma gore olabilirlik orani; konum terimiyle ayni birimde kalir
            sy = self.ayar.pusula_std
            terimler = terimler - fark**2 / (2.0 * sy**2) + np.log(YON_ARALIGI / (np.sqrt(2.0 * np.pi) * sy))
        ayk = np.full((self.x.shape[0], 1), np.log(max(aykiri * self.ayar.aykiri_yogunluk, 1e-300)))
        log_olas = logsumexp(np.concatenate([terimler, ayk], axis=1), axis=1)
        # Olcumun filtrenin durdugu yerden aciklanma olasiligi; dusukse olcum filtreye karsi kanit sayilir
        log_acik = logsumexp(self.logw[:, None] + terimler) - logsumexp(self.logw)
        destek = 1.0 / (1.0 + np.exp(np.clip(ayk[0, 0] - log_acik, -700.0, 700.0)))
        self._karsi_kanit = 0.0 if destek >= 0.5 else self._karsi_kanit + min(float(p.sum()), 1.0)
        self._agirlikla(self.ayar.yumusatma * log_olas)
        if self.ayar.rastgele_oran > 0.0 and self._karsi_kanit >= self.ayar.kurtarma_kaniti:
            self._rastgele_ekle(z, p, sd)

    def guncelle_harita(self, log_kanit: np.ndarray, x0: float, y0: float, hucre_m: float, disari: float) -> None:
        """Butun yerlerin kanitiyla agirliklari gunceller (ADR 0023).

        log_kanit[i, j]: aracin (x0 + j x hucre_m, y0 - i x hucre_m) yerinde olmasinin log olabilirlik orani; disari:
        izgaranin disinda kalan parcaciklarin aldigi deger. Aradaki yerler dort komsudan bulunur.
        """
        satir, sutun = (y0 - self.x[:, 1]) / hucre_m, (self.x[:, 0] - x0) / hucre_m
        R, C = log_kanit.shape
        ic = (satir >= 0) & (sutun >= 0) & (satir <= R - 1) & (sutun <= C - 1)
        i, j = np.minimum(satir[ic].astype(int), R - 2), np.minimum(sutun[ic].astype(int), C - 2)
        a, b = satir[ic] - i, sutun[ic] - j
        k = log_kanit
        deger = np.full(len(self.x), float(disari))
        deger[ic] = (1 - a) * ((1 - b) * k[i, j] + b * k[i, j + 1]) + a * ((1 - b) * k[i + 1, j] + b * k[i + 1, j + 1])
        self._agirlikla(deger)

    def _agirlikla(self, log_olas: np.ndarray) -> None:
        self.logw = self.logw + log_olas
        self.logw = self.logw - logsumexp(self.logw)
        w = self._agirlik()
        if 1.0 / float((w**2).sum()) < self.x.shape[0] / 2.0:
            self._yeniden_ornekle(w)

    def _yeniden_ornekle(self, w: np.ndarray) -> None:
        k = self.x.shape[0]
        konum = (self._rng.random() + np.arange(k)) / k
        idx = np.minimum(np.searchsorted(np.cumsum(w), konum), k - 1)
        ort = w @ self.x
        std = np.sqrt(np.maximum(w @ (self.x - ort) ** 2, 0.0))
        jit = np.maximum(0.1 * std * k ** (-0.25), 0.05)
        self.x = self.x[idx] + self._rng.normal(0.0, 1.0, size=(k, 2)) * jit
        self.olcek = self.olcek[idx] + self._rng.normal(0.0, 0.1 * self.ayar.olcek_std * k ** (-0.25), size=k)
        self.yon = self.yon[idx] + self._rng.normal(0.0, 0.1 * self.ayar.yon_std * k ** (-0.25), size=k)
        self.logw = np.full(k, -np.log(k))

    def _rastgele_ekle(self, z: np.ndarray, p: np.ndarray, sd: np.ndarray) -> None:
        k = self.x.shape[0]
        m = int(round(self.ayar.rastgele_oran * k))
        if m <= 0 or p.sum() <= 0.0:
            return
        j = self._rng.choice(len(p), size=m, p=p / p.sum())
        yeni = z[j] + self._rng.normal(0.0, 1.0, size=(m, 2)) * sd[j, None]
        sec = self._rng.choice(k, size=m, replace=False)
        self.x[sec] = yeni
        self.logw[sec] = -np.log(k)
        self.logw = self.logw - logsumexp(self.logw)

    def kestirim(self) -> FiltreDurumu:
        """Agirlikli ortalama, belirsizlik ve en yogun modu dondurur."""
        w = self._agirlik()
        ort = w @ self.x
        fark = self.x - ort
        kov = (fark * w[:, None]).T @ fark
        std = float(np.sqrt(max(np.linalg.eigvalsh(kov)[-1], 0.0)))
        ess = 1.0 / float((w**2).sum())
        hucre = np.floor(self.x / 5.0).astype(np.int64)
        _, ters = np.unique(hucre, axis=0, return_inverse=True)
        kutle = np.bincount(ters.ravel(), weights=w)
        en = int(np.argmax(kutle))
        merkez = (hucre[np.argmax(ters.ravel() == en)] + 0.5) * 5.0
        ic = ((self.x - merkez) ** 2).sum(axis=1) <= 15.0**2
        mk = float(w[ic].sum())
        mod = (w[ic] @ self.x[ic]) / mk if mk > 0 else merkez
        return FiltreDurumu(float(ort[0]), float(ort[1]), std, ess, float(mod[0]), float(mod[1]), mk)

    def kalan_yol(
        self, yon: float, std_siniri_m: float = 25.0, adim_m: float = 20.0, en_cok_m: float = 5000.0
    ) -> float:
        """Harita olmadan bu yonde duz gidilirse belirsizligin sinira varacagi yol (m); varmazsa en_cok_m.

        Parcaciklarin kopyasi ayri bir uretecle ilerletilir; filtrenin kendisi ve rastgele dizisi degismez.
        """
        rng, w = np.random.default_rng(0), self._agirlik()
        x, aci = self.x - w @ self.x, self.yon.copy()
        for i in range(round(en_cok_m / adim_m) + 1):
            x = x - w @ x
            if np.sqrt(np.linalg.eigvalsh((x * w[:, None]).T @ x)[-1]) > std_siniri_m:
                return max(0.0, (i - 1) * adim_m)
            aci = aci + rng.normal(0.0, self.ayar.yon_yuruyus, len(aci))
            boy = self.olcek * adim_m
            x = x + np.stack([boy * np.sin(yon - aci), boy * np.cos(yon - aci)], axis=1)
            x = x + rng.normal(0.0, self.ayar.adim_std_m, x.shape)
        return en_cok_m
