from __future__ import annotations

import numpy as np

from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi


def _olc(z: np.ndarray, p: float = 0.8, std: float = 4.0) -> Olcumler:
    return Olcumler(np.asarray(z, dtype=float).reshape(1, 2), np.array([p]), np.array([std]))


def _kos(filtre: ParcacikFiltresi, gercek0: np.ndarray, adet: int, olcum) -> np.ndarray:
    g = gercek0.copy()
    rng = np.random.default_rng(9)
    for i in range(adet):
        a = np.array([15.0, 5.0])
        g = g + a
        filtre.ilerle(a)
        filtre.guncelle(olcum(g, i, rng))
    return g


def test_sadece_odometri_std_buyur() -> None:
    f = ParcacikFiltresi(np.zeros(2), 10.0, FiltreAyari(), 1)
    s0 = f.kestirim().std_m
    for _ in range(30):
        f.ilerle(np.array([20.0, 0.0]))
        f.guncelle(None)
    assert f.kestirim().std_m > s0


def test_dogru_olcumler_yakinsar() -> None:
    f = ParcacikFiltresi(np.array([100.0, 0.0]), 100.0, FiltreAyari(), 2)
    g = _kos(f, np.zeros(2), 25, lambda g, i, r: _olc(g + r.normal(0, 2, 2)))
    k = f.kestirim()
    assert np.hypot(k.e - g[0], k.n - g[1]) < 3.0


def test_yanlis_olcumler_bozmaz() -> None:
    def olcum(g: np.ndarray, i: int, r: np.random.Generator) -> Olcumler:
        if r.random() < 0.4:
            return _olc(g + r.uniform(-300, 300, 2), 0.5)
        return _olc(g + r.normal(0, 2, 2), 0.5)

    f = ParcacikFiltresi(np.array([60.0, -50.0]), 100.0, FiltreAyari(), 3)
    g = _kos(f, np.zeros(2), 60, olcum)
    k = f.kestirim()
    assert np.hypot(k.e - g[0], k.n - g[1]) < 6.0


def test_tutarli_yanlis_olcum_ceker() -> None:
    f = ParcacikFiltresi(np.zeros(2), 60.0, FiltreAyari(), 4)
    sapma = np.array([40.0, 0.0])
    g = _kos(f, np.zeros(2), 20, lambda g, i, r: _olc(g + sapma, 0.9))
    k = f.kestirim()
    assert np.hypot(k.e - (g[0] + 40.0), k.n - g[1]) < 15.0


def test_belirlenimci() -> None:
    sonuc = []
    for _ in range(2):
        f = ParcacikFiltresi(np.zeros(2), 30.0, FiltreAyari(parcacik=300), 7)
        _kos(f, np.zeros(2), 5, lambda g, i, r: _olc(g))
        k = f.kestirim()
        sonuc.append((k.e, k.n, k.std_m))
    assert sonuc[0] == sonuc[1]


def test_cok_uzak_olcum_nan_yok() -> None:
    f = ParcacikFiltresi(np.zeros(2), 30.0, FiltreAyari(rastgele_oran=0.05), 8)
    f.guncelle(_olc(np.array([1e6, 1e6]), 0.9, 1.0))
    k = f.kestirim()
    assert all(np.isfinite(v) for v in (k.e, k.n, k.std_m, k.ess, k.mod_e, k.mod_n, k.mod_kutle))


KURTARMA = FiltreAyari(yumusatma=0.5, rastgele_oran=0.02)  # ADR 0012, ikinci tur; varsayilan degil


def _yanlis_yerden(ayar: FiltreAyari) -> list[float]:
    """Parcaciklar 300 m yanlis yere toplanmis baslar, olcumler dogrudur; adim adim hata."""
    f, g, rng, hatalar = (
        ParcacikFiltresi(np.array([300.0, 0.0]), 5.0, ayar, 11),
        np.zeros(2),
        np.random.default_rng(9),
        [],
    )
    for _ in range(15):
        a = np.array([20.0, 0.0])
        g = g + a
        f.ilerle(a)
        f.guncelle(_olc(g + rng.normal(0, 2, 2), 0.6, 5.0))
        k = f.kestirim()
        hatalar.append(float(np.hypot(k.e - g[0], k.n - g[1])))
    return hatalar


def test_kurtarma_acikken_yanlis_yerden_kurtulur() -> None:
    assert max(_yanlis_yerden(KURTARMA)[-5:]) < 25.0


def test_varsayilan_ayar_yanlis_yerde_kalir() -> None:
    """Bilinen eksik: kurtarma varsayilan olarak kapali."""
    assert min(_yanlis_yerden(FiltreAyari())[-5:]) > 100.0


def _oturmus_filtre(ayar: FiltreAyari) -> tuple[ParcacikFiltresi, np.ndarray]:
    f, g = ParcacikFiltresi(np.zeros(2), 10.0, ayar, 12), np.zeros(2)
    for _ in range(5):
        g = g + [20.0, 0.0]
        f.ilerle(np.array([20.0, 0.0]))
        f.guncelle(_olc(g, 0.95, 5.0))
    return f, g


def test_tek_guclu_yanlis_eslesme_belirsizligi_patlatmaz() -> None:
    """Kapali dongude gorulen durum: oturmus filtreye 180 m yanlis, cok guclu tek eslesme geliyor."""
    f, g = _oturmus_filtre(KURTARMA)
    for uzak in (180.0, 0.0, 180.0, 0.0):
        g = g + [20.0, 0.0]
        f.ilerle(np.array([20.0, 0.0]))
        f.guncelle(_olc(g + [0.0, uzak], 0.98, 5.0))
        k = f.kestirim()
        assert k.std_m < 12.5 and np.hypot(k.e - g[0], k.n - g[1]) < 25.0


def test_zayif_yanlis_adaylar_kurtarmayi_baslatmaz() -> None:
    f, g = _oturmus_filtre(KURTARMA)
    for i in range(6):
        g = g + [20.0, 0.0]
        f.ilerle(np.array([20.0, 0.0]))
        f.guncelle(_olc(g + [150.0 * (-1) ** i, 150.0], 0.1, 5.0))
        assert f.kestirim().std_m < 12.5


def test_ilerle_bildirilen_belirsizlik_kadar_dagitir_kucukse_ayari_kullanir() -> None:
    def yayilim(std_m: float) -> float:
        f = ParcacikFiltresi(np.zeros(2), 0.0, FiltreAyari(parcacik=20000, olcek_std=0.0, yon_std=0.0, yon_yuruyus=0.0))
        f.ilerle(np.array([20.0, 0.0]), std_m)
        return float(f.x.std(axis=0).mean())

    assert abs(yayilim(0.0) - 0.5) < 0.02 and abs(yayilim(0.1) - 0.5) < 0.02
    assert abs(yayilim(8.0) - 8.0) < 0.2


def _pusulali_ucus(hata: float, fark_ver: bool) -> float:
    """Yol hesabi `hata` radyan saat yonunde donmus; donen: filtrenin bu hatayi bilmedeki yanlisi."""
    f, g, rng = ParcacikFiltresi(np.zeros(2), 5.0, FiltreAyari(yon_std=0.07), 3), np.zeros(2), np.random.default_rng(4)
    c, s = np.cos(hata), np.sin(hata)
    for _ in range(25):
        a = np.array([5.0, 19.0])
        g = g + a
        f.ilerle(np.array([c * a[0] + s * a[1], c * a[1] - s * a[0]]))
        fark = np.array([hata + rng.normal(0, 0.02)]) if fark_ver else None
        f.guncelle(Olcumler((g + rng.normal(0, 3, 2))[None], np.array([0.9]), np.array([5.0]), fark))
    return abs(float(f._agirlik() @ f.yon) - hata)


def test_filtre_pusula_hatasini_konumlardan_ogrenir() -> None:
    hata = float(np.deg2rad(5.0))
    yalniz_konum, yon_de = _pusulali_ucus(hata, False), _pusulali_ucus(hata, True)
    assert yalniz_konum < hata / 2
    assert yon_de < hata / 4


def test_ters_yondeki_pusula_farki_sayiyi_bozmaz() -> None:
    f = ParcacikFiltresi(np.zeros(2), 5.0, FiltreAyari(), 3)
    f.guncelle(Olcumler(np.zeros((1, 2)), np.array([0.9]), np.array([5.0]), np.array([np.pi])))
    d = f.kestirim()
    assert np.isfinite([d.e, d.n, d.std_m]).all() and d.std_m < 10


def _tepe_haritasi(yer: tuple[float, float]) -> np.ndarray:
    """(0, 400) kosesinden baslayan 10 m'lik izgarada `yer` cevresinde tek tepe."""
    kuzey, dogu = np.mgrid[400:-1:-10, 0:401:10]
    return np.log(0.05 + np.exp(-((dogu - yer[0]) ** 2 + (kuzey - yer[1]) ** 2) / (2 * 20**2)))


def test_harita_kaniti_filtreyi_tepeye_ceker() -> None:
    f = ParcacikFiltresi(np.array([200.0, 200.0]), 80.0, FiltreAyari(), 5)
    for _ in range(6):
        f.guncelle_harita(_tepe_haritasi((260.0, 150.0)), 0.0, 400.0, 10.0, np.log(0.05))
    d = f.kestirim()
    assert np.hypot(d.e - 260, d.n - 150) < 8 and d.std_m < 20


def test_harita_kaniti_ara_degerleri_dort_komsudan_bulur_ve_disariya_taban_verir() -> None:
    f = ParcacikFiltresi(np.zeros(2), 1.0, FiltreAyari(parcacik=3), 0)
    f.x = np.array([[5.0, 395.0], [10.0, 400.0], [-50.0, 395.0]])
    k = np.zeros((41, 41))
    k[0, 1], k[1, 0], k[1, 1] = 1.0, 2.0, 1.0
    gelen = []
    f._agirlikla = gelen.append
    f.guncelle_harita(k, 0.0, 400.0, 10.0, -7.0)
    np.testing.assert_allclose(gelen[0], [1.0, 1.0, -7.0])
