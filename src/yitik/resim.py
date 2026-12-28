"""Goruntu dosyasi okuma ve yazma; cv2.imread/imwrite Windows'ta ASCII disi yollarda calismaz."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def yaz(yol: str | Path, bgr: np.ndarray, kalite: int = 90) -> None:
    """BGR ya da tek kanalli goruntuyu uzantisina gore kodlayip yazar."""
    yol = Path(yol)
    ayar = [cv2.IMWRITE_JPEG_QUALITY, int(kalite)] if yol.suffix.lower() in (".jpg", ".jpeg") else []
    tamam, veri = cv2.imencode(yol.suffix, bgr, ayar)
    if not tamam:
        raise RuntimeError(f"Goruntu kodlanamadi: {yol}")
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(veri.tobytes())


def oku(yol: str | Path) -> np.ndarray:
    """Goruntuyu BGR okur."""
    g = cv2.imdecode(np.fromfile(yol, dtype=np.uint8), cv2.IMREAD_COLOR)
    if g is None:
        raise RuntimeError(f"Goruntu cozulemedi: {yol}")
    return g
