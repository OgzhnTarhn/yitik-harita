"""Neden ayrimi: girdi vektoru, kayitli model ve karsi-olgusal etiket kurallari."""

import sys
from pathlib import Path

import numpy as np
import pytest

from yitik.neden import GIRDI, NedenModeli, girdi

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from faz4_neden import ayrim_auc, etiketle  # noqa: E402

GOR = {"parlaklik": 100.0, "kontrast": 40.0, "netlik": 1.5, "duz_oran": 0.1}
OLCUM = {"yaw": 0.1, "h": 100.0, "on_e": 0.0, "on_n": 0.0}


def aday(e, ic, skor=0.5, yaw=0.0):
    k = {"e": e, "n": 0.0, "h": 90.0, "yaw": yaw, "ic": ic, "ic_orani": 0.5, "rms": 1.0, "yayilim": 0.4}
    return {"skor": skor, "eslesme": 2 * ic, "konum": k}


def test_girdi_en_cok_ic_noktali_adayi_ve_uzaktaki_ikinciyi_kullanir():
    x = dict(zip(GIRDI, girdi([aday(10, 20, 0.4), aday(12, 90, 0.6), aday(80, 30, 0.7)], OLCUM, GOR, GOR), strict=True))
    assert x["log_ic"] == pytest.approx(np.log1p(90))
    assert x["log_ikinci_ic"] == pytest.approx(np.log1p(30))  # 10 m'deki aday ayni yerdir
    assert x["aday_farki"] == pytest.approx(-0.1)
    assert x["yaw_fark"] == pytest.approx(0.1)
    assert x["h_fark"] == pytest.approx(0.1)
    assert x["konum_yok"] == 0


def test_konumsuz_kare_isaretlenir():
    x = dict(zip(GIRDI, girdi([{"skor": 0.3, "eslesme": 5, "konum": None}], OLCUM, GOR, None), strict=True))
    assert x["konum_yok"] == 1
    assert x["log_ic"] == 0
    assert x["harita_netlik"] == 0
    assert x["log_eslesme"] == pytest.approx(np.log1p(5))
    assert np.isfinite(girdi([], OLCUM, GOR, None)).all()


@pytest.mark.parametrize("n", [2, 3])
def test_model_sklearn_ile_ayni_olasiligi_verir(n):
    from sklearn.linear_model import LogisticRegression

    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(200, len(GIRDI))), np.array(["a", "b", "c"])[rng.integers(0, n, 200)]
    m = LogisticRegression().fit(x, y)
    d = len(GIRDI)
    model = NedenModeli({"girdi": GIRDI, "siniflar": m.classes_.tolist(), "kullanilir": True, "ort": [0] * d,
                         "olcek": [1] * d, "katsayi": m.coef_.tolist(), "sabit": m.intercept_.tolist()})  # fmt: skip
    np.testing.assert_allclose(list(model.olasilik(x[3]).values()), m.predict_proba(x[3:4])[0], atol=1e-9)


def test_model_farkli_girdi_listesini_reddeder():
    with pytest.raises(ValueError, match="uyusmuyor"):
        NedenModeli({"girdi": ["x"], "siniflar": [], "kullanilir": False})


def test_etiket_kurallari():
    def sonuc(hatalar):
        return [{"no": i, "hata": h, "gercek": [0, 0], "adaylar": [], "harita_gorunum": None} for i, h in
                enumerate(hatalar)]  # fmt: skip

    kareler = [{"no": i, "olc_yaw": 0, "olc_h": 100, "on_de": 0, "on_dn": 0, "gorunum": GOR} for i in range(5)]
    temiz = {"kareler": kareler, "sonuclar": {
        "eski": sonuc([1, 90, None, 60, 2]), "guncel": sonuc([90, 1, 90, None, 1]),
        "oz": sonuc([1, 1, 1, None, 1])}}  # fmt: skip
    bozuk = {"kareler": kareler, "sonuclar": {"eski": sonuc([None, 90, None, 60, 3])}}
    x, s = etiketle(temiz, bozuk)
    assert [e for _, e in x] == ["harita_degismis", "yanlis_eslesme", "dokusuz", "goruntu_bozuk"]
    assert s == {"kare": 5, "ters": 1}
    del temiz["sonuclar"]["guncel"]
    assert etiketle(temiz, bozuk) == ([], None)


def test_ayrilamayan_nedenler_tek_sinifta_toplanir():
    d = len(GIRDI)
    s = {"girdi": GIRDI, "siniflar": ["goruntu_bozuk", "harita_degismis", "yanlis_eslesme"], "kullanilir": True,
         "ort": [0] * d, "olcek": [1] * d, "katsayi": [[0.0] * d] * 3, "sabit": [0.0, 0.0, 0.0]}  # fmt: skip
    o = NedenModeli(s | {"birlestir": True}).olasilik(np.zeros(d))
    assert set(o) == {"harita_uyusmuyor", "goruntu_bozuk"}
    assert o["harita_uyusmuyor"] == pytest.approx(2 / 3)


def test_ayrim_auc_yalniz_iki_dogal_nedeni_kullanir():
    y = np.array(["harita_degismis", "yanlis_eslesme", "goruntu_bozuk"] * 4)
    puan = np.array([0.9, 0.1, 0.0] * 4)
    a = ayrim_auc(y, puan, np.repeat(["a", "b"], 6))
    assert (a["deger"], a["alt"]) == (1.0, 1.0)
