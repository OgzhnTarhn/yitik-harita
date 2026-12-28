"""Bagimsiz inceleme duzeltmeleri: gecis grup ayrimi, birlesik tahmin ve filtre kosullu emin yanlis."""

import numpy as np
import pytest

from faz3_ucus import ozetle as ucus_ozetle
from faz4_neden import birlesik_tahmin, birlestir_etiket
from faz4_sinir import gecis
from guven_ortak import Tablo
from yitik.guven import ADAY_OZELLIKLERI


def test_gecis_kaynak_gruplarini_testten_cikarir():
    rng = np.random.default_rng(0)
    satirlar = [
        ("g_ortak", "kontrol"),
        ("g_ortak", "degismis"),
        ("g_k1", "kontrol"),
        ("g_k2", "kontrol"),
        ("g_d1", "degismis"),
        ("g_d2", "degismis"),
    ]
    n_grup = 10
    d = len(ADAY_OZELLIKLERI)
    grup = np.repeat([g for g, _ in satirlar], n_grup)
    rol = np.repeat([r for _, r in satirlar], n_grup)
    n = len(grup)
    ic = rng.uniform(15.0, 80.0, size=n)
    x = rng.normal(size=(n, d))
    x[:, 0] = np.log1p(ic)
    hata = 200.0 / ic + rng.uniform(0.5, 2.0, size=n)
    t = Tablo(
        x=x,
        ic=ic,
        hata=hata,
        grup=grup,
        bolge=grup,
        rol=rol,
        harita=np.full(n, "eski"),
        no=np.arange(n),
        ax=x,
        ay=hata <= 25.0,
        agrup=grup,
    )
    sonuc = gecis(t, "ic")
    assert set(sonuc["kontrolden_afete"]["gruplar"]) == {"g_d1", "g_d2"}
    assert set(sonuc["afetten_kontrole"]["gruplar"]) == {"g_k1", "g_k2"}
    assert "g_ortak" not in sonuc["kontrolden_afete"]["gruplar"]
    assert "g_ortak" not in sonuc["afetten_kontrole"]["gruplar"]


def test_birlesik_tahmin_olasiliklari_toplayip_secer():
    siniflar = ["goruntu_bozuk", "harita_degismis", "yanlis_eslesme"]
    olasilik = np.array(
        [
            [0.45, 0.30, 0.25],  # tek basina goruntu_bozuk buyuk, toplamda harita_uyusmuyor 0.55
            [0.60, 0.25, 0.15],  # goruntu_bozuk 0.60 > 0.40
        ]
    )
    tahmin = birlesik_tahmin(olasilik, siniflar)
    assert tahmin.tolist() == ["harita_uyusmuyor", "goruntu_bozuk"]
    etiket = birlestir_etiket(np.array(["harita_degismis", "yanlis_eslesme", "goruntu_bozuk"]))
    assert etiket.tolist() == ["harita_uyusmuyor", "harita_uyusmuyor", "goruntu_bozuk"]


def test_filtre_ozetle_kosullu_emin_yanlis_ve_medyan_grup():
    # Grup a: 4 kare (2 emin: biri yanlis -> kosullu 0.5; medyan 15.0)
    # Grup b: 2 kare (2 emin: hicbiri yanlis -> kosullu 0.0; medyan 2.0)
    h = np.array([5.0, 40.0, 10.0, 20.0, 1.0, 3.0])
    g = np.array(["a", "a", "a", "a", "b", "b"])
    std = np.array([5.0, 10.0, 20.0, 20.0, 5.0, 5.0])  # 2*std <= 25 -> [T, T, F, F, T, T]
    o = ucus_ozetle(h, g, std)
    assert o["emin_orani"]["deger"] == pytest.approx(0.75)
    assert o["emin_ama_yanlis"]["deger"] == pytest.approx(0.125)
    assert o["kosullu_emin_yanlis"]["deger"] == pytest.approx(0.25)
    assert o["medyan_m"] == pytest.approx(7.5)
    assert o["medyan_grup_m"] == pytest.approx(8.5)
    # Hic emin olunmayan durumda None donmeli
    o_yok = ucus_ozetle(h, g, np.full_like(std, 20.0))
    assert o_yok["kosullu_emin_yanlis"] is None
