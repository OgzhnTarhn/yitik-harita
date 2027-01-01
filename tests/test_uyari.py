"""GPS denetimi ve haritasiz kalan yol; sakli sonuc varsa olcutlerin sayilarla tutarliligi."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi
from yitik.uyari import GpsDenetimi

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))

import faz15_uyari as f15  # noqa: E402


def test_tek_kare_yetmez_iki_kare_ust_uste_uyarir():
    d = GpsDenetimi()  # std 3 m: beklenen 5 m, sinir 13,5 m, ani sinir 16 m
    assert [d.kare((0, 0), 3.0, (x, 0)).uyari for x in (14, 5, 14, 14, 5, 14)] == [
        False,
        False,
        False,
        True,
        False,
        False,
    ]


def test_buyuk_sicrama_hemen_uyarir():
    s = GpsDenetimi().kare((0, 0), 3.0, (0, 17))
    assert s.uyari and s.fark_m == 17 and s.sinir_m == pytest.approx(13.5)


def test_konum_belirsizken_denetim_zayif_bilinmezken_uyari_yok():
    d = GpsDenetimi()
    assert d.kare((0, 0), 3.0, (0, 0)).etkin and not d.kare((0, 0), 10.0, (0, 0)).etkin
    assert not any(d.kare((0, 0), 26.0, (500, 0)).uyari for _ in range(3))


def test_gps_benzetimi_istenen_hizla_kayar():
    gercek = np.zeros((40, 2))
    gps, kayma = f15.gps_uret(gercek, np.random.default_rng(0), hiz=2.0, bas=10)
    assert kayma[10] == 0 and kayma[11] == 4 and kayma[-1] == 4 * 29
    assert abs(np.hypot(*gps[-1]) - kayma[-1]) < 12


def test_kalan_yol_filtreyi_degistirmez_ve_belirsizlikle_kisalir():
    def filtre(std, **ayar):
        return ParcacikFiltresi(np.zeros(2), std, FiltreAyari(**ayar), 3)

    a, b = filtre(4.0), filtre(4.0)
    yol = a.kalan_yol(0.7)
    assert 300 < yol < 900
    for f in (a, b):
        f.ilerle(np.array([20.0, 0.0]))
        f.guncelle(Olcumler(np.array([[20.0, 1.0]]), np.array([0.9]), np.array([5.0])))
    assert np.array_equal(a.x, b.x)
    assert (
        filtre(15.0).kalan_yol(0.7)
        < yol
        < filtre(4.0, yon_std=0.002, yon_yuruyus=0.002, olcek_std=0.005).kalan_yol(0.7)
    )
    assert filtre(30.0).kalan_yol(0.7) == 0.0


def test_gidilen_yol_hata_siniri_asinca_biter():
    rng = np.random.default_rng(0)
    assert f15.gidilen(np.array([60.0, 0.0]), 0.0, (0.0, 0.0, 0.0), rng) == 0.0
    assert f15.gidilen(np.zeros(2), 0.0, (0.0, 0.0, 0.0), rng) == f15.EN_COK_M
    egik = np.mean([f15.gidilen(np.zeros(2), 0.0, (0.0, 0.0, 8.0), rng) for _ in range(50)])
    assert egik < f15.EN_COK_M / 2 and math.isfinite(egik)


@pytest.mark.skipif(not f15.SONUC.exists(), reason="olcum henuz yok")
def test_sakli_sonuc_olcutlerle_tutarli():
    s = json.loads(f15.SONUC.read_text(encoding="utf8"))
    for g in (s["gps"], s["gps_motor"]):
        o = g["ortalama"]
        assert o["etkinken"] == pytest.approx(np.mean([v["etkinken"]["deger"] for v in g["hizlar"].values()]), abs=1e-3)
        tuttu = o["etkinken"] >= 0.90 and g["yanlis_alarm"]["deger"] <= 0.05 and o["etkin_oran"] >= 0.70
        assert g["gecti"] == tuttu
    assert s["kalan_yol"]["gecti"] == (s["kalan_yol"]["filtrenin_bildigi"]["uzun_degil"]["deger"] >= 0.80)
