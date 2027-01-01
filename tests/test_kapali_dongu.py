"""Kapali dongu: sahte motorla ucus. Dogru konum veren motor hedefe varir, belirsizlesen motor araci durdurur."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from kapali_dongu import GPS_KAYMA_KARESI, Adim, GpsBenzetimi, topla, ucus, yola_uzaklik  # noqa: E402
from yitik.izgara import Raster  # noqa: E402

HALKA = [{"dx_m": 3.0, "dy_m": -2.0, "egim": [[0.0, 0.0], [0.0, 0.0]], "merkez": [0.0, 0.0]}]


@pytest.fixture(scope="module")
def drone():
    rng = np.random.default_rng(0)
    rgb = rng.integers(40, 200, (1400, 1400, 3), dtype=np.uint8)
    return Raster(rgb=rgb, maske=np.ones((1400, 1400), bool), x0=500000.0, y0=4000000.0, gsd=1.0, epsg=32636)


class SahteMotor:
    """Artimlari toplar; std_artisi > 0 ise belirsizlik her karede buyur."""

    def __init__(self, std_artisi=0.0):
        self.artis, self.std = std_artisi, 3.0

    def baslat(self, bas, std_m):
        self.k = np.array(bas, float)

    def kare(self, kare, olcum):
        self.k += [olcum["artim_e"], olcum["artim_n"]]
        self.std += self.artis
        return {"filtre": {"e": self.k[0], "n": self.k[1], "std_m": self.std},
                "olcum": {"konum": None, "p": 0.0, "pl_m": None, "sure_ms": 1.0, "adaylar": []}}  # fmt: skip


def test_ucus_hedefe_varir_ve_adimlari_kaydeder(drone):
    s = topla(ucus(SahteMotor(), drone, HALKA, "sinama", 0), 0)
    assert s["durum"] == "vardi"
    assert len(s["adimlar"]) > 30
    assert s["varis_hatasi_m"] < 80  # yalniz odometri: kucuk ama sifir olmayan sapma


def test_belirsizlik_buyuyunce_arac_durur(drone):
    olay = list(ucus(SahteMotor(4.0), drone, HALKA, "sinama", 0))
    assert olay[-1]["durum"] == "belirsizlikte_durdu"
    assert isinstance(olay[1], Adim)
    assert olay[1].kare.ndim == 3


def test_yola_uzaklik():
    rota = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]])
    assert yola_uzaklik(np.array([5.0, 3.0]), rota) == pytest.approx(3.0)
    assert yola_uzaklik(np.array([13.0, 14.0]), rota) == pytest.approx(5.0)


@pytest.mark.parametrize("senaryo", ["dogru", "kayan"])
def test_gps_benzetimi_yalniz_kayinca_uyarir(senaryo):
    g = GpsBenzetimi(senaryo, 0)
    kareler = [g.kare([500000.0 + 20 * i, 4e6], [500001.0 + 20 * i, 4e6 + 1], 3.0) for i in range(40)]
    ilk = next((i for i, k in enumerate(kareler) if k["uyari"]), None)
    if senaryo == "dogru":
        assert ilk is None
    else:
        assert GPS_KAYMA_KARESI < ilk <= GPS_KAYMA_KARESI + 13  # 25 m kaymadan once
        assert kareler[-1]["uyari"] and kareler[-1]["fark"] > 40


def test_gps_senaryosu():
    assert GpsBenzetimi("yok", 0).kare([0.0, 0.0], [0.0, 0.0], 3.0) is None
    with pytest.raises(ValueError):
        GpsBenzetimi("baska", 0)
