"""Onarim ozetinin zarar, yarar ve kapi hesabi."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from faz5_ozet import POLITIKALAR, fark, onarim  # noqa: E402

DOGRU, YANLIS, SUSKUN = {"hata": 2.0, "pl": 12.0}, {"hata": 60.0, "pl": 20.0}, {"hata": 3.0, "pl": 90.0}
YOK = {"hata": None, "pl": None}


def test_zarar_ve_yarar_ayni_karede_sayilir():
    f = fark([DOGRU, SUSKUN, YOK, YANLIS], [YANLIS, DOGRU, DOGRU, YANLIS])
    assert f["zarar"] == 0.25  # yalniz ilk kare; son kare zaten yanlisti
    assert f["yarar"] == 0.5
    assert f["yanlis_guven_artisi"] == 0.25
    assert f["basari_artisi"] == 0.0


def cift(ad, grup, eski, yeni):
    return {"cift": ad, "grup": grup, "rol": "degismis", "referans": {}, "ikinci_kare": len(eski), "cevre": {},
            "eski": eski,
            "politikalar": {p: {"yazilan": 1, "kare": 1, "ikinci": yeni} for p in POLITIKALAR}}  # fmt: skip


def test_kapi_grup_ortalamasiyla_karar_verir_ve_tutmayan_cifti_yazar():
    iyi = cift("a", "g1", [YOK] * 10, [DOGRU] * 10)
    kotu = cift("b", "g2", [DOGRU] * 10, [YANLIS] * 10)
    assert onarim([iyi])["kapi"]["gecti"]
    s = onarim([iyi, kotu])["kapi"]
    assert not s["gecti"]
    assert s["tutmayan_ciftler"] == ["b"]


def test_ayni_gruptaki_ciftler_kare_kare_birlesir():
    buyuk = cift("a", "g1", [YOK] * 30, [DOGRU] * 30)
    kucuk = cift("b", "g1", [YOK] * 10, [YOK] * 10)
    diger = cift("c", "g2", [YOK] * 5, [YOK] * 5)
    s = onarim([buyuk, kucuk, diger])
    assert s["politikalar"]["uc_kapi"]["basari"]["deger"] == pytest.approx(0.375)  # (30/40 + 0) / 2
    assert s["role_gore"]["degismis"]["uc_kapi"]["basari_artisi"]["gruplar"] == {"g1": 0.75, "g2": 0.0}
