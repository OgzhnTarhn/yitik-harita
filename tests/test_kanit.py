"""Skor haritasindan filtre kaniti (ADR 0023)."""

import numpy as np

from yitik import kanit
from yitik.filtre import ParcacikFiltresi

A = kanit.KanitAyari()


def _skor(tepe=(40, 60), boy=101) -> np.ndarray:
    s = np.random.default_rng(0).normal(0.3, 0.02, (boy, boy)).astype(np.float32)
    s[tepe] = 0.8
    return s


def test_tepe_kaniti_yukari_oteki_yerler_asagi_ceker() -> None:
    z, e0, n0 = kanit.cevre(_skor(), 0.0, 800.0, 8.0, (480.0, 480.0))
    k = kanit.log_kanit(z, A)
    i, j = np.unravel_index(k.argmax(), k.shape)
    assert (e0 + 8 * j, n0 - 8 * i) == (480.0, 480.0)
    assert k.max() > 0 and np.median(k) < 0
    assert k.min() >= A.disari - 1e-9 and np.isfinite(k).all()


def test_filtre_kanitla_dogru_yere_toplanir() -> None:
    f = ParcacikFiltresi(np.array([430.0, 520.0]), 60.0, None, 0)
    for i in range(12):
        assert kanit.uygula(f, _skor(), 0.0, 800.0, 8.0, A), i
    d = f.kestirim()
    assert np.hypot(d.e - 480, d.n - 480) < 8


def test_harita_disinda_dokunulmaz() -> None:
    f = ParcacikFiltresi(np.array([5000.0, 5000.0]), 10.0, None, 0)
    once = f.kestirim()
    assert not kanit.uygula(f, _skor(), 0.0, 800.0, 8.0, A)
    assert f.kestirim() == once
