"""Tek kare konumlama ve ozellik cikarimi testleri."""

from __future__ import annotations

import math
from collections.abc import Sequence

import cv2
import numpy as np

from yitik.aday import HaritaDizini
from yitik.eslestir import SiftEslestirici
from yitik.izgara import Raster
from yitik.kamera import Kamera, Poz, kare_uret
from yitik.konumla import KareKonumlayici, KareSonucu, Olcum


class _OrtalamaRenkTanimlayici:
    """Testler icin L2 normlu ortalama renk vektoru ureten sahte tanimlayici."""

    def tanimla(self, goruntuler: Sequence[np.ndarray]) -> np.ndarray:
        """Her goruntunun L2 normlu ortalama RGB vektorunu dondurur."""
        if not goruntuler:
            return np.empty((0, 3), dtype=np.float32)
        sonuc = []
        for g in goruntuler:
            ort = g.astype(np.float32).mean(axis=(0, 1))
            norm = float(np.linalg.norm(ort))
            sonuc.append(ort / norm if norm > 1e-8 else np.zeros(3, dtype=np.float32))
        return np.asarray(sonuc, dtype=np.float32)


def _dokulu_harita(kenar_m: float = 600.0, gsd: float = 0.5, tohum: int = 123) -> Raster:
    """SIFT icin zengin cok olcekli sekiller ve bolgesel renk gradyani iceren 600x600 m raster uretir."""
    n = int(round(kenar_m / gsd))
    rng = np.random.default_rng(tohum)

    xs = np.linspace(0.0, 1.0, n, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, n, dtype=np.float32)
    xx, yy = np.meshgrid(xs, ys)
    taban = np.stack(
        [
            40.0 + 130.0 * xx,
            40.0 + 130.0 * yy,
            170.0 - 100.0 * 0.5 * (xx + yy),
        ],
        axis=-1,
    )
    gurultu = rng.normal(0.0, 22.0, size=(n, n, 3)).astype(np.float32)
    rgb = np.clip(taban + gurultu, 0, 255).astype(np.uint8)
    rgb = cv2.GaussianBlur(rgb, (3, 3), 0.7)

    for _ in range(1800):
        x = int(rng.integers(15, n - 15))
        y = int(rng.integers(15, n - 15))
        r = int(rng.integers(4, 16))
        baz = rgb[y, x].astype(np.int32)
        fark = rng.integers(-80, 81, size=3)
        renk = tuple(int(np.clip(b + f, 0, 255)) for b, f in zip(baz, fark, strict=True))
        if rng.random() < 0.5:
            cv2.circle(rgb, (x, y), r, renk, -1)
        else:
            cv2.rectangle(rgb, (x - r, y - r), (x + r, y + r), renk, -1)

    maske = np.ones((n, n), dtype=bool)
    return Raster(rgb=rgb, maske=maske, x0=500_000.0, y0=4_500_000.0, gsd=gsd, epsg=32636)


_BEKLENEN_ANAHTARLAR = {
    "ic",
    "ic_orani",
    "eslesme",
    "rms",
    "yayilim",
    "guven_ort",
    "aday_skoru",
    "aday_farki",
    "ikinci_ic",
    "ic_farki",
    "yaw_fark",
    "h_fark",
    "on_uzaklik",
    "kov_iz",
}


def test_konumla_bilinen_poz_ve_ilgisiz_kare() -> None:
    """Bilinen poz 2 m icinde konumlanmali, ilgisiz doku ise reddedilmelidir."""
    raster = _dokulu_harita(kenar_m=600.0, gsd=0.5, tohum=123)
    tanimlayici = _OrtalamaRenkTanimlayici()
    dizin = HaritaDizini(raster, tanimlayici, parca_m=130.0, adim_m=50.0, gsd=1.0)
    kamera = Kamera(genislik=640, yukseklik=480, yatay_fov=math.radians(60.0))
    konumlayici = KareKonumlayici(
        kamera=kamera,
        eslestirici=SiftEslestirici(),
        dizin=dizin,
        gsd=0.5,
        parca_m=220.0,
        k=5,
        yaricap_m=300.0,
        esik_m=3.0,
        en_az_ic=8,
    )

    gercek_e = raster.x0 + 340.0
    gercek_n = raster.y0 - 270.0
    gercek_h = 120.0
    gercek_yaw = math.radians(35.0)
    poz = Poz(e=gercek_e, n=gercek_n, h=gercek_h, yaw=gercek_yaw, pitch=0.03, roll=-0.02)

    kare, gecerli = kare_uret(raster.rgb, raster.maske, raster.x0, raster.y0, raster.gsd, kamera, poz)
    assert gecerli > 0.99

    olcum = Olcum(
        yaw=gercek_yaw + math.radians(5.0),
        pitch=poz.pitch,
        roll=poz.roll,
        h=gercek_h * 1.03,
        on_konum=np.array([gercek_e + 48.0, gercek_n - 36.0], dtype=np.float64),
    )

    sonuc = konumlayici.konumla(kare, olcum)
    assert isinstance(sonuc, KareSonucu)
    assert sonuc.en_iyi is not None
    assert sonuc.en_iyi.konum is not None
    hata_m = math.hypot(sonuc.en_iyi.konum.e - gercek_e, sonuc.en_iyi.konum.n - gercek_n)
    assert hata_m <= 2.0

    oz = sonuc.ozellikler()
    assert set(oz.keys()) == _BEKLENEN_ANAHTARLAR
    assert all(math.isfinite(v) for v in oz.values())

    rng = np.random.default_rng(999)
    ilgisiz = rng.integers(0, 256, size=(480, 640, 3), dtype=np.uint8)
    sonuc_ilgisiz = konumlayici.konumla(ilgisiz, olcum)
    assert sonuc_ilgisiz.en_iyi is None or (
        sonuc_ilgisiz.en_iyi.konum is not None and sonuc_ilgisiz.en_iyi.konum.ic_sayisi < 15
    )

    oz_ilgisiz = sonuc_ilgisiz.ozellikler()
    assert set(oz_ilgisiz.keys()) == _BEKLENEN_ANAHTARLAR
    assert all(math.isfinite(v) for v in oz_ilgisiz.values())


def test_ozellikler_bos_sonuc() -> None:
    """en_iyi None oldugunda ozellikler tum anahtarlari sonlu float olarak dondurmelidir."""
    olcum = Olcum(yaw=0.0, pitch=0.0, roll=0.0, h=100.0, on_konum=np.array([500_000.0, 4_500_000.0]))
    sonuc = KareSonucu(adaylar=(), olcum=olcum)
    assert sonuc.en_iyi is None
    assert sonuc.ikinci is None

    oz = sonuc.ozellikler()
    assert set(oz.keys()) == _BEKLENEN_ANAHTARLAR
    assert all(isinstance(v, float) and math.isfinite(v) for v in oz.values())
