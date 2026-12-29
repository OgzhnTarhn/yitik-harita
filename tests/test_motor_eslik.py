"""Motorun ikinci olcumu: isinma kareleri yalniz sureden cikar, kapi en kotu bellege ve ayni ayardaki Python'a bakar."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from motor_eslik import birlestir


def _kare(e: float, sure: float = 100.0) -> dict:
    return {"konum": (e, 0.0), "pl": 5.0, "sure_ms": sure, "gercek": (0.0, 0.0)}


def _bolge(motor_e: float = 0.1) -> dict:
    # ilk uc kare yavas (isinma); budamali Python hep 9 m uzakta
    motor = [_kare(motor_e, 9000.0 if i < 3 else 100.0) for i in range(20)]
    return {"budamasiz_0": [_kare(0.0)] * 20, "budamali_0": [_kare(9.0)] * 20, "motor": motor}


def test_isinma_sureden_cikar_ama_eslikte_sayilir() -> None:
    s = birlestir({"a": _bolge(), "b": _bolge()}, {"a": 100.0, "b": 200.0})
    assert s["kare"] == 40 and s["ikisi_de_cevapli"] == 40
    assert s["sure_p95_ms"] == pytest.approx(100.0)
    assert s["kapi"]["gecti"] and s["bellek_mb"] == 200.0
    assert s["budamali_pythona_gore"]["fark_2m_ustu_orani"] == 1.0  # kapiyi etkilemez ama yazilir


def test_kapi_ayrilan_karede_ve_bellekte_kalir() -> None:
    assert not birlestir({"a": _bolge(5.0)}, {"a": 100.0})["kapi"]["gecti"]
    assert not birlestir({"a": _bolge()}, {"a": 3000.0})["kapi"]["gecti"]
