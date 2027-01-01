"""Tek kare konumlama, aday degerlendirme ve guven modeli ozellik cikarimi."""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

from yitik.aday import HaritaDizini, kuzeye_cevir, parca_kes
from yitik.eslestir import Eslestirici
from yitik.genis_gorus import GenisParca
from yitik.kamera import Kamera
from yitik.konum import KonumSonucu, konum_coz


@dataclass(frozen=True)
class Olcum:
    """Olculmus yonelim acilari, irtifa ve (E, N) on konum tahmini."""

    yaw: float
    pitch: float
    roll: float
    h: float
    on_konum: np.ndarray


@dataclass(frozen=True)
class AdaySonucu:
    """Tek bir harita adayinin eslestirme ve 4-DOF konumlama sonucu."""

    merkez: np.ndarray
    aday_skoru: float
    konum: KonumSonucu | None
    eslesme_sayisi: int
    guven_ort: float


@dataclass(frozen=True)
class KareSonucu:
    """Bir kare icin tum aday sonuclari, en iyi secimler ve guven ozellikleri."""

    adaylar: tuple[AdaySonucu, ...]
    olcum: Olcum | None = None

    @property
    def en_iyi(self) -> AdaySonucu | None:
        """En yuksek ic nokta sayisina sahip konumlanmis adayi dondurur."""
        gecerli = [a for a in self.adaylar if a.konum is not None]
        if not gecerli:
            return None
        return max(gecerli, key=lambda a: (a.konum.ic_sayisi, -a.konum.rms_m))  # type: ignore[union-attr]

    @property
    def ikinci(self) -> AdaySonucu | None:
        """Konumu en_iyi konumundan 25 m'den daha uzak olan en iyi ikinci adayi dondurur."""
        birinci = self.en_iyi
        if birinci is None or birinci.konum is None:
            return None
        uzaklar = [
            a
            for a in self.adaylar
            if a.konum is not None and math.hypot(a.konum.e - birinci.konum.e, a.konum.n - birinci.konum.n) > 25.0
        ]
        if not uzaklar:
            return None
        return max(uzaklar, key=lambda a: (a.konum.ic_sayisi, -a.konum.rms_m))  # type: ignore[union-attr]

    def ozellikler(self) -> dict[str, float]:
        """Guven modeli icin sonlu float ozellikler sozlugunu dondurur."""
        birinci = self.en_iyi
        ikinci_aday = self.ikinci

        if birinci is None or birinci.konum is None:
            return {
                "ic": 0.0,
                "ic_orani": 0.0,
                "eslesme": 0.0,
                "rms": 0.0,
                "yayilim": 0.0,
                "guven_ort": 0.0,
                "aday_skoru": 0.0,
                "aday_farki": 0.0,
                "ikinci_ic": 0.0,
                "ic_farki": 0.0,
                "yaw_fark": 0.0,
                "h_fark": 0.0,
                "on_uzaklik": 0.0,
                "kov_iz": 0.0,
            }

        konum = birinci.konum
        ic = float(konum.ic_sayisi)
        ikinci_ic = float(ikinci_aday.konum.ic_sayisi) if (ikinci_aday and ikinci_aday.konum) else 0.0
        ic_farki = (ic - ikinci_ic) / max(ic, 1.0)

        diger_skorlar = [a.aday_skoru for a in self.adaylar if a is not birinci]
        aday_farki = float(birinci.aday_skoru - max(diger_skorlar)) if diger_skorlar else 0.0

        if self.olcum is not None:
            yaw_fark = abs(math.atan2(math.sin(konum.yaw - self.olcum.yaw), math.cos(konum.yaw - self.olcum.yaw)))
            h_fark = abs(konum.h - self.olcum.h) / max(abs(self.olcum.h), 1e-6)
            on_k = np.asarray(self.olcum.on_konum, dtype=np.float64).reshape(2)
            on_uzaklik = math.hypot(konum.e - float(on_k[0]), konum.n - float(on_k[1]))
        else:
            yaw_fark = 0.0
            h_fark = 0.0
            on_uzaklik = 0.0

        iz = float(np.trace(konum.kovaryans))
        kov_iz = math.sqrt(max(0.0, iz))

        return {
            "ic": ic,
            "ic_orani": float(konum.ic_orani),
            "eslesme": float(birinci.eslesme_sayisi),
            "rms": float(konum.rms_m),
            "yayilim": float(konum.yayilim),
            "guven_ort": float(birinci.guven_ort),
            "aday_skoru": float(birinci.aday_skoru),
            "aday_farki": aday_farki,
            "ikinci_ic": ikinci_ic,
            "ic_farki": ic_farki,
            "yaw_fark": yaw_fark,
            "h_fark": h_fark,
            "on_uzaklik": on_uzaklik,
            "kov_iz": kov_iz,
        }


@dataclass(frozen=True)
class KareHazirligi:
    """Karenin haritadan bagimsiz kismi: arama tanimi, noktalari ve kuzeye cevrilmis parcadan kareye donusum."""

    tanim: np.ndarray
    ozellik: Any
    h_ters: np.ndarray


class KareKonumlayici:
    """Kuzeye cevirme, aday arama, ozellik eslestirme ve 4-DOF konum cozumu boru hatti."""

    def __init__(
        self,
        kamera: Kamera,
        eslestirici: Eslestirici,
        dizin: HaritaDizini,
        gsd: float = 0.25,
        parca_m: float = 220.0,
        k: int = 5,
        yaricap_m: float = 300.0,
        esik_m: float = 3.0,
        en_az_ic: int = 8,
        genis: GenisParca | None = None,
    ) -> None:
        """Konumlayici parametrelerini ve 256 kapasiteli LRU harita ozellik onbellegini kurar.

        genis: aramada tek kare yerine son karelerin yan yana dizilmis hali kullanilir (ADR 0023).
        """
        self.genis = genis
        self.kamera = kamera
        self.eslestirici = eslestirici
        self.dizin = dizin
        self.gsd = float(gsd)
        self.parca_m = float(parca_m)
        self.k = int(k)
        self.yaricap_m = float(yaricap_m)
        self.esik_m = float(esik_m)
        self.en_az_ic = int(en_az_ic)
        self._onbellek: OrderedDict[tuple[float, float], tuple[Any, float, float]] = OrderedDict()
        self._onbellek_kapasite = 256

    def _harita_ozelligi(self, merkez: np.ndarray) -> tuple[Any, float, float]:
        """Merkez icin harita parca ozelligini ve (x0, y0) kosesini LRU onbellekten getirir."""
        anahtar = (round(float(merkez[0]), 3), round(float(merkez[1]), 3))
        mevcut = self._onbellek.get(anahtar)
        if mevcut is not None:
            self._onbellek.move_to_end(anahtar)
            return mevcut

        parca_rgb, x0, y0 = parca_kes(self.dizin.raster, merkez, self.parca_m, self.gsd)
        oz = self.eslestirici.ozellik(parca_rgb)
        deger = (oz, x0, y0)
        self._onbellek[anahtar] = deger
        if len(self._onbellek) > self._onbellek_kapasite:
            self._onbellek.popitem(last=False)
        return deger

    def _tanim_parcasi(self, kare: np.ndarray, kuzey_parca: np.ndarray, olcum: Olcum, kenar_m: float) -> np.ndarray:
        """Aday arama icin merkezdeki dizin.parca_m alanini dizin.gsd cozunurlugunde hazirlar."""
        hedef_boyut = max(1, int(round(self.dizin.parca_m / self.dizin.gsd)))
        if self.dizin.parca_m <= kenar_m + 1e-6:
            s = kuzey_parca.shape[0]
            kirp_px = min(s, max(1, int(round(self.dizin.parca_m / self.gsd))))
            bas = (s - kirp_px) // 2
            merkez_parca = kuzey_parca[bas : bas + kirp_px, bas : bas + kirp_px]
            if kirp_px == hedef_boyut:
                return merkez_parca
            interp = cv2.INTER_AREA if hedef_boyut < kirp_px else cv2.INTER_LINEAR
            return cv2.resize(merkez_parca, (hedef_boyut, hedef_boyut), interpolation=interp)

        parca, _ = kuzeye_cevir(
            kare,
            self.kamera,
            yaw=olcum.yaw,
            pitch=olcum.pitch,
            roll=olcum.roll,
            h=olcum.h,
            gsd=self.dizin.gsd,
            kenar_m=self.dizin.parca_m,
        )
        return parca

    def hazirla(self, kare: np.ndarray, olcum: Olcum, artim: np.ndarray | None = None) -> KareHazirligi:
        """Karenin arama tanimini ve noktalarini cikarir; harita aramasindan bagimsizdir, yeniden kullanilabilir.

        artim: onceki kareden bu yana olculen (dogu, kuzey) yol; yalniz genis goruste gerekir.
        """
        kenar_m = 160.0
        kuzey_parca, h_mat = kuzeye_cevir(
            kare,
            self.kamera,
            yaw=olcum.yaw,
            pitch=olcum.pitch,
            roll=olcum.roll,
            h=olcum.h,
            gsd=self.gsd,
            kenar_m=kenar_m,
        )
        tanim_parca = self._tanim_parcasi(kare, kuzey_parca, olcum, kenar_m)
        if self.genis is not None:
            tanim_parca = self.genis.ekle(tanim_parca, artim)
        return KareHazirligi(
            tanim=self.dizin.tanimlayici.tanimla([tanim_parca])[0],
            ozellik=self.eslestirici.ozellik(kuzey_parca),
            h_ters=np.linalg.inv(h_mat),
        )

    def konumla(self, kare: np.ndarray, olcum: Olcum, artim: np.ndarray | None = None) -> KareSonucu:
        """Tek bir kamera karesini harita dizini uzerinde aday arayip konumlar."""
        hazir = self.hazirla(kare, olcum, artim)
        adaylar = self.dizin.ara(hazir.tanim, olcum.on_konum, self.yaricap_m, self.k)
        return KareSonucu(
            adaylar=tuple(self.adayi_coz(hazir, olcum, merkez, skor) for merkez, skor, _ in adaylar), olcum=olcum
        )

    def adayi_coz(self, hazir: KareHazirligi, olcum: Olcum, merkez: np.ndarray, aday_skoru: float) -> AdaySonucu:
        """Kareyi tek bir harita adayiyla eslestirip konumunu cozer."""
        bos = AdaySonucu(merkez=merkez, aday_skoru=float(aday_skoru), konum=None, eslesme_sayisi=0, guven_ort=0.0)
        oz_harita, x0, y0 = self._harita_ozelligi(merkez)
        eslesme = self.eslestirici.esle(hazir.ozellik, oz_harita)
        if len(eslesme.uv_a) == 0:
            return bos

        uv_p = eslesme.uv_a.astype(np.float64)
        hom = np.column_stack([uv_p, np.ones(len(uv_p), dtype=np.float64)])
        proj = hom @ hazir.h_ters.T
        gecerli_w = np.abs(proj[:, 2]) > 1e-9
        u_kare = np.divide(proj[:, 0], proj[:, 2], out=np.full(len(uv_p), -1.0), where=gecerli_w)
        v_kare = np.divide(proj[:, 1], proj[:, 2], out=np.full(len(uv_p), -1.0), where=gecerli_w)
        iceride = (
            gecerli_w
            & (u_kare >= 0.0)
            & (u_kare < float(self.kamera.genislik))
            & (v_kare >= 0.0)
            & (v_kare < float(self.kamera.yukseklik))
        )
        if not np.any(iceride):
            return bos

        uv_kare = np.column_stack([u_kare[iceride], v_kare[iceride]])
        uv_h = eslesme.uv_b[iceride].astype(np.float64)
        konum = konum_coz(
            self.kamera,
            uv_kare,
            np.column_stack([x0 + (uv_h[:, 0] + 0.5) * self.gsd, y0 - (uv_h[:, 1] + 0.5) * self.gsd]),
            pitch=olcum.pitch,
            roll=olcum.roll,
            h_olcum=olcum.h,
            yaw_olcum=olcum.yaw,
            esik_m=self.esik_m,
            en_az_ic=self.en_az_ic,
        )
        guven_ort = 0.0
        if konum is not None and np.any(konum.ic_maske):
            guven_ort = float(np.mean(eslesme.guven[iceride][konum.ic_maske]))
        return AdaySonucu(merkez, float(aday_skoru), konum, int(len(uv_kare)), guven_ort)
