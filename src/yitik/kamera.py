"""Igne deligi kamera modeli, yer izdusumu, sanal kare uretimi ve goruntu bozma."""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np


def _egim_donusumu(pitch: float, roll: float) -> np.ndarray:
    """Kamera cercevesinden yatay cerceveye Rx(pitch) @ Ry(roll) donusum matrisini dondurur."""
    cp = math.cos(pitch)
    sp = math.sin(pitch)
    cr = math.cos(roll)
    sr = math.sin(roll)
    rx = np.array([[1.0, 0.0, 0.0], [0.0, cp, -sp], [0.0, sp, cp]], dtype=np.float64)
    ry = np.array([[cr, 0.0, sr], [0.0, 1.0, 0.0], [-sr, 0.0, cr]], dtype=np.float64)
    return rx @ ry


@dataclass(frozen=True)
class Kamera:
    """Igne deligi kamera parametreleri ve birim yukseklik yer projeksiyonu."""

    genislik: int
    yukseklik: int
    yatay_fov: float

    @property
    def f(self) -> float:
        """Piksel cinsinden odak uzakligini dondurur."""
        return self.genislik / (2.0 * math.tan(self.yatay_fov / 2.0))

    @property
    def K(self) -> np.ndarray:
        """3x3 kamera ic parametre matrisini float64 olarak dondurur."""
        odak = self.f
        cx = (self.genislik - 1) / 2.0
        cy = (self.yukseklik - 1) / 2.0
        return np.array([[odak, 0.0, cx], [0.0, odak, cy], [0.0, 0.0, 1.0]], dtype=np.float64)

    def birim_yer(self, uv: np.ndarray, pitch: float = 0.0, roll: float = 0.0) -> np.ndarray:
        """Goruntu piksellerini (u, v) birim yukseklik yer ofsetlerine (r, g) donusturur."""
        noktalar = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
        if len(noktalar) == 0:
            return np.empty((0, 2), dtype=np.float64)

        odak = self.f
        cx = (self.genislik - 1) / 2.0
        cy = (self.yukseklik - 1) / 2.0
        d_c = np.column_stack(
            [
                (noktalar[:, 0] - cx) / odak,
                (noktalar[:, 1] - cy) / odak,
                np.ones(len(noktalar), dtype=np.float64),
            ]
        )
        r_mat = _egim_donusumu(pitch, roll)
        d_l = d_c @ r_mat.T
        return np.column_stack([d_l[:, 0] / d_l[:, 2], -d_l[:, 1] / d_l[:, 2]])


@dataclass(frozen=True)
class Poz:
    """UTM konum, irtifa ve radyan cinsinden yonelim acilarini tutan kamera pozu."""

    e: float
    n: float
    h: float
    yaw: float
    pitch: float = 0.0
    roll: float = 0.0


def yere_izdusur(kamera: Kamera, poz: Poz, uv: np.ndarray) -> np.ndarray:
    """Goruntu piksellerini (u, v) duz yerdeki UTM koordinatlarina (E, N) izdusurur."""
    rg = kamera.birim_yer(uv, poz.pitch, poz.roll)
    if len(rg) == 0:
        return np.empty((0, 2), dtype=np.float64)

    r = rg[:, 0]
    g = rg[:, 1]
    s = math.sin(poz.yaw)
    c = math.cos(poz.yaw)
    e = poz.e + poz.h * (g * s + r * c)
    n = poz.n + poz.h * (g * c - r * s)
    return np.column_stack([e, n])


def goruntuye_izdusur(kamera: Kamera, poz: Poz, en: np.ndarray) -> np.ndarray:
    """Duz yerdeki UTM koordinatlarini (E, N) goruntu piksellerine (u, v) izdusurur."""
    noktalar = np.asarray(en, dtype=np.float64).reshape(-1, 2)
    if len(noktalar) == 0:
        return np.empty((0, 2), dtype=np.float64)

    de = noktalar[:, 0] - poz.e
    dn = noktalar[:, 1] - poz.n
    s = math.sin(poz.yaw)
    c = math.cos(poz.yaw)
    r = (de * c - dn * s) / poz.h
    g = (de * s + dn * c) / poz.h

    d_l = np.column_stack([r, -g, np.ones(len(noktalar), dtype=np.float64)])
    r_mat = _egim_donusumu(poz.pitch, poz.roll)
    d_c = d_l @ r_mat

    odak = kamera.f
    cx = (kamera.genislik - 1) / 2.0
    cy = (kamera.yukseklik - 1) / 2.0
    u = odak * (d_c[:, 0] / d_c[:, 2]) + cx
    v = odak * (d_c[:, 1] / d_c[:, 2]) + cy
    return np.column_stack([u, v])


def yer_homografisi(kamera: Kamera, poz: Poz) -> np.ndarray:
    """Goreli yer koordinatlarini (E-poz.e, N-poz.n, 1) goruntu piksellerine (u, v, w) esleyen 3x3 H doner."""
    s = math.sin(poz.yaw)
    c = math.cos(poz.yaw)
    inv_h = 1.0 / poz.h
    yer_yatay = np.array(
        [
            [c * inv_h, -s * inv_h, 0.0],
            [-s * inv_h, -c * inv_h, 0.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    r_mat = _egim_donusumu(poz.pitch, poz.roll)
    h_mat = kamera.K @ r_mat.T @ yer_yatay
    if abs(h_mat[2, 2]) > 1e-12:
        h_mat = h_mat / h_mat[2, 2]
    return h_mat


def kare_uret(
    rgb: np.ndarray,
    maske: np.ndarray,
    x0: float,
    y0: float,
    gsd: float,
    kamera: Kamera,
    poz: Poz,
) -> tuple[np.ndarray, float]:
    """Ortomozaikten sanal kamera karesi uretir ve gecerli piksel oranini dondurur."""
    raster_h, raster_w = rgb.shape[:2]
    w, h = kamera.genislik, kamera.yukseklik

    koseler_uv = np.array(
        [[-0.5, -0.5], [w - 0.5, -0.5], [w - 0.5, h - 0.5], [-0.5, h - 0.5]],
        dtype=np.float64,
    )
    koseler_en = yere_izdusur(kamera, poz, koseler_uv)
    cols = (koseler_en[:, 0] - x0) / gsd - 0.5
    rows = (y0 - koseler_en[:, 1]) / gsd - 0.5

    pay = 4
    col0 = max(0, int(math.floor(float(np.min(cols)))) - pay)
    col1 = min(raster_w, int(math.ceil(float(np.max(cols)))) + pay + 1)
    row0 = max(0, int(math.floor(float(np.min(rows)))) - pay)
    row1 = min(raster_h, int(math.ceil(float(np.max(rows)))) + pay + 1)

    if col0 >= col1 or row0 >= row1:
        return np.zeros((h, w, 3), dtype=np.uint8), 0.0

    kirpik_rgb = np.ascontiguousarray(rgb[row0:row1, col0:col1])
    kirpik_maske = (maske[row0:row1, col0:col1] > 0).astype(np.uint8) * 255

    kirpik_h, kirpik_w = kirpik_rgb.shape[:2]
    kirpik_x0 = x0 + col0 * gsd
    kirpik_y0 = y0 - row0 * gsd

    kare_gsd = poz.h / kamera.f
    oran = kare_gsd / gsd
    if oran > 1.5:
        yeni_w = max(1, int(round(kirpik_w / oran)))
        yeni_h = max(1, int(round(kirpik_h / oran)))
        if yeni_w < kirpik_w or yeni_h < kirpik_h:
            kirpik_rgb = cv2.resize(kirpik_rgb, (yeni_w, yeni_h), interpolation=cv2.INTER_AREA)
            kirpik_maske = cv2.resize(kirpik_maske, (yeni_w, yeni_h), interpolation=cv2.INTER_AREA)
        gsd_x = kirpik_w * gsd / kirpik_rgb.shape[1]
        gsd_y = kirpik_h * gsd / kirpik_rgb.shape[0]
    else:
        gsd_x = gsd
        gsd_y = gsd

    piksel_yer = np.array(
        [
            [gsd_x, 0.0, kirpik_x0 - poz.e + 0.5 * gsd_x],
            [0.0, -gsd_y, kirpik_y0 - poz.n - 0.5 * gsd_y],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    h_piksel = yer_homografisi(kamera, poz) @ piksel_yer

    kare = cv2.warpPerspective(
        kirpik_rgb,
        h_piksel,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0),
    )
    maske_kare = cv2.warpPerspective(
        kirpik_maske,
        h_piksel,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    gecerli_oran = float(np.mean(maske_kare >= 128))
    return kare.astype(np.uint8, copy=False), gecerli_oran


def boz(
    kare: np.ndarray,
    rng: np.random.Generator,
    bulaniklik_px: float,
    parlaklik: float,
    kontrast: float,
    jpeg: int,
) -> np.ndarray:
    """Kareye yonlu hareket bulanikligi, parlaklik/kontrast degisimi ve JPEG sikistirma uygular."""
    cikti = kare.astype(np.float32)

    aci = float(rng.uniform(0.0, math.pi))
    if bulaniklik_px > 1.0:
        boyut = max(3, int(math.ceil(bulaniklik_px)) | 1)
        merkez = boyut // 2
        ornek_sayisi = max(3, int(math.ceil(bulaniklik_px * 4.0)))
        t = np.linspace(-bulaniklik_px / 2.0, bulaniklik_px / 2.0, ornek_sayisi)
        xs = merkez + t * math.cos(aci)
        ys = merkez + t * math.sin(aci)

        cekirdek = np.zeros((boyut, boyut), dtype=np.float32)
        for x, y in zip(xs, ys, strict=True):
            ix = int(math.floor(x))
            iy = int(math.floor(y))
            fx = x - ix
            fy = y - iy
            for dx, wx in ((0, 1.0 - fx), (1, fx)):
                for dy, wy in ((0, 1.0 - fy), (1, fy)):
                    px = ix + dx
                    py = iy + dy
                    if 0 <= px < boyut and 0 <= py < boyut:
                        cekirdek[py, px] += float(wx * wy)
        toplam = float(cekirdek.sum())
        if toplam > 0.0:
            cekirdek /= toplam
            cikti = cv2.filter2D(cikti, -1, cekirdek, borderType=cv2.BORDER_REFLECT_101)

    cikti = (cikti - 128.0) * float(kontrast) + 128.0 + float(parlaklik)
    sonuc = np.clip(np.rint(cikti), 0, 255).astype(np.uint8)

    kalite = int(np.clip(jpeg, 1, 100))
    if sonuc.ndim == 3 and sonuc.shape[2] == 3:
        bgr = cv2.cvtColor(sonuc, cv2.COLOR_RGB2BGR)
        ok, tampon = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, kalite])
        if ok:
            cozulen = cv2.imdecode(tampon, cv2.IMREAD_COLOR)
            if cozulen is not None:
                sonuc = cv2.cvtColor(cozulen, cv2.COLOR_BGR2RGB)
    else:
        ok, tampon = cv2.imencode(".jpg", sonuc, [cv2.IMWRITE_JPEG_QUALITY, kalite])
        if ok:
            cozulen = cv2.imdecode(tampon, cv2.IMREAD_GRAYSCALE)
            if cozulen is not None:
                sonuc = cozulen

    return sonuc.astype(np.uint8, copy=False)
