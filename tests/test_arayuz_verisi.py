"""scripts/arayuz_verisi.py icin sentetik raster ve paket testleri."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import arayuz_verisi as av  # noqa: E402
from yitik import izgara, kilit  # noqa: E402
from yitik.izgara import Raster  # noqa: E402
from yitik.kamera import Kamera, Poz  # noqa: E402
from yitik.onarim import OnarimKatmani, Yama  # noqa: E402


def _dokulu_raster(
    h: int, w: int, gsd: float = 1.0, x0: float = 500000.0, y0: float = 4000000.0, tohum: int = 0
) -> Raster:
    """Sentetik dokulu RGB raster olusturur."""
    rng = np.random.default_rng(tohum)
    rgb = rng.integers(30, 220, size=(h, w, 3), dtype=np.uint8)
    maske = np.ones((h, w), dtype=bool)
    return Raster(rgb=rgb, maske=maske, x0=x0, y0=y0, gsd=gsd, epsg=32636)


def test_bolgele_buyuk_bileseni_boler_ve_siralar() -> None:
    """6 ha ustu bilesen ~200 m izgarayla bolunmeli, yalniz onarilan pikseller etiketlenmelidir."""
    maske = np.zeros((440, 440), dtype=bool)
    maske[20:420, 20:420] = True  # 400 m x 400 m = 16 ha
    maske[60:90, 60:90] = False  # ic bosluk: etiket 0 kalmali

    etiket = av.bolgele(maske, gsd=1.0, en_az_ha=0.3, en_cok=12)
    assert etiket.dtype == np.int16
    assert np.all(etiket[~maske] == 0)
    assert np.all(etiket[maske] > 0)

    etiketler = [int(k) for k in np.unique(etiket) if k > 0]
    assert etiketler == [1, 2, 3, 4]

    merkezler = {}
    for k in etiketler:
        satir, sutun = np.nonzero(etiket == k)
        merkezler[k] = (float(satir.mean()), float(sutun.mean()))

    # 1: kuzeybati, 2: kuzeydogu, 3: guneybati, 4: guneydogu
    assert merkezler[1][0] < merkezler[3][0]
    assert merkezler[2][0] < merkezler[4][0]
    assert merkezler[1][1] < merkezler[2][1]
    assert merkezler[3][1] < merkezler[4][1]


def test_bolgele_kucuk_parca_birlestirme_izole_atma_ve_kapama() -> None:
    """Kucuk parca en uzun sinirli komsuya katilmali, izole kucuk parca atilmali ve 10 m kapama boslugu kapatmalidir."""
    maske = np.zeros((420, 460), dtype=bool)
    # 300 m x 240 m = 7.2 ha ana bilesen + sag ustte kucuk cikinti (40 m x 30 m = 0.12 ha)
    maske[20:320, 20:260] = True
    maske[20:50, 260:300] = True
    # Izole kucuk ada: 20 m x 20 m = 0.04 ha < 0.3 ha, 60 m uzakta
    maske[360:380, 380:400] = True

    etiket = av.bolgele(maske, gsd=1.0, en_az_ha=0.3, en_cok=12)
    assert np.all(etiket[~maske] == 0)
    assert np.all(etiket[360:380, 380:400] == 0)
    # Cikinti atilmamali, komsusuna katilmis olmali
    assert np.all(etiket[20:50, 260:300] > 0)

    # 5 m bosluklu iki 0.5 ha parca 10 m kapamayla tek bolge olmali, bosluk 0 kalmali
    m2 = np.zeros((160, 260), dtype=bool)
    m2[30:130, 20:70] = True  # 0.5 ha
    m2[30:130, 75:125] = True  # 5 m bosluk, 0.5 ha
    e2 = av.bolgele(m2, gsd=1.0, en_az_ha=0.3, en_cok=12)
    assert [int(k) for k in np.unique(e2) if k > 0] == [1]
    assert np.all(e2[30:130, 70:75] == 0)


def test_bolgele_en_cok_siniri() -> None:
    """Bolge sayisi en_cok degerini asmamalidir."""
    maske = np.zeros((200, 700), dtype=bool)
    for i in range(6):
        c0 = 10 + i * 110
        maske[20:100, c0 : c0 + 80] = True  # her biri 0.64 ha, aralarinda 30 m bosluk
    etiket = av.bolgele(maske, gsd=1.0, en_az_ha=0.3, en_cok=3)
    kalan = [int(k) for k in np.unique(etiket) if k > 0]
    assert len(kalan) == 3


def test_katman_kes_birlesik_ile_ayni() -> None:
    """Kesilmis katmanin birlesik() ciktisi, tam birlesik() ciktisinin ayni sinirla kesimine esit olmalidir."""
    taban = _dokulu_raster(240, 260, gsd=1.0, x0=500000.0, y0=4000000.0, tohum=1)
    katman = OnarimKatmani(taban)
    kamera = Kamera(genislik=64, yukseklik=64, yatay_fov=60.0)
    rng = np.random.default_rng(2)
    kare = rng.integers(50, 240, size=(64, 64, 3), dtype=np.uint8)

    katman.ekle(kare, kamera, Poz(500120.0, 3999880.0, 40.0, 0.0, 0.0, 0.0), "u1", "2025-11-15", 5.0, 0)
    katman.ekle(kare, kamera, Poz(500145.0, 3999870.0, 40.0, 0.2, 0.0, 0.0), "u1", "2025-11-15", 4.0, 1)

    sinir = (500040.3, 3999790.7, 500220.6, 3999960.2)
    kesik_katman = av.katman_kes(katman, sinir)
    sonuc_kesik = kesik_katman.birlesik()
    beklenen = av.raster_kes(katman.birlesik(), sinir)

    assert sonuc_kesik.x0 == pytest.approx(beklenen.x0)
    assert sonuc_kesik.y0 == pytest.approx(beklenen.y0)
    assert sonuc_kesik.gsd == pytest.approx(beklenen.gsd)
    assert sonuc_kesik.epsg == beklenen.epsg
    assert np.array_equal(sonuc_kesik.maske, beklenen.maske)
    assert np.array_equal(sonuc_kesik.rgb, beklenen.rgb)


def test_kesim_sonrasi_dunya_koordinati_degismez() -> None:
    """Kesimden sonra bir isaret pikselinin dunya (E, N) koordinati ayni kalmalidir."""
    raster = _dokulu_raster(180, 200, gsd=0.5, x0=300000.0, y0=4500000.0, tohum=3)
    raster.rgb[:, :] = 10
    isaret_col, isaret_row = 97, 73
    raster.rgb[isaret_row, isaret_col] = (255, 0, 128)
    onceki_en = raster.dunya(np.array([isaret_col, isaret_row]))

    sinir = (300018.2, 4499924.8, 300084.9, 4499985.3)
    kesik = av.raster_kes(raster, sinir)
    yer = np.argwhere((kesik.rgb[..., 0] == 255) & (kesik.rgb[..., 1] == 0) & (kesik.rgb[..., 2] == 128))
    assert len(yer) == 1
    yeni_row, yeni_col = int(yer[0, 0]), int(yer[0, 1])
    sonraki_en = kesik.dunya(np.array([yeni_col, yeni_row]))
    assert np.allclose(onceki_en, sonraki_en, atol=1e-9)


def test_onarim_listesi_kose_alan_ve_ustveri() -> None:
    """Bilinen dikdortgen bolge icin kose, alanHa, kareSayisi, enKotuSinir ve uyum dogru hesaplanmalidir."""
    taban = _dokulu_raster(200, 200, gsd=1.0, x0=500000.0, y0=4000000.0, tohum=4)
    katman = OnarimKatmani(taban)
    # 100 m x 80 m = 0.8 ha dikdortgen: satir [20, 120), sutun [30, 110)
    katman._rgb[20:120, 30:110] = taban.rgb[20:120, 30:110]
    katman._yama_indeks[20:70, 30:110] = 0
    katman._yama_indeks[70:120, 30:110] = 1
    katman._kayitlar = [
        Yama("u1", "2025-11-15", 4.2, (500070.0, 3999955.0), 0, "etkin", 4000),
        Yama("u1", "2025-11-15", 7.8, (500070.0, 3999905.0), 1, "etkin", 4000),
    ]

    etiket = av.bolgele(katman.onarilan_maske(), gsd=1.0, en_az_ha=0.3, en_cok=12)
    onarimlar = av.onarim_listesi(katman, etiket, "2025-11-15")
    assert len(onarimlar) == 1
    o = onarimlar[0]
    assert o["id"] == "o1"
    assert o["alanHa"] == pytest.approx(0.8)
    assert o["kose"] == [500030.0, 3999880.0, 500110.0, 3999980.0]
    assert o["kareSayisi"] == 2
    assert o["ucusTarihi"] == "2025-11-15"
    assert o["enKotuSinir"] == pytest.approx(7.8)
    assert 0.9 <= o["uyum"] <= 1.0  # tabanla ayni goruntu -> yuksek uyum
    assert o["durum"] == "bekliyor"
    assert o["zaman"] is None


def test_json_yaz_kati_ve_sakli_denetle(tmp_path: Path) -> None:
    """json_yaz NaN/Inf reddetmeli; sakli_denetle sakli bolgeleri engellemelidir."""
    yol = tmp_path / "ornek.json"
    av.json_yaz(yol, {"a": 1, "b": "örnek"})
    assert json.loads(yol.read_text(encoding="utf-8")) == {"a": 1, "b": "örnek"}

    with pytest.raises(ValueError):
        av.json_yaz(tmp_path / "bozuk.json", {"x": float("nan")})
    with pytest.raises(ValueError):
        av.json_yaz(tmp_path / "bozuk2.json", {"x": float("inf")})

    av.sakli_denetle({"bolge": "jm-crawford-a", "grup": "jm-crawford", "rol": "degismis"})
    for kotu in (
        {"bolge": "tr-antakya", "grup": "tr-hatay", "rol": "degismis"},
        {"bolge": "x", "grup": "x", "rol": "sakli"},
        {"bolge": "x", "grup": "x", "rol": "degismis", "olay": "Turkey-Earthquake-2023"},
        {"bolge": "x", "sakli": True},
    ):
        with pytest.raises(kilit.SakliVeriHatasi):
            av.sakli_denetle(kotu)


def test_goruntu_yaz_boyut_ve_gecersiz_piksel(tmp_path: Path) -> None:
    """Harita JPEG ciktisi en uzun kenarda 2400 px sinirina uymali ve gecersiz pikseller notr gri olmalidir."""
    raster = _dokulu_raster(1500, 3000, gsd=1.0, tohum=5)
    raster.maske[:200, :200] = False
    yol = tmp_path / "eski.jpg"
    av.goruntu_yaz(raster, yol)

    bgr = cv2.imdecode(np.frombuffer(yol.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    assert bgr is not None
    assert max(bgr.shape[:2]) == 2400
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    # Sol ust gecersiz bolgenin ortasi (225, 224, 218) civarinda olmali
    ornek = rgb[40, 40].astype(int)
    assert np.all(np.abs(ornek - np.array(av.GECERSIZ_RENK)) <= 5)


def test_paket_kur_ve_kayit_ekle_sentetik(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Sentetik cift uzerinde paket_kur ve kayit_ekle tum dosyalari ve gecerli JSON'u uretmelidir."""
    veri_kok = tmp_path / "gelistirme"
    sonuc_kok = tmp_path / "sonuc"
    cikti = tmp_path / "paket"
    cift = "sentetik"
    bolge_a, bolge_b = "sentetik-a", "sentetik-b"
    monkeypatch.setitem(av.CIFTLER, cift, (bolge_a, bolge_b))

    # Eski harita: 600 x 600, gsd = 1.0
    eski = _dokulu_raster(600, 600, gsd=1.0, x0=500000.0, y0=4000000.0, tohum=10)
    izgara.yaz(veri_kok / bolge_a / "harita_eski.tif", eski)

    # Ikinci ucus mozaigi: 200 x 200 icinde [30:170, 30:170] gecerli
    drone_b = _dokulu_raster(200, 200, gsd=1.0, x0=500200.0, y0=3999800.0, tohum=11)
    drone_b.maske[:, :] = False
    drone_b.maske[30:170, 30:170] = True
    izgara.yaz(veri_kok / bolge_b / "drone.tif", drone_b)
    izgara.yaz(veri_kok / bolge_a / "drone.tif", drone_b)

    ha = {
        "bolge": bolge_a,
        "grup": "sentetik",
        "rol": "degismis",
        "drone_tarihi": "2025-11-15",
        "haritalar": {"eski": {"tarih": "2022-10-13"}},
    }
    hb = {
        "bolge": bolge_b,
        "grup": "sentetik",
        "rol": "degismis",
        "drone_tarihi": "2025-11-22",
        "haritalar": {"eski": {"tarih": "2022-10-13"}},
    }
    av.json_yaz(veri_kok / bolge_a / "hazirlik.json", ha)
    av.json_yaz(veri_kok / bolge_b / "hazirlik.json", hb)

    halkalar = [{"dx_m": 2.0, "dy_m": -1.0, "egim": [[0.0, 0.0], [0.0, 0.0]], "merkez": [0.0, 0.0]}]
    av.json_yaz(sonuc_kok / cift / "referans.json", {"cift": cift, "yol": "dogrudan", "halkalar": halkalar})

    katman = OnarimKatmani(eski)
    katman._rgb[240:340, 240:340] = 180
    katman._yama_indeks[240:340, 240:340] = 0
    katman._kayitlar = [Yama("u1", "2025-11-15", 6.5, (500290.0, 3999710.0), 0, "etkin", 10000)]
    katman.kaydet(sonuc_kok / cift / "katman")

    dizin_yol = tmp_path / "dizin.npz"
    merkezler = np.array([[500300.0, 3999700.0], [500350.0, 3999650.0]], dtype=np.float64)
    tanimlar = np.ones((2, 768), dtype=np.float32)
    np.savez(dizin_yol, merkezler=merkezler, tanimlar=tanimlar, parca_m=130.0, adim_m=50.0, gsd=0.6)

    guven_yol = tmp_path / "guven.json"
    av.json_yaz(guven_yol, {"tur": "test"})

    av.paket_kur(
        cift=cift,
        cikti=cikti,
        ad="Sentetik Bölge",
        atif=["Kaynak A", "Kaynak B"],
        guven_yol=guven_yol,
        dizin_yol=dizin_yol,
        veri_klasor=veri_kok,
        sonuc_klasor=sonuc_kok,
    )

    paket = json.loads((cikti / "paket.json").read_text(encoding="utf-8"))
    assert paket["bolge"] == "Sentetik Bölge"
    assert paket["uyari"] == av.UYARI_METNI
    assert paket["atif"] == ["Kaynak A", "Kaynak B"]
    assert paket["kayitlar"] == []
    assert set(paket["haritalar"].keys()) == {"eski", "onarilmis", "yeni"}
    assert paket["haritalar"]["eski"]["goruntu"] == "/veri/harita/eski.jpg"
    assert paket["haritalar"]["onarilmis"]["goruntu"] == "/veri/harita/onarilmis.jpg"
    assert paket["haritalar"]["eski"]["sinir"] == paket["haritalar"]["onarilmis"]["sinir"]
    assert paket["haritalar"]["eski"]["tarih"] == "2022-10-13"
    assert paket["haritalar"]["onarilmis"]["tarih"] == "2025-11-15"
    assert len(paket["onarimlar"]) == 1
    assert paket["onarimlar"][0]["durum"] == "bekliyor"
    assert paket["onarimlar"][0]["zaman"] is None

    for beklenen_dosya in (
        cikti / "taban.tif",
        cikti / "katman" / "katman.npz",
        cikti / "motor" / "eski" / "harita.json",
        cikti / "bolgeler.npz",
        cikti / "harita" / "eski.jpg",
        cikti / "harita" / "yeni.jpg",
        cikti / "ucus" / "drone.tif",
        cikti / "ucus" / "bilgi.json",
        cikti / "guven.json",
    ):
        assert beklenen_dosya.exists()

    with np.load(cikti / "bolgeler.npz") as b:
        assert b["etiket"].dtype == np.int16

    # --kayit akisini sahte demo_sunucu ve kapali_dongu ile sinama
    import kapali_dongu

    sahte_demo = types.ModuleType("demo_sunucu")

    def sahte_adim_cevir(adim, no, onceki_tahmin, taban, neden_modeli, kare_yolu, gps=None):
        return {
            "no": no,
            "gercek": adim.kayit["gercek"],
            "tahmin": adim.kayit["tahmin"],
            "std": adim.kayit["std"],
            "yon": 0.0,
            "konum": None,
            "sinir": None,
            "olasilik": 0.0,
            "eslesme": 0,
            "neden": None,
            "nedenler": {},
            "sureMs": 1.0,
            "kare": kare_yolu,
            "gps": gps,
        }

    sahte_demo.adim_cevir = sahte_adim_cevir
    monkeypatch.setitem(sys.modules, "demo_sunucu", sahte_demo)

    def sahte_ucus(motor, drone, hlk, cf, no, yalniz_odometri=False, alan=None):
        yield {"rota": [[500250.0, 3999750.0], [500300.0, 3999750.0]]}
        kare = np.full((360, 640, 3), 120, dtype=np.uint8)
        kayit = {
            "adim": 1,
            "gercek": [500260.0, 3999750.0],
            "tahmin": [500261.0, 3999749.0],
            "std": 3.5,
            "pl": None,
            "p": 0.0,
            "konum": None,
            "sure_ms": 1.0,
            "yol_uzakligi": 0.0,
        }
        yield kapali_dongu.Adim(kayit, kare, {}, {})
        yield {"durum": "vardi", "varis_hatasi_m": 2.1}

    monkeypatch.setattr(kapali_dongu, "ucus", sahte_ucus)

    kayit_veri = av.kayit_ekle(cikti, "eski", "http://127.0.0.1:8090", ucus_no=0, kayit_id="eski-0", gps="dogru")
    assert kayit_veri["adimlar"][0]["gps"]["uyari"] is False
    assert kayit_veri["haritaId"] == "eski"
    assert kayit_veri["durum"] == "vardi"
    assert len(kayit_veri["adimlar"]) == 1
    assert kayit_veri["adimlar"][0]["kare"] == "/veri/kare/eski-0/0.jpg"
    assert (cikti / "kayit" / "eski-0.json").exists()

    kare_img = cv2.imdecode(
        np.frombuffer((cikti / "kare" / "eski-0" / "0.jpg").read_bytes(), np.uint8), cv2.IMREAD_COLOR
    )
    assert kare_img is not None
    assert kare_img.shape[1] == 480

    paket2 = json.loads((cikti / "paket.json").read_text(encoding="utf-8"))
    assert len(paket2["kayitlar"]) == 1
    assert paket2["kayitlar"][0]["id"] == "eski-0"
    assert paket2["kayitlar"][0]["haritaId"] == "eski"

    # Ayni id ile tekrar ekleme mevcut kaydin uzerine yazmali
    av.kayit_ekle(cikti, "eski", "http://127.0.0.1:8090", ucus_no=0, kayit_id="eski-0")
    paket3 = json.loads((cikti / "paket.json").read_text(encoding="utf-8"))
    assert len(paket3["kayitlar"]) == 1


@pytest.mark.parametrize(("hata", "metin"), [(4.2, "hedefe 4 m kala bitti"), (32.5, "vardığını sandı, gerçekte 32 m")])
def test_kayit_aciklamasi_gercek_uzakligi_soyler(hata, metin):
    assert metin in av._kayit_aciklama("Yalnız odometri", "vardi", hata)
