"""Aday secimi ve elle kural: iki yerde ayni secim yapilmali, elenen sinif tahmin edilmemeli."""

import numpy as np

from faz4_neden import GIRDI, kural
from guven_ortak import en_iyi_aday
from yitik.guven import ADAY_OZELLIKLERI


def test_esit_ic_noktada_artigi_kucuk_aday_secilir():
    x = np.zeros((3, len(ADAY_OZELLIKLERI)))
    x[:, 0] = np.log1p([10, 10, 9])
    x[:, ADAY_OZELLIKLERI.index("rms")] = [2.6, 0.9, 0.1]
    assert en_iyi_aday(x) == 1


def test_elenen_sinif_elle_kuralla_tahmin_edilmez():
    rng = np.random.default_rng(0)
    x, y = rng.random((200, len(GIRDI))), np.array(["harita_degismis", "goruntu_bozuk"] * 100)
    assert "dokusuz" not in kural(x, y, x, ["harita_degismis", "goruntu_bozuk"])
    assert "dokusuz" in kural(x, y, x, ["harita_degismis", "goruntu_bozuk", "dokusuz"])
