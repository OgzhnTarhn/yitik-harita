"""Harita uzerinde aday arama, parca kesme, DINOv2 tanimlayici ve kuzeye cevirme."""

from __future__ import annotations

import contextlib
import math
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from yitik.izgara import Raster
from yitik.kamera import Kamera, Poz, yer_homografisi


def _torch_home_ayarla() -> None:
    """TORCH_HOME degiskenini proje icindeki model klasorune varsayilan olarak ayarlar."""
    proje_koku = Path(__file__).resolve().parents[2]
    os.environ.setdefault("TORCH_HOME", str(proje_koku / "veri" / "modeller"))


def _l2_normla(vektorler: np.ndarray) -> np.ndarray:
    """Satir vektorlerini sifir bolme guvenligiyle L2 normalize eder."""
    dizi = np.asarray(vektorler, dtype=np.float32)
    normlar = np.linalg.norm(dizi, axis=-1, keepdims=True)
    return np.where(normlar > 1e-12, dizi / np.maximum(normlar, 1e-12), 0.0).astype(np.float32, copy=False)


def parca_merkezleri(raster: Raster, adim_m: float, parca_m: float) -> np.ndarray:
    """Kare kirpiminin en az %80'i gecerli olan (E, N) izgara merkezlerini dondurur."""
    xmin, ymin, xmax, ymax = raster.sinir
    yari = parca_m / 2.0
    if xmax - xmin < parca_m - 1e-9 or ymax - ymin < parca_m - 1e-9:
        return np.empty((0, 2), dtype=np.float64)

    h, w = raster.maske.shape[:2]
    integral = cv2.integral(raster.maske.astype(np.uint8))
    beklenen_alan = (parca_m / raster.gsd) ** 2

    e_degerleri = np.arange(xmin + yari, xmax - yari + 1e-9, adim_m, dtype=np.float64)
    n_degerleri = np.arange(ymax - yari, ymin + yari - 1e-9, -adim_m, dtype=np.float64)

    merkezler: list[tuple[float, float]] = []
    for n in n_degerleri:
        r0 = max(0, min(h, int(math.floor((raster.y0 - (n + yari)) / raster.gsd))))
        r1 = max(r0, min(h, int(math.ceil((raster.y0 - (n - yari)) / raster.gsd))))
        for e in e_degerleri:
            c0 = max(0, min(w, int(math.floor((e - yari - raster.x0) / raster.gsd))))
            c1 = max(c0, min(w, int(math.ceil((e + yari - raster.x0) / raster.gsd))))
            gecerli_sayisi = int(integral[r1, c1] - integral[r0, c1] - integral[r1, c0] + integral[r0, c0])
            if gecerli_sayisi >= 0.80 * beklenen_alan:
                merkezler.append((float(e), float(n)))

    if not merkezler:
        return np.empty((0, 2), dtype=np.float64)
    return np.asarray(merkezler, dtype=np.float64)


def parca_kes(
    raster: Raster,
    merkez: tuple[float, float] | np.ndarray,
    parca_m: float,
    gsd_cikti: float,
) -> tuple[np.ndarray, float, float]:
    """Kuzey-yukari kare parcayi gsd_cikti cozunurlugunde keser ve tam (x0, y0) kosesini dondurur."""
    s = max(1, int(round(parca_m / gsd_cikti)))
    kenar_gercek = s * gsd_cikti
    ce = float(merkez[0])
    cn = float(merkez[1])
    x0 = ce - kenar_gercek / 2.0
    y0 = cn + kenar_gercek / 2.0

    h, w = raster.rgb.shape[:2]
    pay = max(2, int(math.ceil(gsd_cikti / raster.gsd)) + 1)
    c0 = max(0, min(w, int(math.floor((x0 - raster.x0) / raster.gsd)) - pay))
    c1 = max(c0, min(w, int(math.ceil((x0 + kenar_gercek - raster.x0) / raster.gsd)) + pay))
    r0 = max(0, min(h, int(math.floor((raster.y0 - y0) / raster.gsd)) - pay))
    r1 = max(r0, min(h, int(math.ceil((raster.y0 - (y0 - kenar_gercek)) / raster.gsd)) + pay))

    if c0 >= c1 or r0 >= r1:
        return np.zeros((s, s, 3), dtype=np.uint8), x0, y0

    alt_rgb = raster.rgb[r0:r1, c0:c1].copy()
    alt_maske = raster.maske[r0:r1, c0:c1]
    alt_rgb[~alt_maske] = 0

    alt_h, alt_w = alt_rgb.shape[:2]
    alt_x0 = raster.x0 + c0 * raster.gsd
    alt_y0 = raster.y0 - r0 * raster.gsd

    oran = gsd_cikti / raster.gsd
    if oran > 1.0:
        yeni_w = max(1, int(round(alt_w / oran)))
        yeni_h = max(1, int(round(alt_h / oran)))
        if yeni_w < alt_w or yeni_h < alt_h:
            alt_rgb = cv2.resize(alt_rgb, (yeni_w, yeni_h), interpolation=cv2.INTER_AREA)
        gsd_x = alt_w * raster.gsd / alt_rgb.shape[1]
        gsd_y = alt_h * raster.gsd / alt_rgb.shape[0]
    else:
        gsd_x = raster.gsd
        gsd_y = raster.gsd

    sx = gsd_cikti / gsd_x
    sy = gsd_cikti / gsd_y
    tx = (x0 + 0.5 * gsd_cikti - alt_x0) / gsd_x - 0.5
    ty = (alt_y0 - (y0 - 0.5 * gsd_cikti)) / gsd_y - 0.5
    m_ters = np.array([[sx, 0.0, tx], [0.0, sy, ty]], dtype=np.float64)

    parca = cv2.warpAffine(
        alt_rgb,
        m_ters,
        (s, s),
        flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0),
    )
    return parca.astype(np.uint8, copy=False), x0, y0


class DinoTanimlayici:
    """DINOv2 ViT-S/14 sinif belirteci ve GeM (p=3) birlestirmeli global goruntu tanimlayicisi."""

    def __init__(self, yigin_boyutu: int = 64) -> None:
        """DINOv2 vits14 modelini yukler ve ImageNet normalizasyon sabitlerini hazirlar."""
        _torch_home_ayarla()
        import torch
        import torch.nn.functional as f_nn

        self._torch = torch
        self._f_nn = f_nn
        self._yigin = int(yigin_boyutu)
        self._aygit = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        # skip_validation: torch.hub'in jetonsuz GitHub sorgusundaki KeyError hatasini onler
        model = torch.hub.load("facebookresearch/dinov2", "dinov2_vits14", trust_repo=True, skip_validation=True)
        self._model = model.eval().to(self._aygit)
        self._ort = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 1, 3)
        self._std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 1, 3)

    def tanimla(self, goruntuler: Sequence[np.ndarray]) -> np.ndarray:
        """RGB goruntu listesi icin (n, d) L2 normlu float32 tanimlayici matrisi uretir."""
        if not goruntuler:
            return np.empty((0, 768), dtype=np.float32)

        torch = self._torch
        f_nn = self._f_nn
        otocast = (
            torch.autocast("cuda", dtype=torch.float16) if self._aygit.type == "cuda" else contextlib.nullcontext()
        )
        cikti_parcalari: list[np.ndarray] = []

        for bas in range(0, len(goruntuler), self._yigin):
            grup = goruntuler[bas : bas + self._yigin]
            hazir = []
            for g in grup:
                kucuk = cv2.resize(g, (224, 224), interpolation=cv2.INTER_AREA)
                norm = (kucuk.astype(np.float32) / 255.0 - self._ort) / self._std
                hazir.append(np.transpose(norm, (2, 0, 1)))
            yigin_t = torch.from_numpy(np.stack(hazir, axis=0)).to(self._aygit)

            with torch.inference_mode(), otocast:
                oz = self._model.forward_features(yigin_t)
                cls_tok = oz["x_norm_clstoken"].float()
                yama_tok = oz["x_norm_patchtokens"].float()
                gem = yama_tok.clamp(min=1e-6).pow(3.0).mean(dim=1).pow(1.0 / 3.0)
                bilesik = f_nn.normalize(torch.cat([cls_tok, gem], dim=1), p=2, dim=1)
            cikti_parcalari.append(bilesik.detach().cpu().numpy().astype(np.float32))

        return np.concatenate(cikti_parcalari, axis=0)


class HaritaDizini:
    """Harita parca merkezleri ve tanimlayicilari uzerinde yaricap ve NMS destekli arama dizini."""

    def __init__(
        self,
        raster: Raster,
        tanimlayici: Any,
        parca_m: float = 130.0,
        adim_m: float = 50.0,
        gsd: float = 0.6,
        _merkezler: np.ndarray | None = None,
        _tanimlar: np.ndarray | None = None,
    ) -> None:
        """Harita parcalarini olusturup tanimlar veya yuklenen verilerden dizini kurar."""
        self.raster = raster
        self.tanimlayici = tanimlayici
        self.parca_m = float(parca_m)
        self.adim_m = float(adim_m)
        self.gsd = float(gsd)

        if _merkezler is not None and _tanimlar is not None:
            self.merkezler = np.asarray(_merkezler, dtype=np.float64).reshape(-1, 2)
            self.tanimlar = _l2_normla(_tanimlar)
        else:
            self.merkezler = parca_merkezleri(raster, self.adim_m, self.parca_m)
            if len(self.merkezler) == 0:
                self.tanimlar = np.empty((0, 0), dtype=np.float32)
            else:
                parcalar = [parca_kes(raster, m, self.parca_m, self.gsd)[0] for m in self.merkezler]
                self.tanimlar = _l2_normla(tanimlayici.tanimla(parcalar))

    def en_iyi_skorlar(
        self,
        tanim: np.ndarray,
        merkez_en: tuple[float, float] | np.ndarray,
        yaricap_m: float,
        disla: np.ndarray | None = None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Yaricap icindeki aday merkezleri ve azalan siradaki benzerlik skorlari; disla: aranmayacak merkezler."""
        if len(self.merkezler) == 0:
            return np.empty((0, 2), dtype=np.float64), np.empty((0,), dtype=np.float32)

        m_sorgu = np.asarray(merkez_en, dtype=np.float64).reshape(2)
        uzakliklar = np.hypot(self.merkezler[:, 0] - m_sorgu[0], self.merkezler[:, 1] - m_sorgu[1])
        uygun = uzakliklar <= float(yaricap_m)
        ic_idx = np.flatnonzero(uygun if disla is None else uygun & ~disla)
        if len(ic_idx) == 0:
            return np.empty((0, 2), dtype=np.float64), np.empty((0,), dtype=np.float32)

        sorgu = _l2_normla(np.asarray(tanim, dtype=np.float32).reshape(-1))
        skorlar = (self.tanimlar[ic_idx] @ sorgu).astype(np.float32, copy=False)
        sirali = np.argsort(-skorlar)
        return self.merkezler[ic_idx[sirali]], skorlar[sirali]

    def ara(
        self,
        tanim: np.ndarray,
        merkez_en: tuple[float, float] | np.ndarray,
        yaricap_m: float,
        k: int,
        en_az_aralik_m: float = 60.0,
        disla: np.ndarray | None = None,
    ) -> list[tuple[np.ndarray, float, int]]:
        """Yaricap icinde uzaklik tabanli acgozlu NMS ile en iyi k adayi (merkez, skor, sira) doner."""
        if k <= 0:
            return []
        aday_merkezler, skorlar = self.en_iyi_skorlar(tanim, merkez_en, yaricap_m, disla)
        if len(aday_merkezler) == 0:
            return []

        secilenler: list[tuple[np.ndarray, float, int]] = []
        aralik2 = float(en_az_aralik_m) ** 2
        for merkez, skor in zip(aday_merkezler, skorlar, strict=True):
            if any((merkez[0] - s_m[0]) ** 2 + (merkez[1] - s_m[1]) ** 2 < aralik2 for s_m, _, _ in secilenler):
                continue
            secilenler.append((merkez.copy(), float(skor), len(secilenler)))
            if len(secilenler) >= k:
                break
        return secilenler

    def kaydet(self, yol: str | Path) -> None:
        """Dizin merkezlerini, tanimlayicilarini ve parametrelerini npz dosyasina kaydeder."""
        hedef = Path(yol)
        hedef.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            hedef,
            merkezler=self.merkezler,
            tanimlar=self.tanimlar,
            parca_m=np.float64(self.parca_m),
            adim_m=np.float64(self.adim_m),
            gsd=np.float64(self.gsd),
        )

    @classmethod
    def yukle(cls, yol: str | Path, raster: Raster, tanimlayici: Any) -> HaritaDizini:
        """Kaydedilmis npz dosyasindan HaritaDizini nesnesini geri yukler."""
        with np.load(yol) as veri:
            return cls(
                raster=raster,
                tanimlayici=tanimlayici,
                parca_m=float(veri["parca_m"]),
                adim_m=float(veri["adim_m"]),
                gsd=float(veri["gsd"]),
                _merkezler=veri["merkezler"],
                _tanimlar=veri["tanimlar"],
            )


def kuzeye_cevir(
    kare: np.ndarray,
    kamera: Kamera,
    yaw: float,
    pitch: float,
    roll: float,
    h: float,
    gsd: float,
    kenar_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Kareyi olculen yonelim ve irtifa ile kuzey-yukari yer parcasina donusturur ve H matrisini doner."""
    s = max(1, int(round(kenar_m / gsd)))
    poz = Poz(e=0.0, n=0.0, h=float(h), yaw=float(yaw), pitch=float(pitch), roll=float(roll))
    h_yer_kare = yer_homografisi(kamera, poz)

    yari_px = (s - 1) / 2.0
    m_parca_yer = np.array(
        [
            [gsd, 0.0, -yari_px * gsd],
            [0.0, -gsd, yari_px * gsd],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    h_parca_kare = h_yer_kare @ m_parca_yer
    h_mat = np.linalg.inv(h_parca_kare)
    if abs(h_mat[2, 2]) > 1e-12:
        h_mat = h_mat / h_mat[2, 2]

    parca = cv2.warpPerspective(
        kare,
        h_mat,
        (s, s),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0),
    )
    return parca.astype(np.uint8, copy=False), h_mat
