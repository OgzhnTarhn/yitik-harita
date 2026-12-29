"""Faz 9 kapisi: her olcut iki rolde ayri ayri tutmali."""

import pytest

from faz9_filtre import kapi


def _rol(yanlis=0.005, fark=-0.02, emin=0.8, onceki=0.04):
    return {
        "onceki": {"emin_ama_yanlis": {"deger": onceki}},
        "kurtarma": {"emin_ama_yanlis": {"deger": yanlis}, "emin": {"deger": emin}},
        "basari_farki": {"deger": fark},
    }


@pytest.mark.parametrize(
    ("bozuk", "dusen"),
    [({}, None), ({"yanlis": 0.011}, "yanlis"), ({"fark": -0.05}, "dusus"), ({"emin": 0.69}, "emin")],
)
def test_kapi_tek_rolde_bile_duser(bozuk, dusen):
    k = kapi({"kontrol": _rol(), "degismis": _rol(**bozuk)})
    assert k["gecti"] is (dusen is None)
    assert [ad for ad in ("yanlis", "dusus", "emin") if not k[ad]] == ([dusen] if dusen else [])


def test_onceki_ayar_da_siniri_gecerse_belirtilir():
    assert kapi({"kontrol": _rol(onceki=0.0), "degismis": _rol(onceki=0.01)})["onceki_de_yanlis_sinirinda"]
    assert not kapi({"kontrol": _rol(onceki=0.0), "degismis": _rol()})["onceki_de_yanlis_sinirinda"]
