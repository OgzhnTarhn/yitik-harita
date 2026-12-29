"""Kayip nedeni ayrimi: basari, yanlis secim, eslesmeyen aday, hic aday olmama."""

import pytest

from yol_haritasi_teshis import kayip_nedeni


def _aday(merkez, konum=None):
    return {"merkez": merkez, "konum": None if konum is None else {"e": konum[0], "n": konum[1]}}


@pytest.mark.parametrize(
    ("hata", "adaylar", "beklenen"),
    [
        (3.0, [_aday([0, 0], (3, 0))], "basari"),
        (200.0, [_aday([200, 0], (200, 0)), _aday([10, 0], (5, 0))], "secim"),
        (200.0, [_aday([200, 0], (200, 0)), _aday([50, 50])], "esleme"),
        (None, [_aday([200, 0]), _aday([0, 70])], "arama"),
    ],
)
def test_kayip_nedeni(hata, adaylar, beklenen):
    assert kayip_nedeni({"gercek": [0.0, 0.0], "hata": hata, "adaylar": adaylar}) == beklenen
