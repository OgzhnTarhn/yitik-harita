"""Goruntu eslestirme arayuzu ve SIFT, ALIKED+LightGlue, LoFTR, RoMa uygulamalari."""

from __future__ import annotations

import contextlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import cv2
import numpy as np


def _torch_home_ayarla() -> None:
    """TORCH_HOME degiskenini proje icindeki model klasorune varsayilan olarak ayarlar."""
    proje_koku = Path(__file__).resolve().parents[2]
    os.environ.setdefault("TORCH_HOME", str(proje_koku / "veri" / "modeller"))


def _bos_eslesme() -> Eslesme:
    """Sifir eslesmeli, dogru sekil ve tipte Eslesme nesnesi dondurur."""
    return Eslesme(
        uv_a=np.empty((0, 2), dtype=np.float32),
        uv_b=np.empty((0, 2), dtype=np.float32),
        guven=np.empty((0,), dtype=np.float32),
    )


@dataclass(frozen=True)
class Eslesme:
    """Iki goruntu arasindaki piksel eslesmeleri ve [0, 1] araligindaki guven skorlari."""

    uv_a: np.ndarray
    uv_b: np.ndarray
    guven: np.ndarray


class Eslestirici(Protocol):
    """Tum goruntu eslestiricilerinin uydugu ortak protokol."""

    ad: str

    def ozellik(self, rgb: np.ndarray) -> Any:
        """Goruntuden onbelleklenebilir ozellik veya on islenmis temsil cikarir."""
        ...

    def esle(self, oz_a: Any, oz_b: Any) -> Eslesme:
        """Iki ozellik temsili arasindaki eslesmeleri hesaplar."""
        ...


class SiftEslestirici:
    """RootSIFT tanimlayicilari, karsilikli denetim ve oran testi kullanan SIFT eslestirici."""

    ad: str = "sift"

    def __init__(self, ozellik_sayisi: int = 4000, oran_esigi: float = 0.85) -> None:
        """SIFT cikariciyi ve kaba kuvvet eslestiriciyi baslatir."""
        self._sift = cv2.SIFT_create(nfeatures=ozellik_sayisi)
        self._esleyici = cv2.BFMatcher(cv2.NORM_L2)
        self._oran_esigi = float(oran_esigi)

    def ozellik(self, rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
        """RGB goruntuden anahtar noktalar ve RootSIFT tanimlayicilari cikarir."""
        if rgb.size == 0:
            return np.empty((0, 2), dtype=np.float32), None
        gri = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) if rgb.ndim == 3 else rgb
        noktalar, tanim = self._sift.detectAndCompute(gri, None)
        if not noktalar or tanim is None or len(noktalar) < 2:
            return np.empty((0, 2), dtype=np.float32), None

        uv = np.array([kp.pt for kp in noktalar], dtype=np.float32)
        tanim_f = tanim.astype(np.float32, copy=False)
        tanim_f = tanim_f / (tanim_f.sum(axis=1, keepdims=True) + 1e-7)
        root_sift = np.sqrt(np.maximum(tanim_f, 0.0)).astype(np.float32, copy=False)
        return uv, root_sift

    def esle(self, oz_a: tuple[np.ndarray, np.ndarray | None], oz_b: tuple[np.ndarray, np.ndarray | None]) -> Eslesme:
        """Iki RootSIFT ozellik kumesini oran testi ve karsilikli kontrol ile esler."""
        uv_a_tum, desc_a = oz_a
        uv_b_tum, desc_b = oz_b
        if desc_a is None or desc_b is None or len(desc_a) < 2 or len(desc_b) < 2:
            return _bos_eslesme()

        ileri = self._esleyici.knnMatch(desc_a, desc_b, k=2)
        geri = self._esleyici.knnMatch(desc_b, desc_a, k=2)

        en_yakin_geri: dict[int, int] = {}
        for j, cift in enumerate(geri):
            if len(cift) >= 1:
                en_yakin_geri[j] = cift[0].trainIdx

        sec_a: list[int] = []
        sec_b: list[int] = []
        guvenler: list[float] = []
        for i, cift in enumerate(ileri):
            if len(cift) < 2:
                continue
            m, n = cift[0], cift[1]
            if n.distance <= 1e-12:
                continue
            oran = m.distance / n.distance
            if oran < self._oran_esigi and en_yakin_geri.get(m.trainIdx) == i:
                sec_a.append(i)
                sec_b.append(m.trainIdx)
                guvenler.append(float(np.clip(1.0 - oran, 0.0, 1.0)))

        if not sec_a:
            return _bos_eslesme()

        return Eslesme(
            uv_a=uv_a_tum[sec_a].astype(np.float32, copy=False),
            uv_b=uv_b_tum[sec_b].astype(np.float32, copy=False),
            guven=np.asarray(guvenler, dtype=np.float32),
        )


class AlikedLightGlue:
    """ALIKED anahtar nokta cikarici ve LightGlue eslestirici sarmalayicisi."""

    ad: str = "aliked-lightglue"

    def __init__(self) -> None:
        """ALIKED ve LightGlue modellerini uygun aygitta yukler."""
        _torch_home_ayarla()
        import torch
        from lightglue import ALIKED, LightGlue

        self._torch = torch
        self._aygit = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._cikarici = ALIKED(max_num_keypoints=2048, detection_threshold=0.01).eval().to(self._aygit)
        self._esleyici = LightGlue(features="aliked").eval().to(self._aygit)

    def ozellik(self, rgb: np.ndarray) -> dict[str, Any]:
        """RGB goruntuden yeniden boyutlandirma yapmadan ALIKED ozellikleri cikarir."""
        torch = self._torch
        tensor = torch.from_numpy(np.ascontiguousarray(rgb)).permute(2, 0, 1).float().div_(255.0).to(self._aygit)
        with torch.inference_mode():
            return self._cikarici.extract(tensor, resize=None)

    def esle(self, oz_a: dict[str, Any], oz_b: dict[str, Any]) -> Eslesme:
        """Iki ALIKED ozellik sozlugunu LightGlue ile esler."""
        torch = self._torch
        with torch.inference_mode():
            cikti = self._esleyici({"image0": oz_a, "image1": oz_b})
            eslesmeler = cikti["matches"][0]
            if eslesmeler.numel() == 0:
                return _bos_eslesme()
            skorlar = cikti["scores"][0]
            kpts_a = oz_a["keypoints"][0][eslesmeler[:, 0]].detach().cpu().numpy().astype(np.float32)
            kpts_b = oz_b["keypoints"][0][eslesmeler[:, 1]].detach().cpu().numpy().astype(np.float32)
            guven = np.clip(skorlar.detach().cpu().numpy().astype(np.float32), 0.0, 1.0)
        return Eslesme(uv_a=kpts_a, uv_b=kpts_b, guven=guven)


class LoftrEslestirici:
    """Kornia outdoor LoFTR eslestiricisi; goruntuleri 8'in katina doldurur."""

    ad: str = "loftr"

    def __init__(self) -> None:
        """Kornia LoFTR outdoor modelini yukler."""
        _torch_home_ayarla()
        import kornia.feature as kf
        import torch

        self._torch = torch
        self._aygit = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._model = kf.LoFTR(pretrained="outdoor").eval().to(self._aygit)

    def ozellik(self, rgb: np.ndarray) -> tuple[Any, int, int]:
        """Goruntuyu gri tonlamaya cevirir ve 8'in katina sag-alt sifir dolgusu yapar."""
        torch = self._torch
        gri = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) if rgb.ndim == 3 else rgb
        h, w = gri.shape[:2]
        pad_h = (8 - h % 8) % 8
        pad_w = (8 - w % 8) % 8
        if pad_h or pad_w:
            gri = np.pad(gri, ((0, pad_h), (0, pad_w)), mode="constant", constant_values=0)
        tensor = torch.from_numpy(np.ascontiguousarray(gri)).float().div_(255.0)[None, None].to(self._aygit)
        return tensor, w, h

    def esle(self, oz_a: tuple[Any, int, int], oz_b: tuple[Any, int, int]) -> Eslesme:
        """Iki on islenmis LoFTR tensorunu esler ve dolgu disindaki pikselleri dondurur."""
        torch = self._torch
        t_a, w_a, h_a = oz_a
        t_b, w_b, h_b = oz_b
        otocast = (
            torch.autocast("cuda", dtype=torch.float16) if self._aygit.type == "cuda" else contextlib.nullcontext()
        )
        with torch.inference_mode(), otocast:
            sonuc = self._model({"image0": t_a, "image1": t_b})

        uv_a = sonuc["keypoints0"].detach().cpu().numpy().astype(np.float32)
        uv_b = sonuc["keypoints1"].detach().cpu().numpy().astype(np.float32)
        guven = np.clip(sonuc["confidence"].detach().cpu().numpy().astype(np.float32), 0.0, 1.0)
        if len(uv_a) == 0:
            return _bos_eslesme()

        gecerli = (
            (uv_a[:, 0] >= 0.0)
            & (uv_a[:, 0] < float(w_a))
            & (uv_a[:, 1] >= 0.0)
            & (uv_a[:, 1] < float(h_a))
            & (uv_b[:, 0] >= 0.0)
            & (uv_b[:, 0] < float(w_b))
            & (uv_b[:, 1] >= 0.0)
            & (uv_b[:, 1] < float(h_b))
        )
        if not np.any(gecerli):
            return _bos_eslesme()
        return Eslesme(uv_a=uv_a[gecerli], uv_b=uv_b[gecerli], guven=guven[gecerli])


class RomaEslestirici:
    """RoMa outdoor yogun eslestiricisi; 4000 ornek eslesme cikarir."""

    ad: str = "roma"

    def __init__(self, ornek_sayisi: int = 4000) -> None:
        """RoMa outdoor modelini yukler."""
        _torch_home_ayarla()
        import romatch
        import torch
        from PIL import Image

        self._torch = torch
        self._pil_image = Image
        self._aygit = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._model = romatch.roma_outdoor(device=self._aygit, coarse_res=560, upsample_res=560)
        self._ornek_sayisi = int(ornek_sayisi)

    def ozellik(self, rgb: np.ndarray) -> Any:
        """RGB numpy dizisini PIL goruntusune donusturur."""
        return self._pil_image.fromarray(np.ascontiguousarray(rgb))

    def esle(self, oz_a: Any, oz_b: Any) -> Eslesme:
        """Iki PIL goruntusu arasinda RoMa eslestirmesi ve orneklemesi yapar."""
        with self._torch.inference_mode():
            warp, kesinlik = self._model.match(oz_a, oz_b, device=self._aygit)
            eslesmeler, kesinlik = self._model.sample(warp, kesinlik, num=self._ornek_sayisi)
            kpts_a, kpts_b = self._model.to_pixel_coordinates(
                eslesmeler, oz_a.height, oz_a.width, oz_b.height, oz_b.width
            )

        uv_a = kpts_a.detach().cpu().numpy().astype(np.float32)
        uv_b = kpts_b.detach().cpu().numpy().astype(np.float32)
        guven = np.clip(kesinlik.detach().cpu().numpy().astype(np.float32), 0.0, 1.0)
        if len(uv_a) == 0:
            return _bos_eslesme()
        return Eslesme(uv_a=uv_a, uv_b=uv_b, guven=guven)


def eslestirici_yap(ad: str) -> Eslestirici:
    """Verilen ada gore uygun goruntu eslestirici ornegini olusturur."""
    if ad == "sift":
        return SiftEslestirici()
    if ad == "aliked-lightglue":
        return AlikedLightGlue()
    if ad == "loftr":
        return LoftrEslestirici()
    if ad == "roma":
        return RomaEslestirici()
    raise ValueError(f"Bilinmeyen eslestirici: {ad}")
