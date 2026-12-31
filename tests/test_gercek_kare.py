"""Gercek kare deneyi: referans goruntuleri derinlikle yere oturtulur, egim isaretleri dogru secilir."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gercek_kare import egim_bicimleri, yer_haritasi


def test_yer_haritasi_egimli_arazide_noktayi_dogru_yere_koyar() -> None:
    f, w, h = 200.0, 160, 120
    cx, cy = (w - 1) / 2, (h - 1) / 2
    # arazi doguya dogru alcaliyor: derinlik sutunla artar
    derinlik = np.tile(np.linspace(90, 110, w, dtype=np.float32), (h, 1))
    u, v = 130, 40
    kare = np.zeros((h, w, 3), np.uint8)
    kare[v - 2 : v + 3, u - 2 : u + 3] = 255
    z = derinlik[v, u]
    beklenen = (1000 + (u - cx) * z / f, 5000 - (v - cy) * z / f)
    r = yer_haritasi([(kare, derinlik, (1000.0, 5000.0))], f, 0.3, 25832)
    s, k = np.nonzero(r.rgb[..., 0] > 128)
    e, n = r.dunya(np.array([k.mean(), s.mean()]))
    assert abs(e - beklenen[0]) < 0.4 and abs(n - beklenen[1]) < 0.4
    # duz arazi sayilsaydi nokta 3 m'den cok kayardi
    assert abs(1000 + (u - cx) * derinlik[0, w // 2] / f - beklenen[0]) > 1.0


def test_yer_haritasi_en_yakin_goruntuyu_kullanir_ve_bosu_maskeler() -> None:
    derinlik = np.full((100, 100), 100.0, np.float32)
    a, b = np.full((100, 100, 3), 50, np.uint8), np.full((100, 100, 3), 200, np.uint8)
    r = yer_haritasi([(a, derinlik, (0.0, 0.0)), (b, derinlik, (30.0, 60.0))], 100.0, 1.0, 25832)
    sol_alt, sag_ust = (np.round(r.piksel(np.array(p))).astype(int) for p in ((-10.0, -10.0), (40.0, 70.0)))
    assert r.rgb[sol_alt[1], sol_alt[0], 0] == 50 and r.rgb[sag_ust[1], sag_ust[0], 0] == 200
    bos = np.round(r.piksel(np.array((70.0, -40.0)))).astype(int)
    assert not r.maske[bos[1], bos[0]]


def test_egim_bicimleri_sekiz_ve_ilki_oldugu_gibi() -> None:
    b = egim_bicimleri(0.1, 0.2)
    assert len(b) == 8 and b["pitch,roll"] == (0.1, 0.2) and b["-roll,pitch"] == (-0.2, 0.1)
