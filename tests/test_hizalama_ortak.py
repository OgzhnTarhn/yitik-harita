from hizalama_ortak import kapi


def _h(hata, yari, fark=0.2, kul=True):
    return {"sinama_hatasi_m": hata, "yari_farki_m": yari, "eski_alandan_fark_m": fark, "eski_kullanilabilir": kul}


def test_olculemeyen_harita_paydada_kalir():
    k = kapi([_h([0.1] * 4, 1.0)] * 8 + [_h([], None, None, False)] * 2)
    assert k["harita_sayisi"] == 10 and k["gecen_oran"] == 0.8 and not k["gecti"]


def test_yarilari_uyusmayan_siki_sayida_gecmez():
    k = kapi([_h([0.1] * 4, 1.0)] * 9 + [_h([0.1] * 4, 11.0), _h([0.1] * 4, float("nan"))])
    assert k["gecti"] and k["gecen_harita"] == 11
    assert k["gecen_ve_yarilari_uyusan_harita"] == 9 and not k["siki_gecti"]


def test_tek_kaymada_kalan_harita_gecmez():
    assert kapi([_h([0.1, 0.1, 0.1, 1.2], 1.0)])["gecen_harita"] == 0
