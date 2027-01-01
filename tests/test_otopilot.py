"""Otopilota giden ileti: konum yerel cercevede, hiz govde ekseninde (benzetim acilmadan)."""

import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from yitik.kamera import Kamera, Poz, yere_izdusur

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def _arac(yaw: float):
    pytest.importorskip("pymavlink")
    from pymavlink import mavutil

    import otopilot

    a, giden = otopilot.Arac.__new__(otopilot.Arac), []
    a.mav = mavutil.mavlink
    a.m = SimpleNamespace(mav=SimpleNamespace(odometry_send=lambda *p: giden.append(p)))
    a.son = {"ATTITUDE": SimpleNamespace(roll=0.0, pitch=0.0, yaw=yaw),
             "GLOBAL_POSITION_INT": SimpleNamespace(relative_alt=100_000)}  # fmt: skip
    return a, giden


@pytest.mark.parametrize(("yaw", "govde"), [(0.0, (0, 8)), (math.pi / 2, (8, 0)), (math.pi, (0, -8))])
def test_doguya_giden_aracin_hizi_govde_eksenine_cevrilir(yaw, govde):
    a, giden = _arac(yaw)
    a.konum_gonder(1.5, np.array([30.0, 40.0]), np.array([0.0, 8.0]), 3.0, 257)
    (p,) = giden
    assert p[0] == 1_500_000
    assert p[3:6] == (30.0, 40.0, -100.0)
    np.testing.assert_allclose(p[7:10], [*govde, 0], atol=1e-9)
    assert p[13][0] == p[13][6] == 9.0
    assert p[15] == 1  # sicrama sayaci tek bayttir


@pytest.mark.parametrize(
    ("yatis", "yunuslama", "yon"), [(0.1, 0, 0), (0, 0.1, 1.0), (0.1, -0.07, 1.0), (-0.2, 0.1, 3.0)]
)
def test_kamera_otopilotun_govdesiyle_ayni_yere_bakar(yatis, yunuslama, yon):
    """Koprunun isaret kabulu: yunuslama ayni, yatis ters isaretle verilir."""
    donus = pytest.importorskip("pymavlink.quaternion").QuaternionBase
    asagi = donus([yatis, yunuslama, yon]).dcm @ [0.0, 0.0, 1.0]  # kuzey, dogu, asagi
    k = Kamera(640, 480, 2 * math.atan(0.65))
    merkez = yere_izdusur(k, Poz(0, 0, 100, yon, yunuslama, -yatis), np.array([[319.5, 239.5]]))[0]
    np.testing.assert_allclose(merkez, 100 * asagi[[1, 0]] / asagi[2], atol=0.3)


def test_ozet_yanlis_varisi_ayri_sayar():
    pytest.importorskip("pymavlink")
    import otopilot

    u = {"gonderim_ms": [200, 210], "yol_m": 800, "iletiler": []}
    c = otopilot.ozetle([u | {"durum": "vardi", "varis_hatasi_m": 4.0}, u | {"durum": "vardi", "varis_hatasi_m": 40.0},
                         u | {"durum": "belirsizlikte_durdu", "varis_hatasi_m": 300.0,
                              "iletiler": [[3.0, "EKF Failsafe"]]}])  # fmt: skip
    assert (c["ucus"], c["varan"], c["yanlis_varis"], c["ekf_kopmasi"]) == (3, 1, 1, 1)
