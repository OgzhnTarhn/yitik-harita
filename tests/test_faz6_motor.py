"""Faz 6 motor karsilastirma ve kapi hesabi testleri."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from faz6_motor import kapi_hesapla, karsilastir  # noqa: E402


def _kare(konum, pl, sure_ms, gercek=(0.0, 0.0)):
    return {"konum": konum, "pl": pl, "sure_ms": sure_ms, "gercek": gercek}


def test_karsilastir_elle_hesaplanan_ornek():
    # 6 kare: ilk 3'u isinma (sureleri yuksek ama atilmali)
    # 0: ikisi de cevapli, fark=0.0, pl fark=1.0, ikisi de kabul ve basarili
    # 1: ikisi de cevapli, fark=0.4, pl fark=2.0, ikisi de kabul ve basarili
    # 2: biri cevapsiz (py var, motor yok), kabul farkli, py basarili motor degil
    # 3: ikisi de cevapli, fark=3.0 (>2 m), pl fark=5.0, ikisi de kabul ve basarili
    # 4: ikisi de cevapli, fark=0.0, ikisi de red (pl>25), ikisi de basarisiz (30 m > 25)
    # 5: ikisi de cevapsiz, ikisi de red, ikisi de basarisiz
    py = [
        _kare((1.0, 0.0), 10.0, 50.0),
        _kare((0.0, 0.0), 12.0, 50.0),
        _kare((2.0, 0.0), 15.0, 50.0),
        _kare((0.0, 0.0), 20.0, 50.0),
        _kare((30.0, 0.0), 40.0, 50.0),
        _kare(None, None, 50.0),
    ]
    mo = [
        _kare((1.0, 0.0), 11.0, 9000.0),
        _kare((0.4, 0.0), 10.0, 8000.0),
        _kare(None, None, 7000.0),
        _kare((3.0, 0.0), 15.0, 100.0),
        _kare((30.0, 0.0), 40.0, 200.0),
        _kare(None, None, 300.0),
    ]

    s = karsilastir(py, mo)
    assert s["kare"] == 6
    assert s["ikisi_de_cevapli"] == 4
    assert s["biri_cevapli"] == 1
    assert s["medyan_fark_m"] == pytest.approx(0.2)  # medyan([0.0, 0.0, 0.4, 3.0])
    assert s["p95_fark_m"] == pytest.approx(2.61)  # percentile([0.0, 0.0, 0.4, 3.0], 95)
    assert s["fark_2m_ustu_orani"] == pytest.approx(0.25)  # 1/4
    assert s["pl_medyan_fark_m"] == pytest.approx(1.5)  # medyan([0.0, 1.0, 2.0, 5.0])
    assert s["kabul_ayni_orani"] == pytest.approx(5 / 6)
    assert s["basari_python"] == pytest.approx(4 / 6)
    assert s["basari_motor"] == pytest.approx(3 / 6)
    assert s["sure_p50_ms"] == pytest.approx(200.0)  # ilk 3 isinma atildi -> [100, 200, 300]
    assert s["sure_p95_ms"] == pytest.approx(290.0)


def test_karsilastir_cevapsiz_ve_kapi():
    bos = [_kare(None, None, 100.0)] * 4
    s = karsilastir(bos, bos)
    assert s["ikisi_de_cevapli"] == 0
    assert s["medyan_fark_m"] is None
    assert s["fark_2m_ustu_orani"] is None
    assert not kapi_hesapla(s, 512.0)["gecti"]

    iyi = {"medyan_fark_m": 0.2, "fark_2m_ustu_orani": 0.02, "sure_p95_ms": 250.0}
    assert kapi_hesapla(iyi, 1024.0) == {
        "medyan_fark": True,
        "fark_2m_ustu": True,
        "sure_p95": True,
        "bellek": True,
        "gecti": True,
    }
    assert not kapi_hesapla(iyi | {"medyan_fark_m": 0.6}, 1024.0)["medyan_fark"]
    assert not kapi_hesapla(iyi | {"fark_2m_ustu_orani": 0.06}, 1024.0)["fark_2m_ustu"]
    assert not kapi_hesapla(iyi | {"sure_p95_ms": 501.0}, 1024.0)["sure_p95"]
    assert not kapi_hesapla(iyi, 2049.0)["bellek"]
    assert not kapi_hesapla(iyi, 2049.0)["gecti"]
