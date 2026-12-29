"""Calisan yitik_sunucu'ya karsi duman testi; YITIK_SUNUCU adresi verilmezse atlanir."""

import json
import os

import numpy as np
import pytest
import requests

ADRES = os.environ.get("YITIK_SUNUCU")
pytestmark = pytest.mark.skipif(not ADRES, reason="YITIK_SUNUCU verilmedi")
KAMERA = {"genislik": 640, "yukseklik": 480, "yatay_fov": 1.2}
OLCUM = {"yaw": 0.0, "pitch": 0.0, "roll": 0.0, "h": 100.0, "artim_e": 0.0, "artim_n": 0.0, "yalniz_odometri": True}


def _ucus(**ek):
    return requests.post(
        f"{ADRES}/ucus", json={"e": 1000.0, "n": 2000.0, "std_m": 1.0, "kamera": KAMERA} | ek, timeout=30
    )


def _kare(kare=None, **ek):
    dosya = {"kare": ("k.png", kare or b"", "image/png")}
    return requests.post(f"{ADRES}/kare", files=dosya, data={"olcum": json.dumps(OLCUM | ek)}, timeout=60)


def test_ilk_karedeki_hareket_islenir():
    assert _ucus().ok
    f = _kare(artim_e=20.0, artim_n=-10.0).json()["filtre"]
    assert np.hypot(f["e"] - 1020.0, f["n"] - 1990.0) < 1.0


@pytest.mark.parametrize("ek", [{"h": 0.0}, {"h": -5.0}, {"pitch": 1.5}, {"roll": -2.0}])
def test_bozuk_olcum_reddedilir(ek):
    assert _ucus().ok
    assert _kare(**ek).status_code == 400


@pytest.mark.parametrize("ek", [{"std_m": 1e300}, {"kamera": KAMERA | {"yatay_fov": 60.0}}, {"harita": "../gizli"}])
def test_bozuk_ucus_reddedilir(ek):
    assert _ucus(**ek).status_code == 400


def test_kameraya_uymayan_kare_reddedilir():
    import cv2

    assert _ucus().ok
    png = cv2.imencode(".png", np.zeros((100, 100, 3), np.uint8))[1].tobytes()
    assert _kare(png, yalniz_odometri=False).status_code == 400
