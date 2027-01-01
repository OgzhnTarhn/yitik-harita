"""Harita sagligi modeli: saklanan katsayilar egitilen modelle ayni sonucu verir, eksik olcu ortalamayla dolar."""

import numpy as np

from faz22_saglik import egit, olasilik, tablo


def _veri() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(0)
    x = rng.normal([5.0, -2.0], [2.0, 0.5], (400, 2))
    return x, x[:, 0] + rng.normal(0, 0.5, 400) > 5.0


def test_iyi_yer_yuksek_olasilik_alir() -> None:
    x, y = _veri()
    m = egit(x, y, np.ones(len(y)))
    p = olasilik(m, np.array([[9.0, -2.0], [1.0, -2.0]]))
    assert p[0] > 0.9 and p[1] < 0.1


def test_eksik_olcu_egitim_ortalamasiyla_dolar() -> None:
    x, y = _veri()
    m = egit(x, y, np.ones(len(y)))
    assert olasilik(m, np.array([[np.nan, -2.0]])) == olasilik(m, np.array([[m["ortalama"][0], -2.0]]))


def test_her_yer_esit_agirlikta() -> None:
    s = [{"grup": "a", "iyi": True, "k": 1.0}] * 3 + [{"grup": "b", "iyi": False, "k": 2.0}]
    _, _, g, w = tablo(s, ("k",))
    assert w[g == "a"].sum() == w[g == "b"].sum() == 1.0
