"""Hareket deneyi: hata katsayisi, kaybin yeri, parcalama, bozulma durumlari ve olcutler (ADR 0016)."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import goruntu_hareket as gh
from yitik.kamera import Poz, goruntuye_izdusur

ADIM = 30


def _ucus() -> tuple[list[dict], dict]:
    """Kuzeydoguya duz ucus ve her cift icin kusursuz eslesmeler."""
    rng, kareler = np.random.default_rng(0), []
    for i in range(ADIM):
        t = {"e": 12.0 * i, "n": 16.0 * i, "h": 100.0, "yaw": math.atan2(12, 16), "pitch": 0.02, "roll": -0.01}
        t |= {"olc_h": 103.0, "olc_yaw": t["yaw"] + 0.05, "olc_pitch": 0.02, "olc_roll": -0.01, "ucus": 0}
        kareler.append(t)
    kayit = {}
    for i, j in gh.ciftler(kareler, "x"):
        a, b = (Poz(*(kareler[q][k] for k in ("e", "n", "h", "yaw", "pitch", "roll"))) for q in (i, j))
        en = np.array([(a.e + b.e) / 2, (a.n + b.n) / 2]) + rng.uniform(-70, 70, (3000, 2))
        uv = [goruntuye_izdusur(gh.KAMERA, p, en) for p in (a, b)]
        ic = np.all([(u >= 0).all(1) & (u[:, 0] < 640) & (u[:, 1] < 480) for u in uv], axis=0)
        kayit[f"{i}_{j}"] = np.hstack(uv)[ic][:200]
    return kareler, kayit


def test_hata_katsayisi_sifirken_yalniz_egim_hatasi_kalir() -> None:
    t = {"h": 100.0, "olc_h": 103.0, "yaw": 1.0, "olc_yaw": 1.1}
    t |= {"pitch": 0.0, "olc_pitch": 0.01, "roll": 0.0, "olc_roll": 0.0}
    assert gh.olculen(t, 0.0) == Poz(0.0, 0.0, 100.0, 1.0, 0.01, 0.0)
    bir = gh.olculen(t, 1.0)
    assert (bir.h, bir.yaw, bir.pitch) == pytest.approx((103.0, 1.1, 0.01))
    iki = gh.olculen(t, 2.0)
    assert (iki.h, iki.yaw, iki.pitch) == pytest.approx((106.0, 1.2, 0.02))


def test_kayip_isinmadan_sonra_baslar_ucustan_once_biter() -> None:
    for u in range(200):
        b = gh.kayip_bas("x", u, 21)
        assert b >= gh.ISINMA and b + gh.KAYIP_KARE + 1 <= 20


def test_parcala_kisa_artigi_atar() -> None:
    yol = np.column_stack([np.arange(0, 1001, 50.0), np.zeros(21)])
    assert gh.parcala(yol, 400.0) == [(0, 8), (8, 16)]


def test_sapma_yola_oranidir() -> None:
    yol = np.array([[0.0, 0.0], [60.0, 0.0], [60.0, 40.0]])
    assert gh.sapma(np.array([[0.0, 0.0], [60.0, 3.0], [0.0, 41.0]]), yol) == pytest.approx(0.04)


def test_bozulma_durumlari_beklenen_yolu_verir() -> None:
    kareler, kayit = _ucus()
    yol = np.array([[t["e"], t["n"]] for t in kareler])
    dogru = np.vstack([np.zeros(2), np.diff(yol, axis=0)])
    x = {"bolge": "x", "u": 0, "artim": dogru, "p": [np.ones(1)] * ADIM}
    d = gh.durumlar(x, kareler, 0, kayit)
    b = gh.kayip_bas("x", 0, ADIM)
    kayip = list(range(b + 1, b + 1 + gh.KAYIP_KARE))
    assert [i for i, p in enumerate(d["G3"]["p"]) if not len(p)] == kayip and all(len(p) for p in d["G1"]["p"])
    # pusula 0,05 rad ve yukseklik %3 yanlis: iki katinda hata da iki katina cikar
    s = {k: gh.sapma(d[k]["artim"], yol) for k in d}
    assert s["G1"] == pytest.approx(math.hypot(0.05, 0.03), abs=0.003)
    assert s["G2"] / s["G1"] == pytest.approx(2, abs=0.1)
    # duz ucusta kayip sonucu degistirmez; ruzgar yalniz kayip boyunca saptirir, goruntu gelince duzelir
    assert s["G3"] == pytest.approx(s["G1"], abs=0.002) and s["G4"] == pytest.approx(s["G1"], abs=0.002)
    ara = np.hypot(*(d["G4"]["artim"] - d["G3"]["artim"])[: kayip[-1] + 1].sum(0))
    assert ara == pytest.approx(gh.KAYIP_KARE * gh.RUZGAR_MS * gh.KARE_S, abs=0.1)
    assert np.hypot(*(d["E2"]["artim"] - dogru).sum(0)) == pytest.approx(60.0)


def test_olcutler_sinirda_tutar_ustunde_tutmaz() -> None:
    def rol(fark: float, yanlis: float) -> dict:
        return {"basari_farki": {"deger": fark}, "emin_ama_yanlis": {"deger": yanlis}}

    assert gh.olcut2({"a": rol(-0.10, 0.05), "b": rol(0.0, 0.0)})
    assert not gh.olcut2({"a": rol(-0.101, 0.0), "b": rol(0.0, 0.0)})
    assert not gh.olcut2({"a": rol(0.0, 0.0), "b": rol(0.0, 0.051)})
    iyi, kotu = gh.sapma_ozeti([0.01] * 20), gh.sapma_ozeti([0.01] * 11 + [0.2] * 9)
    assert gh.olcut1({"goruntu_payi": kotu, "tam": kotu}) == {"1a": False, "1b": True}
    assert gh.olcut1({"goruntu_payi": iyi, "tam": iyi}) == {"1a": True, "1b": True}


def test_hatasiz_okuma_gercek_pozu_verir() -> None:
    t = _ucus()[0][3]
    assert gh.olculen(t, None) == Poz(0.0, 0.0, 100.0, t["yaw"], 0.02, -0.01)


def test_belirsizlik_filtreye_yalniz_istenince_gider_taban_bugunku_ayarda_kalir(monkeypatch) -> None:
    cagri = []

    def sahte_iz(x, ayar, tohum):
        cagri.append(("adim_std" in x, ayar))
        return [(10.0, 5.0), (30.0, 5.0), (300.0, 40.0)]

    monkeypatch.setattr(gh, "ucus_izi", sahte_iz)
    durum = {"taban": {"artim": 0}, "G1": {"artim": 1, "adim_std": 2}}
    ayar, std_ver = gh.ADAYLAR["belirsizlik_onsel"]
    satir = gh.filtre_kos((durum, ayar, gh.FiltreAyari(), std_ver))
    assert cagri == [(False, gh.FiltreAyari())] * gh.TOHUM + [(True, ayar)] * gh.TOHUM
    assert satir["G1"][0] == [(True, True, False, False), (False, True, True, False), (False, False, False, True)]
    cagri.clear()
    gh.filtre_kos((durum, ayar, gh.FiltreAyari(), False))
    assert not any(var for var, _ in cagri)


@pytest.mark.parametrize("tur", [1, 2])
def test_yazilan_kararlar_kendi_sayilariyla_tutarli(tur: int) -> None:
    ad = "faz13_hareket.json" if tur == 1 else "faz13_hareket_2.json"
    c = json.loads((gh.KOK / "results" / ad).read_text(encoding="utf8"))
    f = c["filtre"]
    for durum in ("G1", "G1k", "G2", "G3", "G4", "E1", "E2"):
        assert f[durum]["tuttu"] == gh.olcut2(f[durum]["roller"]), durum
    assert f["is_tuttu"] == all(f[g]["tuttu"] for g in gh.GORUNTULU)
    for veri in ("benzetim", "gercek_kare"):
        if veri in c:
            assert c[veri]["olcut"] == gh.olcut1(c[veri])


def test_ikinci_tur_secilen_ayari_yeni_ucuslarda_kosar() -> None:
    secim = json.loads((gh.KOK / "results/faz13_hareket_secim.json").read_text(encoding="utf8"))
    ekler, ayar, std_ver = gh.TURLAR[2]
    assert "" not in ekler and (ayar, std_ver) == gh.ADAYLAR["belirsizlik_onsel"]
    assert secim["belirsizlik_onsel"]["is_tuttu"]
