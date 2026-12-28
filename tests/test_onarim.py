"""Onarim katmani, renk uydurma, yere serme ve degisim haritasi testleri."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

from yitik.izgara import Raster
from yitik.kamera import Kamera, Poz, kare_uret
from yitik.onarim import OnarimKatmani, Yama, degisim_haritasi, kareyi_yere_ser, renk_uydur


def _dokulu_goruntu(yukseklik: int, genislik: int, tohum: int) -> np.ndarray:
    """Farkli olceklerde yapili doku iceren sentetik RGB goruntu uretir."""
    rng = np.random.default_rng(tohum)
    kaba = rng.uniform(0.0, 255.0, (max(4, yukseklik // 8), max(4, genislik // 8), 3)).astype(np.float32)
    orta = rng.uniform(0.0, 255.0, (max(8, yukseklik // 3), max(8, genislik // 3), 3)).astype(np.float32)
    ince = rng.uniform(0.0, 255.0, (yukseklik, genislik, 3)).astype(np.float32)
    a = cv2.resize(kaba, (genislik, yukseklik), interpolation=cv2.INTER_CUBIC)
    b = cv2.resize(orta, (genislik, yukseklik), interpolation=cv2.INTER_LINEAR)
    birlesik = 0.50 * a + 0.35 * b + 0.15 * ince
    return np.clip(np.rint(birlesik), 0, 255).astype(np.uint8)


def _sentetik_taban(
    yukseklik: int = 240,
    genislik: int = 240,
    gsd: float = 0.5,
    x0: float = 500000.0,
    y0: float = 4100200.0,
    tohum: int = 7,
) -> Raster:
    """Testler icin UTM izgarasinda dokulu sentetik taban rasteri olusturur."""
    rgb = _dokulu_goruntu(yukseklik, genislik, tohum)
    maske = np.ones((yukseklik, genislik), dtype=bool)
    return Raster(rgb=rgb, maske=maske, x0=x0, y0=y0, gsd=gsd, epsg=32636)


def test_renk_uydur_ortalama_ve_kazanc_siniri() -> None:
    """Renk transferinin maskeli piksellerde ortalamayi esitledigini ve kazanci sinirladigini dogrular."""
    rng = np.random.default_rng(11)
    yama = np.clip(rng.normal(80.0, 15.0, (64, 64, 3)), 0, 255).astype(np.uint8)
    hedef = np.clip(rng.normal(160.0, 22.0, (64, 64, 3)), 0, 255).astype(np.uint8)
    maske = np.zeros((64, 64), dtype=bool)
    maske[10:54, 10:54] = True

    sonuc = renk_uydur(yama, hedef, maske)
    assert sonuc.dtype == np.uint8
    assert sonuc.shape == yama.shape
    for c in range(3):
        assert abs(float(sonuc[maske, c].mean()) - float(hedef[maske, c].mean())) < 2.0
        assert abs(float(sonuc[maske, c].std()) - float(hedef[maske, c].std())) < 2.0

    # Cok kucuk hedef sapmasinda kazanc 0.5 alt sinirinda kalmali
    duz_hedef = np.full((64, 64, 3), 120, dtype=np.uint8)
    sinirli_alt = renk_uydur(yama, duz_hedef, maske)
    for c in range(3):
        oran = float(sinirli_alt[maske, c].std()) / float(yama[maske, c].std())
        assert 0.45 <= oran <= 0.55

    # Cok buyuk hedef sapmasinda kazanc 2.0 ust sinirinda kalmali
    dar_yama = np.clip(rng.normal(128.0, 5.0, (64, 64, 3)), 0, 255).astype(np.uint8)
    genis_hedef = np.clip(rng.normal(128.0, 50.0, (64, 64, 3)), 0, 255).astype(np.uint8)
    sinirli_ust = renk_uydur(dar_yama, genis_hedef, maske)
    for c in range(3):
        oran = float(sinirli_ust[maske, c].std()) / float(dar_yama[maske, c].std())
        assert 1.85 <= oran <= 2.15

    # Bos maskede goruntu degismemeli
    bos = np.zeros((64, 64), dtype=bool)
    assert np.array_equal(renk_uydur(yama, hedef, bos), yama)


def test_kareyi_yere_ser_izgara_ve_konum() -> None:
    """Yere serilen karenin gsd katlarina hizalandigini ve isareti 1 px icinde korudugunu dogrular."""
    taban = _sentetik_taban(240, 240, gsd=0.5)
    sahne = taban.rgb.copy()
    isaret_cr = np.array([[120.0, 115.0]])
    isaret_en = taban.dunya(isaret_cr)[0]
    cv2.circle(sahne, (120, 115), 4, (255, 255, 255), -1)
    cv2.circle(sahne, (120, 115), 2, (255, 0, 0), -1)

    kamera = Kamera(genislik=320, yukseklik=240, yatay_fov=math.radians(60.0))
    merkez_en = taban.dunya(np.array([[120.0, 120.0]]))[0]
    poz = Poz(
        e=float(merkez_en[0]),
        n=float(merkez_en[1]),
        h=45.0,
        yaw=math.radians(35.0),
        pitch=math.radians(4.0),
        roll=math.radians(-3.0),
    )
    kare, _ = kare_uret(sahne, taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz)

    rgb, maske, x0, y0 = kareyi_yere_ser(kare, kamera, poz, taban.gsd, kenar_payi=0.06)
    rgb_tam, maske_tam, _, _ = kareyi_yere_ser(kare, kamera, poz, taban.gsd, kenar_payi=0.0)

    assert rgb.dtype == np.uint8
    assert maske.dtype == bool
    assert math.isclose(x0 / taban.gsd, round(x0 / taban.gsd), abs_tol=1e-9)
    assert math.isclose(y0 / taban.gsd, round(y0 / taban.gsd), abs_tol=1e-9)
    assert int(maske.sum()) < int(maske_tam.sum())

    # Kirmizi isaretin dunya konumu 1 piksel icinde bulunmali
    r_kan = rgb[..., 0].astype(np.float32)
    g_kan = rgb[..., 1].astype(np.float32)
    b_kan = rgb[..., 2].astype(np.float32)
    kirmizi_skor = r_kan - 0.5 * (g_kan + b_kan)
    kirmizi_skor = np.where(maske, kirmizi_skor, -1e9)
    satir, sutun = np.unravel_index(int(np.argmax(kirmizi_skor)), kirmizi_skor.shape)
    bulunan_e = x0 + (sutun + 0.5) * taban.gsd
    bulunan_n = y0 - (satir + 0.5) * taban.gsd
    hata_px = math.hypot(bulunan_e - float(isaret_en[0]), bulunan_n - float(isaret_en[1])) / taban.gsd
    assert hata_px <= 1.0


def test_degisim_haritasi_parlaklik_ve_ilgisiz_doku() -> None:
    """Degisim haritasinin parlaklik degisimine dayanikli, ilgisiz dokuya duyarli oldugunu dogrular."""
    taban_rgb = _dokulu_goruntu(144, 144, tohum=21)
    parlak_rgb = np.clip(np.rint(taban_rgb.astype(np.float32) * 1.35 + 25.0), 0, 255).astype(np.uint8)
    farkli_rgb = _dokulu_goruntu(144, 144, tohum=99)
    maske = np.ones((144, 144), dtype=bool)

    skor_ayni, hmask_ayni = degisim_haritasi(parlak_rgb, taban_rgb, maske, gsd=0.5, hucre_m=12)
    skor_farkli, hmask_farkli = degisim_haritasi(farkli_rgb, taban_rgb, maske, gsd=0.5, hucre_m=12)

    assert hmask_ayni.any()
    assert hmask_farkli.any()
    assert float(skor_ayni.min()) >= 0.0 and float(skor_ayni.max()) <= 1.0
    assert float(skor_farkli.min()) >= 0.0 and float(skor_farkli.max()) <= 1.0
    assert float(np.median(skor_ayni[hmask_ayni])) < 0.35
    assert float(skor_ayni[hmask_ayni].max()) < 0.35
    assert float(np.median(skor_farkli[hmask_farkli])) > 0.60


def test_taban_degismez_ve_konum_dogrulugu() -> None:
    """Tum islemler boyunca tabanin bayt bazinda degismedigini ve onarilan icerigin dogru konumlandigini dogrular."""
    taban = _sentetik_taban(240, 240, gsd=0.5, tohum=5)
    taban_rgb_bayt = taban.rgb.tobytes()
    taban_maske_bayt = taban.maske.tobytes()

    yeni_sahne = taban.rgb.copy()
    hedef_cr = np.array([[125.0, 118.0]])
    hedef_en = taban.dunya(hedef_cr)[0]
    cv2.circle(yeni_sahne, (125, 118), 5, (250, 10, 10), -1)

    kamera = Kamera(genislik=320, yukseklik=240, yatay_fov=math.radians(60.0))
    merkez_en = taban.dunya(np.array([[120.0, 120.0]]))[0]
    poz = Poz(e=float(merkez_en[0]), n=float(merkez_en[1]), h=40.0, yaw=math.radians(20.0))
    kare, _ = kare_uret(yeni_sahne, taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz)

    katman = OnarimKatmani(taban)
    yama = katman.ekle(kare, kamera, poz, kaynak="ucus1", tarih="2026-05-01", pl_m=1.5, kare_no=10)
    assert isinstance(yama, Yama)
    assert yama.piksel > 0
    assert yama.durum == "etkin"

    birlesik = katman.birlesik()
    fark = np.abs(birlesik.rgb.astype(np.float32) - taban.rgb.astype(np.float32)).sum(axis=2)
    aktif = katman.onarilan_maske()
    fark = np.where(aktif, fark, 0.0)
    guclu = fark > 0.5 * float(fark.max())
    ys, xs = np.nonzero(guclu)
    bulunan_en = birlesik.dunya(np.array([[float(xs.mean()), float(ys.mean())]]))[0]
    hata_px = math.hypot(float(bulunan_en[0] - hedef_en[0]), float(bulunan_en[1] - hedef_en[1])) / taban.gsd
    assert hata_px <= 1.0

    katman.geri_al("ucus1")
    katman.etkinlestir("ucus1")
    _ = katman.birlesik()

    assert taban.rgb.tobytes() == taban_rgb_bayt
    assert taban.maske.tobytes() == taban_maske_bayt


def test_geri_al_tabani_aynen_geri_getirir() -> None:
    """geri_al cagrisinin tabani piksel piksel aynen geri getirdigini dogrular."""
    taban = _sentetik_taban(200, 200, gsd=0.5, tohum=13)
    yeni_sahne = _dokulu_goruntu(200, 200, tohum=31)
    kamera = Kamera(genislik=240, yukseklik=180, yatay_fov=math.radians(60.0))
    merkez = taban.dunya(np.array([[100.0, 100.0]]))[0]
    poz = Poz(e=float(merkez[0]), n=float(merkez[1]), h=35.0, yaw=0.0)
    kare, _ = kare_uret(yeni_sahne, taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz)

    katman = OnarimKatmani(taban)
    katman.ekle(kare, kamera, poz, kaynak="kaynak_a", tarih="2026-05-01", pl_m=1.2, kare_no=1)
    assert katman.kapsama_orani() > 0.0
    assert not np.array_equal(katman.birlesik().rgb, taban.rgb)

    katman.geri_al("kaynak_a")
    assert katman.kapsama_orani() == 0.0
    assert not katman.onarilan_maske().any()
    assert katman.kayitlar[0].durum == "geri_alindi"
    assert np.array_equal(katman.birlesik().rgb, taban.rgb)


def test_karantina_ve_etkinlestir() -> None:
    """Karantina piksellerinin etkinlestir cagrilana kadar gorunmedigini dogrular."""
    taban = _sentetik_taban(200, 200, gsd=0.5, tohum=17)
    yeni_sahne = _dokulu_goruntu(200, 200, tohum=41)
    kamera = Kamera(genislik=240, yukseklik=180, yatay_fov=math.radians(60.0))
    merkez = taban.dunya(np.array([[100.0, 100.0]]))[0]
    poz = Poz(e=float(merkez[0]), n=float(merkez[1]), h=35.0, yaw=0.0)
    kare, _ = kare_uret(yeni_sahne, taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz)

    katman = OnarimKatmani(taban)
    yama = katman.ekle(kare, kamera, poz, kaynak="supheli", tarih="2026-05-02", pl_m=2.0, kare_no=3, durum="karantina")
    assert yama.durum == "karantina"
    assert katman.kapsama_orani() == 0.0
    assert np.array_equal(katman.birlesik().rgb, taban.rgb)

    katman.etkinlestir("supheli")
    assert katman.kayitlar[0].durum == "etkin"
    assert katman.kapsama_orani() > 0.0
    assert not np.array_equal(katman.birlesik().rgb, taban.rgb)


def test_kucuk_pl_ve_yeni_tarih_kazanir() -> None:
    """Kucuk pl_m degerinin, esitlikte ise yeni tarihin kazandigini dogrular."""
    taban = _sentetik_taban(200, 200, gsd=0.5, tohum=23)
    kamera = Kamera(genislik=240, yukseklik=180, yatay_fov=math.radians(60.0))
    merkez = taban.dunya(np.array([[100.0, 100.0]]))[0]
    poz = Poz(e=float(merkez[0]), n=float(merkez[1]), h=30.0, yaw=0.0)

    def _kare_yap(tohum: int) -> np.ndarray:
        sahne = _dokulu_goruntu(200, 200, tohum=tohum)
        k, _ = kare_uret(sahne, taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz)
        return k

    katman = OnarimKatmani(taban)
    kare_a = _kare_yap(50)
    kare_b = _kare_yap(51)
    kare_c = _kare_yap(52)
    kare_d = _kare_yap(53)

    katman.ekle(kare_a, kamera, poz, kaynak="a", tarih="2026-01-01", pl_m=5.0, kare_no=1)
    katman.ekle(kare_b, kamera, poz, kaynak="b", tarih="2025-01-01", pl_m=2.0, kare_no=2)
    birlesik_b = katman.birlesik().rgb.copy()

    # Daha buyuk pl_m (3.0 > 2.0) mevcut yamayi ezmemeli
    yama_c = katman.ekle(kare_c, kamera, poz, kaynak="c", tarih="2026-12-01", pl_m=3.0, kare_no=3)
    assert yama_c.piksel == 0
    assert np.array_equal(katman.birlesik().rgb, birlesik_b)

    # Esit pl_m (2.0 == 2.0) ve daha yeni tarih kazanmali
    yama_d = katman.ekle(kare_d, kamera, poz, kaynak="d", tarih="2026-06-01", pl_m=2.0, kare_no=4)
    assert yama_d.piksel > 0
    assert not np.array_equal(katman.birlesik().rgb, birlesik_b)


def test_kaydet_ve_yukle_dongusu(tmp_path: Path) -> None:
    """kaydet ve yukle dongusunun katmani kayipsiz korudugunu dogrular."""
    taban = _sentetik_taban(200, 200, gsd=0.5, tohum=29)
    kamera = Kamera(genislik=240, yukseklik=180, yatay_fov=math.radians(60.0))
    merkez1 = taban.dunya(np.array([[85.0, 100.0]]))[0]
    merkez2 = taban.dunya(np.array([[120.0, 100.0]]))[0]
    poz1 = Poz(e=float(merkez1[0]), n=float(merkez1[1]), h=30.0, yaw=0.0)
    poz2 = Poz(e=float(merkez2[0]), n=float(merkez2[1]), h=30.0, yaw=0.0)

    kare1, _ = kare_uret(_dokulu_goruntu(200, 200, 61), taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz1)
    kare2, _ = kare_uret(_dokulu_goruntu(200, 200, 62), taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz2)

    katman = OnarimKatmani(taban)
    katman.ekle(kare1, kamera, poz1, kaynak="k1", tarih="2026-05-01", pl_m=1.5, kare_no=1, durum="etkin")
    katman.ekle(kare2, kamera, poz2, kaynak="k2", tarih="2026-05-02", pl_m=1.0, kare_no=2, durum="karantina")

    hedef_klasor = tmp_path / "onarim_kayit"
    katman.kaydet(hedef_klasor)
    yuklenen = OnarimKatmani.yukle(hedef_klasor, taban)

    assert yuklenen.kayitlar == katman.kayitlar
    assert math.isclose(yuklenen.kapsama_orani(), katman.kapsama_orani(), abs_tol=1e-12)
    assert np.array_equal(yuklenen.onarilan_maske(), katman.onarilan_maske())
    assert np.array_equal(yuklenen.birlesik().rgb, katman.birlesik().rgb)


def test_yalniz_degisen_degismeyen_hucreleri_korur() -> None:
    """yalniz_degisen esiginin degismeyen hucreleri dokunmadan biraktigini dogrular."""
    taban = _sentetik_taban(240, 240, gsd=0.5, tohum=37)
    yeni_sahne = np.clip(np.rint(taban.rgb.astype(np.float32) * 1.15 + 10.0), 0, 255).astype(np.uint8)
    # Sag yariya tamamen ilgisiz yeni doku yerlestir
    yeni_sahne[:, 120:] = _dokulu_goruntu(240, 120, tohum=88)

    kamera = Kamera(genislik=360, yukseklik=240, yatay_fov=math.radians(65.0))
    merkez = taban.dunya(np.array([[120.0, 120.0]]))[0]
    poz = Poz(e=float(merkez[0]), n=float(merkez[1]), h=45.0, yaw=0.0)
    kare, _ = kare_uret(yeni_sahne, taban.maske, taban.x0, taban.y0, taban.gsd, kamera, poz)

    katman = OnarimKatmani(taban)
    katman.ekle(
        kare,
        kamera,
        poz,
        kaynak="secici",
        tarih="2026-05-05",
        pl_m=1.0,
        kare_no=7,
        yalniz_degisen=0.45,
    )

    maske = katman.onarilan_maske()
    sol_bolge = maske[95:145, 75:95]
    sag_bolge = maske[95:145, 145:165]
    assert not sol_bolge.any()
    assert sag_bolge.mean() > 0.9
    birlesik = katman.birlesik()
    assert np.array_equal(birlesik.rgb[95:145, 75:95], taban.rgb[95:145, 75:95])
