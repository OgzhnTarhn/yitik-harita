"""Uzun ucus olculeri ve bolge uyarisi; sakli sonuc varsa olcutlerin sayilarla tutarliligi (ADR 0021)."""

import json
import sys
from pathlib import Path

import pytest

from yitik.uyari import BolgeAyari, BolgeDenetimi

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))

import faz18_uzun_ucus as f18  # noqa: E402

AYAR = BolgeAyari(kare=10, esik=0.5, en_az=2)


def ucus(bosluk_m, hata=5.0, p=0.9, kayip_p=0.1, kayip_hata=None):
    ilk, son = 30, 30 + round(bosluk_m / 20)
    k = {"bosluk_m": bosluk_m, "hata": [hata] * 151, "p": [p] * 151, "std": [5.0] * 151}
    for i in range(ilk, son):
        k["p"][i] = kayip_p
        k["hata"][i] = hata if kayip_hata is None else kayip_hata(i - ilk)
    return k


def test_bolge_uyarisi_pencere_dolmadan_ve_tek_kotu_karede_gelmez():
    d = BolgeDenetimi(AYAR)
    assert not any(d.kare(0.0) for _ in range(9))
    assert d.kare(0.0)
    d = BolgeDenetimi(AYAR)
    assert not any(d.kare(0.1 if i % 3 else 0.9) for i in range(60))


def test_uyari_harita_geri_gelince_susar():
    d = BolgeDenetimi(AYAR)
    u = [d.kare(p) for p in [0.1] * 12 + [0.9] * 12]
    assert u[11] and not any(u[13:])


def test_yakalama_hata_elli_metreye_varmadan_gelmeli():
    yavas = f18.uyari_sonucu(ucus(1000, kayip_hata=lambda i: 5 + 2 * i), AYAR)
    assert yavas["tur"] == "yakalama" and yavas["uyardi"] and yavas["gecikme_m"] == 160
    hizli = f18.uyari_sonucu(ucus(1000, kayip_hata=lambda i: 5 + 20 * i), AYAR)
    assert hizli["tur"] == "yakalama" and not hizli["uyardi"]


def test_iyi_ucusta_uyari_yanlis_alarm_bozuk_ucusta_degil():
    assert f18.uyari_sonucu(ucus(0), AYAR) == {"tur": "alarm", "uyardi": False, "oran": 0.0}
    assert f18.uyari_sonucu(ucus(0, p=0.1), AYAR)["uyardi"]
    assert f18.uyari_sonucu(ucus(0, hata=80.0, p=0.1), AYAR)["tur"] == "disarida"


def test_ikinci_turda_uyari_belirsizlik_de_ister():
    k = ucus(0, p=0.1)
    assert not f18.uyari_sonucu(k, AYAR, std_m=25)["uyardi"]
    k["std"] = [30.0] * 151
    assert f18.uyari_sonucu(k, AYAR, std_m=25)["uyardi"]


def test_kural_secimi_yanlis_alarm_sinirini_gecen_yoksa_bos_doner():
    u = [{"grup": g, "kosullar": {"temel": ucus(0, p=0.1), "bos1000": ucus(1000)}} for g in "abc"]
    assert f18.kural_sec(u, [(AYAR, 0.0)])["secilen"] is None
    s = f18.kural_sec(
        [{"grup": x["grup"], "kosullar": {"temel": ucus(0), "bos1000": ucus(1000)}} for x in u], [(AYAR, 0.0)]
    )
    assert s["secilen"]["yakalama"]["oran"]["deger"] == 1.0 and s["uygun"] == 1


def test_tutunma_bes_kare_ister():
    k = ucus(500, hata=5.0, kayip_hata=lambda i: 60.0)
    k["hata"][55], k["hata"][57] = 60.0, 60.0
    assert f18.tutunma_m(k) == 60.0
    k["hata"] = [60.0] * 151
    assert f18.tutunma_m(k) is None and not f18.basarili(k)


@pytest.mark.skipif(not f18.SONUC.exists(), reason="olcum henuz yok")
def test_sakli_sonuc_kendi_icinde_tutarli():
    s = json.loads(f18.SONUC.read_text(encoding="utf8"))
    for kume in {"gelistirme", "yeni"} & set(s):
        for ad, k in s[kume]["kosullar"].items():
            assert k["basarili_ucus"] == sum(y[ad] for y in s[kume]["yerler"].values())
            assert k["ucus"] == s[kume]["yer"]
