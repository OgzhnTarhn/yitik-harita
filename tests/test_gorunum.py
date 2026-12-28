"""Goruntu olculeri testleri."""

import cv2
import numpy as np

from yitik.gorunum import gorunum


def _doku() -> np.ndarray:
    gri = np.random.default_rng(0).integers(0, 256, (60, 80), dtype=np.uint8)
    return cv2.cvtColor(cv2.resize(gri, (640, 480), interpolation=cv2.INTER_CUBIC), cv2.COLOR_GRAY2RGB)


def test_bulanik_kare_daha_az_net_ama_kontrast_degisimi_netligi_bozmaz() -> None:
    """Netlik bulaniklikla duser, yalniz kontrast azalinca ayni kalir."""
    a = _doku()
    bulanik = cv2.GaussianBlur(a, (0, 0), 4)
    soluk = (a * 0.5 + 60).astype(np.uint8)
    assert gorunum(bulanik)["netlik"] < 0.6 * gorunum(a)["netlik"]
    assert abs(gorunum(soluk)["netlik"] / gorunum(a)["netlik"] - 1) < 0.1


def test_duz_oran_ve_siyah_dolgu() -> None:
    """Duz yari dokusuz sayilir, siyah dolgu hesaba girmez, bos goruntu cokmez."""
    a = _doku()
    a[:, 320:] = 128
    assert abs(gorunum(a)["duz_oran"] - 0.5) < 0.05
    b = _doku()
    b[:, 320:] = 0
    assert gorunum(b)["duz_oran"] < 0.05
    assert gorunum(np.zeros((480, 640, 3), np.uint8))["duz_oran"] == 1.0
