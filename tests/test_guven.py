"""guven modulu icin birim testleri."""

from __future__ import annotations

import json
import math
import time

import numpy as np
import pytest

from yitik.guven import (
    ADAY_OZELLIKLERI,
    OlasilikModeli,
    OlcekModeli,
    SinirSonucu,
    aday_ozellikleri,
    dogru_esik,
    loro_sinir,
    sinir_ozeti,
)


def test_aday_ozellikleri_el_ornegi_ve_konumsuz() -> None:
    """El yapimi karede aday ozelliklerini ve konumsuz kareyi dogrular."""
    kare = {
        "adaylar": [
            {
                "merkez": [100.0, 200.0],
                "skor": 0.9,
                "eslesme": 50,
                "konum": {
                    "e": 100.0,
                    "n": 200.0,
                    "h": 110.0,
                    "yaw": 0.1,
                    "ic": 30,
                    "ic_orani": 0.6,
                    "rms": 1.5,
                    "yayilim": 40.0,
                },
            },
            {
                "merkez": [500.0, 600.0],
                "skor": 0.95,
                "eslesme": 20,
                "konum": None,
            },
            {
                "merkez": [110.0, 200.0],
                "skor": 0.5,
                "eslesme": 25,
                "konum": {
                    "e": 110.0,
                    "n": 200.0,
                    "h": 95.0,
                    "yaw": 2.0 * math.pi - 0.1,
                    "ic": 10,
                    "ic_orani": 0.4,
                    "rms": 2.0,
                    "yayilim": 30.0,
                },
            },
            {
                "merkez": [300.0, 400.0],
                "skor": 0.2,
                "eslesme": 15,
                "konum": {
                    "e": 300.0,
                    "n": 400.0,
                    "h": 100.0,
                    "yaw": 0.0,
                    "ic": 10,
                    "ic_orani": 0.5,
                    "rms": 3.0,
                    "yayilim": 20.0,
                },
            },
        ]
    }
    x, konumlar, indeks = aday_ozellikleri(kare, olc_yaw=0.0, olc_h=100.0)
    assert x.dtype == np.float64
    assert konumlar.dtype == np.float64
    assert x.shape == (3, len(ADAY_OZELLIKLERI))
    assert konumlar.shape == (3, 2)
    np.testing.assert_array_equal(indeks, np.array([0, 2, 3]))
    np.testing.assert_allclose(konumlar[0], [100.0, 200.0])

    ad = {isim: i for i, isim in enumerate(ADAY_OZELLIKLERI)}
    assert math.isclose(x[0, ad["log_ic"]], math.log1p(30.0))
    assert math.isclose(x[0, ad["ic_orani"]], 0.6)
    assert math.isclose(x[0, ad["log_eslesme"]], math.log1p(50.0))
    assert math.isclose(x[0, ad["rms"]], 1.5)
    assert math.isclose(x[0, ad["yayilim"]], 40.0)
    assert math.isclose(x[0, ad["aday_skoru"]], 0.9)
    assert math.isclose(x[0, ad["skor_sirasi"]], 1.0)
    assert math.isclose(x[0, ad["ic_payi"]], 30.0 / 50.0)
    assert math.isclose(x[0, ad["destek"]], 40.0 / 50.0)
    assert math.isclose(x[2, ad["destek"]], 10.0 / 50.0)
    assert math.isclose(x[0, ad["yaw_fark"]], 0.1, abs_tol=1e-12)
    assert math.isclose(x[1, ad["yaw_fark"]], 0.1, abs_tol=1e-12)
    assert math.isclose(x[0, ad["h_fark"]], 10.0)
    assert math.isclose(x[1, ad["h_fark"]], 5.0)

    bos_kare = {"adaylar": [{"merkez": [0.0, 0.0], "skor": 0.1, "eslesme": 5, "konum": None}]}
    x0, k0, i0 = aday_ozellikleri(bos_kare, olc_yaw=0.0, olc_h=100.0)
    assert x0.shape == (0, len(ADAY_OZELLIKLERI))
    assert k0.shape == (0, 2)
    assert i0.shape == (0,)


def test_olasilik_modeli_monoton_json_ve_tek_sinif() -> None:
    """Olasilik modeli sentetik veride monoton olmali ve JSON donusumu ayni sonucu vermelidir."""
    rng = np.random.default_rng(42)
    n = 300
    x1 = rng.normal(0.0, 1.0, size=(n, 1))
    x2 = rng.normal(0.0, 1.0, size=(n, 1))
    x = np.hstack([x1, x2])
    y = (2.5 * x1[:, 0] + rng.normal(0.0, 0.5, size=n)) > 0.0
    grup = np.repeat(["g0", "g1", "g2"], n // 3)

    model = OlasilikModeli().uydur(x, y, grup)
    izgara = np.column_stack([np.linspace(-3.0, 3.0, 25), np.zeros(25)])
    p = model.olasilik(izgara)
    assert p.shape == (25,)
    assert np.all((p >= 0.0) & (p <= 1.0))
    assert np.all(np.diff(p) >= -1e-12)
    assert p[-1] > p[0] + 0.5

    metin = json.dumps(model.sozluk())
    yuklenen = OlasilikModeli.sozlukten(json.loads(metin))
    p2 = yuklenen.olasilik(izgara)
    np.testing.assert_allclose(p2, p, atol=1e-9)

    tek_model = OlasilikModeli().uydur(x[:20], np.ones(20, dtype=bool), grup[:20])
    p_tek = tek_model.olasilik(izgara)
    np.testing.assert_allclose(p_tek, 1.0, atol=1e-9)
    tek_yuk = OlasilikModeli.sozlukten(json.loads(json.dumps(tek_model.sozluk())))
    np.testing.assert_allclose(tek_yuk.olasilik(izgara), p_tek, atol=1e-9)


def test_olcek_modeli_ic_monoton_ve_turler() -> None:
    """ic olcek modeli inlier sayisinda artmayan olmali; dogrusal ve sabit JSON uyumlu calismalidir."""
    rng = np.random.default_rng(7)
    n = 400
    ic = rng.uniform(5.0, 200.0, size=n)
    x = np.column_stack([np.log1p(ic), rng.normal(0.0, 1.0, size=n)])
    hata = 400.0 / (ic + 10.0) + rng.exponential(2.0, size=n)
    grup = np.repeat([f"g{i}" for i in range(4)], n // 4)

    ic_model = OlcekModeli("ic").uydur(x, ic, hata, grup)
    izgara_ic = np.linspace(1.0, 250.0, 100)
    izgara_x = np.column_stack([np.log1p(izgara_ic), np.zeros(100)])
    s_ic = ic_model.olcek(izgara_x, izgara_ic)
    assert np.all(s_ic > 0.0)
    assert np.all(np.diff(s_ic) <= 1e-12)
    assert s_ic[0] > s_ic[-1]
    ic_yuk = OlcekModeli.sozlukten(json.loads(json.dumps(ic_model.sozluk())))
    np.testing.assert_allclose(ic_yuk.olcek(izgara_x, izgara_ic), s_ic, atol=1e-9)

    dog_model = OlcekModeli("dogrusal").uydur(x, ic, hata, grup)
    s_dog = dog_model.olcek(izgara_x, izgara_ic)
    assert np.all((s_dog >= 1.0) & (s_dog <= 2000.0))
    dog_yuk = OlcekModeli.sozlukten(json.loads(json.dumps(dog_model.sozluk())))
    np.testing.assert_allclose(dog_yuk.olcek(izgara_x, izgara_ic), s_dog, atol=1e-9)

    sab_model = OlcekModeli("sabit").uydur(x, ic, hata, grup)
    np.testing.assert_allclose(sab_model.olcek(izgara_x, izgara_ic), np.ones(100))
    sab_yuk = OlcekModeli.sozlukten(json.loads(json.dumps(sab_model.sozluk())))
    np.testing.assert_allclose(sab_yuk.olcek(izgara_x, izgara_ic), np.ones(100))


def test_loro_sinir_sizinti_yok() -> None:
    """Tutulan grubun hatalarini degistirmek o grubun pl degerini degistirmemelidir."""
    rng = np.random.default_rng(11)
    n_grup, n_kare = 12, 30
    n = n_grup * n_kare
    ic = rng.uniform(10.0, 120.0, size=n)
    x = np.column_stack([np.log1p(ic), rng.normal(0.0, 1.0, size=n)])
    hata = 200.0 / (ic + 10.0) + rng.exponential(3.0, size=n)
    grup = np.repeat([f"b{i}" for i in range(n_grup)], n_kare)

    sonuc1 = loro_sinir(x, ic, hata, grup, olcek_turu="ic", kalibrasyon="crc", alfa=0.2)
    assert isinstance(sonuc1, SinirSonucu)

    hata2 = hata.copy()
    maske = grup == "b0"
    hata2[maske] = hata2[maske] * 50.0 + 999.0
    sonuc2 = loro_sinir(x, ic, hata2, grup, olcek_turu="ic", kalibrasyon="crc", alfa=0.2)

    np.testing.assert_allclose(sonuc2.pl[maske], sonuc1.pl[maske], atol=1e-12)
    assert math.isclose(sonuc2.esik["b0"], sonuc1.esik["b0"], abs_tol=1e-12)


def test_loro_sinir_degistirilebilir_bolgeler_ve_az_grup() -> None:
    """Agir kuyruklu degistirilebilir bolgelerde crc asimi alfa+0.05 altinda, az grupta sonsuz olmalidir."""
    rng = np.random.default_rng(123)
    n_grup, n_kare = 30, 60
    n = n_grup * n_kare
    ic = rng.uniform(10.0, 150.0, size=n)
    x = np.column_stack([np.log1p(ic), rng.normal(0.0, 1.0, size=n)])
    bolge_olcek = rng.uniform(0.5, 2.5, size=n_grup)
    olcek_her = np.repeat(bolge_olcek, n_kare)
    hata = olcek_her * (150.0 / (ic + 15.0)) * np.abs(rng.standard_t(df=2.5, size=n))
    hata[rng.random(n) < 0.08] = np.nan
    grup = np.repeat([f"r{i:02d}" for i in range(n_grup)], n_kare)

    alfa = 0.1
    sonuc = loro_sinir(x, ic, hata, grup, olcek_turu="ic", kalibrasyon="crc", alfa=alfa)
    ozet = sinir_ozeti(sonuc.pl, hata, grup, al=25.0)
    assert ozet["asim"] <= alfa + 0.05
    assert np.all(np.isinf(sonuc.pl[np.isnan(hata)]))

    sonuc_bol = loro_sinir(x, ic, hata, grup, olcek_turu="sabit", kalibrasyon="bolunmus", alfa=alfa)
    assert np.all(np.isinf(sonuc_bol.pl[np.isnan(hata)]))
    assert all(math.isfinite(v) for v in sonuc_bol.esik.values())

    az_maske = np.isin(grup, ["r00", "r01", "r02"])
    sonuc_az = loro_sinir(
        x[az_maske],
        ic[az_maske],
        hata[az_maske],
        grup[az_maske],
        olcek_turu="sabit",
        kalibrasyon="crc",
        alfa=0.2,
    )
    assert np.all(np.isinf(sonuc_az.pl))
    assert all(math.isinf(v) for v in sonuc_az.esik.values())


def test_sinir_ozeti_el_ornegi() -> None:
    """El yapimi ornekte sinir_ozeti grup ortalamalari ve grup sozluklerini dogrular."""
    pl = np.array([10.0, 20.0, 30.0, np.inf, 40.0, 50.0])
    hata = np.array([5.0, 30.0, 35.0, np.nan, 10.0, 60.0])
    grup = np.array(["a", "a", "a", "a", "b", "b"])

    ozet = sinir_ozeti(pl, hata, grup, al=25.0)
    # Grup a (n=4): asim=2/4=0.5, kull=2/4=0.5, yg=1/4=0.25, kyg=1/2=0.5, basari=1/4=0.25, medyan_pl=20.0
    # Grup b (n=2): asim=1/2=0.5, kull=0/2=0.0, yg=0.0, kyg=None, basari=0.0, medyan_pl=45.0
    assert math.isclose(ozet["asim"], 0.5)
    assert math.isclose(ozet["kullanilabilirlik"], 0.25)
    assert math.isclose(ozet["yanlis_guven"], 0.125)
    assert math.isclose(ozet["kosullu_yanlis_guven"], 0.5)
    assert math.isclose(ozet["kabul_dogru"], 0.125)
    assert math.isclose(ozet["en_kotu_asim"], 0.5)
    assert math.isclose(ozet["medyan_pl"], 32.5)

    assert ozet["gruplar"]["b"]["kosullu_yanlis_guven"] is None
    assert math.isclose(ozet["gruplar"]["a"]["kosullu_yanlis_guven"], 0.5)

    ozet_yok = sinir_ozeti(np.array([50.0, np.inf]), np.array([10.0, np.nan]), np.array(["a", "a"]), al=25.0)
    assert ozet_yok["kosullu_yanlis_guven"] is None


def test_dogru_esik_el_ornegi_ve_hiz() -> None:
    """dogru_esik el orneginde dogru esigi ve 5000 karede 1 sn altinda sonucu vermelidir."""
    # Grup a (n=2): puan [0.2, 0.8], hata [30, 10] -> yanlis [T, F]
    # Grup b (n=2): puan [0.5, 0.9], hata [40, 5]  -> yanlis [T, F]
    # t=0.2: FC = 0.5*(0.5 + 0.5) = 0.5
    # t=0.5: FC = 0.5*(0.0 + 0.5) = 0.25
    # t=0.8: FC = 0.0
    puan = np.array([0.2, 0.8, 0.5, 0.9])
    hata = np.array([30.0, 10.0, 40.0, 5.0])
    grup = np.array(["a", "a", "b", "b"])

    assert math.isclose(dogru_esik(puan, hata, grup, al=25.0, hedef=0.5), 0.2)
    assert math.isclose(dogru_esik(puan, hata, grup, al=25.0, hedef=0.25), 0.5)
    assert math.isclose(dogru_esik(puan, hata, grup, al=25.0, hedef=0.0), 0.8)

    # En yuksek puanda bile yanlis varsa hedef=0 imkansiz -> inf
    hata_imkansiz = np.array([30.0, 10.0, 40.0, 50.0])
    assert math.isinf(dogru_esik(puan, hata_imkansiz, grup, al=25.0, hedef=0.0))

    rng = np.random.default_rng(99)
    n = 5000
    p5 = rng.random(n)
    h5 = rng.exponential(30.0, size=n)
    g5 = np.repeat([f"g{i}" for i in range(50)], n // 50)
    t0 = time.perf_counter()
    esik = dogru_esik(p5, h5, g5, al=25.0, hedef=0.05)
    sure = time.perf_counter() - t0
    assert sure < 1.0
    assert math.isfinite(esik)
    with pytest.raises(ValueError):
        OlcekModeli("gecersiz")
