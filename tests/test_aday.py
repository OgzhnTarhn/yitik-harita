"""Aday arama, parca kesme, harita dizini ve kuzeye cevirme testleri."""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from yitik.aday import HaritaDizini, kuzeye_cevir, parca_kes, parca_merkezleri
from yitik.izgara import Raster
from yitik.kamera import Kamera, Poz, kare_uret


class _OrtalamaRenkTanimlayici:
    """Testler icin her goruntunun L2 normlu ortalama RGB rengini donduren sahte tanimlayici."""

    def tanimla(self, goruntuler: Sequence[np.ndarray]) -> np.ndarray:
        """Goruntulerin ortalama RGB vektorlerini L2 normlu float32 olarak dondurur."""
        if not goruntuler:
            return np.empty((0, 3), dtype=np.float32)
        vektorler = []
        for g in goruntuler:
            ort = g.astype(np.float32).mean(axis=(0, 1))
            norm = float(np.linalg.norm(ort))
            vektorler.append(ort / norm if norm > 1e-8 else np.zeros(3, dtype=np.float32))
        return np.asarray(vektorler, dtype=np.float32)


def _sentetik_raster(
    genislik_m: float = 400.0,
    yukseklik_m: float = 400.0,
    gsd: float = 0.5,
    x0: float = 500_000.0,
    y0: float = 4_500_000.0,
) -> Raster:
    """Bolgelere gore farkli renk tonlarina sahip sentetik raster olusturur."""
    w = int(round(genislik_m / gsd))
    h = int(round(yukseklik_m / gsd))
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)
    xx, yy = np.meshgrid(xs, ys)
    r = np.clip(40.0 + 180.0 * xx, 0, 255)
    g = np.clip(40.0 + 180.0 * yy, 0, 255)
    b = np.clip(220.0 - 150.0 * 0.5 * (xx + yy), 0, 255)
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    maske = np.ones((h, w), dtype=bool)
    return Raster(rgb=rgb, maske=maske, x0=x0, y0=y0, gsd=gsd, epsg=32636)


def test_parca_merkezleri_gecerlilik_esigi() -> None:
    """Yeterince gecerli pikseli olmayan parca merkezleri elenmelidir."""
    raster = _sentetik_raster(genislik_m=300.0, yukseklik_m=300.0, gsd=1.0)
    raster.maske[:, :150] = False

    merkezler = parca_merkezleri(raster, adim_m=50.0, parca_m=100.0)
    assert merkezler.ndim == 2
    assert merkezler.shape[1] == 2
    assert len(merkezler) > 0
    assert np.all(merkezler[:, 0] >= raster.x0 + 150.0)


def test_parca_kes_kose_koordinatlari_ve_yeniden_ornekleme() -> None:
    """parca_kes tam sol-ust koseyi dondurmeli ve belirgin bir kareyi dogru piksele tasimalidir."""
    raster = _sentetik_raster(genislik_m=200.0, yukseklik_m=200.0, gsd=0.5)
    raster.rgb[:] = 20

    kare_e = raster.x0 + 115.0
    kare_n = raster.y0 - 85.0
    cr = raster.piksel(np.array([kare_e, kare_n]))
    c0, r0 = int(round(float(cr[0]))), int(round(float(cr[1])))
    raster.rgb[r0 - 4 : r0 + 5, c0 - 4 : c0 + 5] = (250, 10, 10)

    merkez = (raster.x0 + 100.0, raster.y0 - 100.0)
    for gsd_cikti in (1.0, 0.25):
        parca, x0, y0 = parca_kes(raster, merkez, parca_m=80.0, gsd_cikti=gsd_cikti)
        beklenen_s = int(round(80.0 / gsd_cikti))
        assert parca.shape == (beklenen_s, beklenen_s, 3)
        assert parca.dtype == np.uint8
        assert math.isclose(x0, merkez[0] - 40.0, abs_tol=1e-6)
        assert math.isclose(y0, merkez[1] + 40.0, abs_tol=1e-6)

        kirmizi = (parca[:, :, 0] > 180) & (parca[:, :, 1] < 80)
        ys_k, xs_k = np.nonzero(kirmizi)
        assert len(xs_k) > 0
        e_bul = x0 + (float(np.mean(xs_k)) + 0.5) * gsd_cikti
        n_bul = y0 - (float(np.mean(ys_k)) + 0.5) * gsd_cikti
        assert abs(e_bul - kare_e) <= gsd_cikti
        assert abs(n_bul - kare_n) <= gsd_cikti


def test_harita_dizini_ara_ve_kaydet_yukle(tmp_path: Path) -> None:
    """HaritaDizini en benzer renkli bolgeyi bulmali, NMS uygulamali ve diskten yuklenebilmelidir."""
    raster = _sentetik_raster(genislik_m=400.0, yukseklik_m=400.0, gsd=1.0)
    tanimlayici = _OrtalamaRenkTanimlayici()
    dizin = HaritaDizini(raster, tanimlayici, parca_m=100.0, adim_m=50.0, gsd=1.0)

    hedef = np.array([raster.x0 + 300.0, raster.y0 - 100.0], dtype=np.float64)
    sorgu_parca, _, _ = parca_kes(raster, hedef, parca_m=100.0, gsd_cikti=1.0)
    sorgu_tanim = tanimlayici.tanimla([sorgu_parca])[0]

    sonuclar = dizin.ara(sorgu_tanim, hedef, yaricap_m=250.0, k=3, en_az_aralik_m=60.0)
    assert len(sonuclar) == 3
    assert np.hypot(*(sonuclar[0][0] - hedef)) <= 55.0
    for i in range(len(sonuclar)):
        for j in range(i + 1, len(sonuclar)):
            assert np.hypot(*(sonuclar[i][0] - sonuclar[j][0])) >= 60.0 - 1e-6

    yol = tmp_path / "dizin.npz"
    dizin.kaydet(yol)
    yuklenen = HaritaDizini.yukle(yol, raster, tanimlayici)
    sonuclar2 = yuklenen.ara(sorgu_tanim, hedef, yaricap_m=250.0, k=3, en_az_aralik_m=60.0)
    assert len(sonuclar2) == len(sonuclar)
    assert np.allclose(sonuclar2[0][0], sonuclar[0][0])
    assert math.isclose(sonuclar2[0][1], sonuclar[0][1], rel_tol=1e-5)


def test_kuzeye_cevir_geometri() -> None:
    """40 derece yaw ile uretilen karedeki renkli kare kuzeye cevrilince 1.5 px icinde dogru yere dusmelidir."""
    raster = _sentetik_raster(genislik_m=400.0, yukseklik_m=400.0, gsd=0.25)
    raster.rgb[:] = 30

    cam_e = raster.x0 + 200.0
    cam_n = raster.y0 - 200.0
    kare_de = 18.0
    kare_dn = 24.0
    kare_e = cam_e + kare_de
    kare_n = cam_n + kare_dn

    cr = raster.piksel(np.array([kare_e, kare_n]))
    c0, r0 = int(round(float(cr[0]))), int(round(float(cr[1])))
    raster.rgb[r0 - 8 : r0 + 9, c0 - 8 : c0 + 9] = (20, 240, 20)

    kamera = Kamera(genislik=640, yukseklik=480, yatay_fov=math.radians(60.0))
    yaw = math.radians(40.0)
    pitch = math.radians(4.0)
    roll = math.radians(-3.0)
    h = 120.0
    poz = Poz(e=cam_e, n=cam_n, h=h, yaw=yaw, pitch=pitch, roll=roll)

    kare, gecerli = kare_uret(raster.rgb, raster.maske, raster.x0, raster.y0, raster.gsd, kamera, poz)
    assert gecerli > 0.99

    gsd = 0.25
    kenar_m = 160.0
    parca, h_mat = kuzeye_cevir(kare, kamera, yaw=yaw, pitch=pitch, roll=roll, h=h, gsd=gsd, kenar_m=kenar_m)
    s = parca.shape[0]
    assert parca.shape == (int(round(kenar_m / gsd)), int(round(kenar_m / gsd)), 3)
    assert h_mat.shape == (3, 3)

    yesil = (parca[:, :, 1] > 180) & (parca[:, :, 0] < 80)
    ys_y, xs_y = np.nonzero(yesil)
    assert len(xs_y) > 0

    beklenen_col = (s - 1) / 2.0 + kare_de / gsd
    beklenen_row = (s - 1) / 2.0 - kare_dn / gsd
    hata_px = math.hypot(float(np.mean(xs_y)) - beklenen_col, float(np.mean(ys_y)) - beklenen_row)
    assert hata_px <= 1.5
