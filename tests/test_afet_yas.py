"""Afet ve yas etkisinin hesabini uydurma hatalarla sinar; sakli sonuc varsa kararin sayilarla tutarliligina bakar."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))

import afet_yas  # noqa: E402
from yitik.izgara import Raster  # noqa: E402

AYAR = json.loads((KOK / "configs/afet_yas.json").read_text(encoding="utf8"))


def hatalar(basari_orani, n=80):
    """Ilk kareler bulunur (3 m), kalanlarin yarisi yanlis yerde, yarisi cevapsiz."""
    k = round(basari_orani * n)
    return [3.0] * k + [90.0 if i % 2 else None for i in range(n - k)]


def oku(afetli, olcum):
    """afetli: hasarli mahallede onceki haritanin basarisi; olcum: eski haritanin basarisi."""
    yer = [[100.0 * (i % 8), 100.0 * (i // 8)] for i in range(80)]

    def hata(ad):
        if ad.endswith("-hasarli"):
            return {"yakin": hatalar(0.9), "once": hatalar(afetli)}
        if ad.endswith("-saglam"):
            return {"yakin": hatalar(0.9), "once": hatalar(0.8)}
        y = next(y for y in AYAR["yas"] if y["ad"] == ad)
        return {"yakin": hatalar(0.9)} | {t: hatalar(olcum) for t in y["eski"]}

    return lambda ad: {"yer": yer, "hata": hata(ad)}


def test_saglam_mahallenin_farki_cikarilir():
    s = afet_yas.hesapla(AYAR, oku(0.3, 0.85))
    assert s["afet"]["derna"]["etki"]["deger"] == pytest.approx(0.6 - 0.1)
    assert s["afet_goruldu"] == {"yer": 4, "toplam": 4, "iddia": True}  # Derna ve Mandalay sayilmaz
    assert not s["yas_goruldu"]["iddia"]


def test_iki_mahallede_ayni_kayip_afet_sayilmaz():
    s = afet_yas.hesapla(AYAR, oku(0.8, 0.4))
    assert s["afet_goruldu"]["yer"] == 0
    assert s["yas_goruldu"] == {"yer": 4, "toplam": 4, "iddia": True}


def test_cevapsiz_kare_basarisizdir():
    assert afet_yas.basari([None, 25.0, 25.1]).tolist() == [0.0, 1.0, 0.0]


def test_aralik_sifiri_iceriyorsa_etki_gorulmedi():
    a, b = np.array([1.0] * 6 + [0.0] * 4), np.array([0.0] * 2 + [1.0] * 2 + [0.0] * 2 + [1.0] * 2 + [0.0] * 2)
    f = afet_yas.fark_ozeti([(a, b, np.arange(10))])
    assert f["deger"] == pytest.approx(0.2) and f["alt"] <= 0
    assert not afet_yas.goruldu(f)


def test_ayni_yeri_goren_kareler_araligi_daraltmaz():
    rng = np.random.default_rng(1)
    a = np.repeat(rng.integers(0, 2, 10), 8).astype(float)  # bir bloktaki 8 kare ayni sonucu verir
    b = np.zeros(80)
    en = [
        f["ust"] - f["alt"]
        for f in (
            afet_yas.fark_ozeti([(a, b, np.repeat(np.arange(10), 8))]),
            afet_yas.fark_ozeti([(a, b, np.arange(80))]),
        )
    ]
    assert en[0] > 2 * en[1]
    yer = [[0, 0], [249, 0], [251, 0], [0, 251]]
    assert len(set(afet_yas.bloklar(yer).tolist())) == 3


def test_afet_oncesi_harita_yakin_tarihli_ve_turkiye_yok():
    for a in AYAR["afet"]:
        assert a["once"] < a["soru"] and afet_yas.gun_farki(a["soru"], a["once"]) <= 270
        for enlem, boylam in (a["hasarli"], a["saglam"]):
            assert not (35.5 < enlem < 42.5 and 25.5 < boylam < 45)
    for y in AYAR["yas"]:
        assert afet_yas.gun_farki(y["soru"], y["yakin"]) <= 100
        assert y["asil"] in y["eski"] and afet_yas.gun_farki(y["soru"], y["asil"]) >= 1.5 * 365
        assert afet_yas.mevsim_farki(y["soru"], y["asil"]) <= 65


@pytest.mark.skipif(not afet_yas.SONUC.exists() or "afet" not in afet_yas.SONUC.read_text("utf8"), reason="olcum yok")
def test_sakli_karar_sayilarla_tutarli():
    s = json.loads(afet_yas.SONUC.read_text(encoding="utf8"))
    sayilan = [v for v in s["afet"].values() if v["karar"]]
    for v in [*s["afet"].values(), *s["yas"].values()]:
        assert v["goruldu"] == afet_yas.goruldu(v["etki"] if "etki" in v else v["asil"]["etki"])
    assert s["afet_goruldu"]["yer"] == sum(v["goruldu"] for v in sayilan)
    assert s["afet_goruldu"]["iddia"] == (s["afet_goruldu"]["yer"] >= afet_yas.EN_AZ_YER)
    assert s["yas_goruldu"]["iddia"] == (s["yas_goruldu"]["yer"] >= afet_yas.EN_AZ_YER)


def test_siyah_lekeler_dolu_sayilir_gercek_bosluk_kalir():
    maske = np.ones((60, 60), bool)
    maske[5, 5] = maske[20:25, 20:25] = False  # golge
    maske[40:, :] = False  # goruntu kenari
    r = afet_yas.lekeleri_doldur(Raster(np.zeros((60, 60, 3), np.uint8), maske, 0.0, 0.0, 0.3, 32611))
    assert r.maske[:40].all() and not r.maske[40:].any()
