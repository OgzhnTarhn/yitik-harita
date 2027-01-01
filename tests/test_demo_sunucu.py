"""Canli demo sunucusu testleri: statik servis, onarimlar, canli ucus, SSE ve guvenlik."""

from __future__ import annotations

import http.client
import io
import json
import math
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest
import rasterio
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from demo_sunucu import Onarimlar, adim_cevir, sunucu_kur  # noqa: E402
from kapali_dongu import Adim  # noqa: E402
from yitik import izgara, resim  # noqa: E402
from yitik.izgara import Raster  # noqa: E402
from yitik.kamera import Kamera, Poz  # noqa: E402
from yitik.neden import GIRDI, SINIFLAR, NedenModeli  # noqa: E402
from yitik.onarim import OnarimKatmani  # noqa: E402

HALKA = [{"dx_m": 0.0, "dy_m": 0.0, "egim": [[0.0, 0.0], [0.0, 0.0]], "merkez": [0.0, 0.0]}]


def _sahte_neden_modeli(kullanilir: bool = True) -> NedenModeli:
    n = len(GIRDI)
    k = len(SINIFLAR)
    katsayi = np.zeros((k, n), dtype=float)
    sabit = [2.0, 0.0, -1.0, -1.0]
    return NedenModeli(
        {
            "girdi": list(GIRDI),
            "siniflar": list(SINIFLAR),
            "kullanilir": kullanilir,
            "ort": [0.0] * n,
            "olcek": [1.0] * n,
            "katsayi": katsayi.tolist(),
            "sabit": sabit,
        }
    )


def _sentetik_paket_kur(kok: Path, drone_buyuk: bool = False) -> tuple[Path, Path, Path]:
    """400x400 taban, iki onarim bolgesi, kucuk katman ve statik arayuz olusturur."""
    paket = kok / "paket"
    arayuz = kok / "arayuz"
    motor_harita = kok / "motor_harita"
    for alt in ("harita", "kayit", "kare", "motor/eski", "ucus", "katman"):
        (paket / alt).mkdir(parents=True, exist_ok=True)
    (arayuz / "_next/static").mkdir(parents=True, exist_ok=True)
    (arayuz / "alt").mkdir(parents=True, exist_ok=True)
    motor_harita.mkdir(parents=True, exist_ok=True)

    # Statik arayuz dosyalari
    (arayuz / "index.html").write_text("<html>ana</html>", encoding="utf-8")
    (arayuz / "404.html").write_text("<html>yok</html>", encoding="utf-8")
    (arayuz / "alt/index.html").write_text("<html>alt</html>", encoding="utf-8")
    (arayuz / "_next/static/uyg.js").write_text("console.log(1);", encoding="utf-8")
    (arayuz / "_next/static/stil.css").write_text("body{}", encoding="utf-8")

    # 400x400 sentetik taban rasteri (gsd=1.0)
    rng = np.random.default_rng(42)
    taban_rgb = rng.integers(30, 120, (400, 400, 3), dtype=np.uint8)
    taban_maske = np.ones((400, 400), dtype=bool)
    x0, y0, gsd = 500000.0, 4000400.0, 1.0
    taban = Raster(rgb=taban_rgb, maske=taban_maske, x0=x0, y0=y0, gsd=gsd, epsg=32636)
    izgara.yaz(paket / "taban.tif", taban)

    # Iki ayrik onarim bolgesi: bolge 1 sol ust, bolge 2 sag alt
    etiket = np.zeros((400, 400), dtype=np.int16)
    etiket[40:120, 40:120] = 1
    etiket[280:360, 280:360] = 2
    np.savez_compressed(paket / "bolgeler.npz", etiket=etiket)

    # Katmana iki bolgeyi kapsayan parlak yamalar ekle
    katman = OnarimKatmani(taban)
    kamera = Kamera(200, 200, math.radians(60.0))
    yama_kare = np.full((200, 200, 3), [220, 200, 40], dtype=np.uint8)
    katman.ekle(yama_kare, kamera, Poz(x0 + 80.0, y0 - 80.0, 100.0, 0.0, 0.0, 0.0), "u1", "2026-01-01", 4.0, 0)
    katman.ekle(yama_kare, kamera, Poz(x0 + 320.0, y0 - 320.0, 100.0, 0.0, 0.0, 0.0), "u1", "2026-01-01", 4.0, 1)
    katman.kaydet(paket / "katman")

    # Motor eski harita klasoru: 4x4=16 karo (parca_m=60, adim=100)
    eski_klasor = paket / "motor/eski"
    bgr = cv2.cvtColor(taban_rgb, cv2.COLOR_RGB2BGR)
    resim.yaz(eski_klasor / "harita.png", bgr)
    resim.yaz(eski_klasor / "maske.png", np.full((400, 400), 255, dtype=np.uint8))
    ustveri = {"x0": x0, "y0": y0, "gsd": gsd, "parca_m": 60.0, "dizin_gsd": 1.0}
    (eski_klasor / "harita.json").write_text(json.dumps(ustveri), encoding="utf-8")

    merkezler = np.array(
        [(x0 + c, y0 - r) for r in (50.0, 150.0, 250.0, 350.0) for c in (50.0, 150.0, 250.0, 350.0)],
        dtype="<f8",
    )
    eski_tanimlar = np.zeros((len(merkezler), 768), dtype="<f4")
    eski_tanimlar[:, 0] = 1.0
    merkezler.tofile(eski_klasor / "merkezler.bin")
    eski_tanimlar.tofile(eski_klasor / "tanimlar.bin")

    # Harita gorseli (eski.jpg: 200x200)
    resim.yaz(paket / "harita/eski.jpg", cv2.resize(bgr, (200, 200)))
    (paket / "guven.json").write_text('{"gizli": true}', encoding="utf-8")
    (paket / "paket.json").write_text(
        json.dumps(
            {
                "bolge": "sinama",
                "uyari": "",
                "haritalar": {
                    "eski": {
                        "goruntu": "/veri/harita/eski.jpg",
                        "sinir": [x0, y0 - 400, x0 + 400, y0],
                        "tarih": "2020-01-01",
                        "ad": "Eski",
                    },
                    "onarilmis": {
                        "goruntu": "/veri/harita/onarilmis.jpg",
                        "sinir": [x0, y0 - 400, x0 + 400, y0],
                        "tarih": "2026-01-01",
                        "ad": "Onarılmış",
                    },
                },
                "onarimlar": [
                    {
                        "id": "r1",
                        "alanHa": 0.64,
                        "kose": [x0 + 40, y0 - 120, x0 + 120, y0 - 40],
                        "kareSayisi": 1,
                        "ucusTarihi": "2026-01-01",
                        "enKotuSinir": 4.0,
                        "uyum": 0.2,
                        "durum": "bekliyor",
                        "zaman": None,
                    },
                    {
                        "id": "r2",
                        "alanHa": 0.64,
                        "kose": [x0 + 280, y0 - 360, x0 + 360, y0 - 280],
                        "kareSayisi": 1,
                        "ucusTarihi": "2026-01-01",
                        "enKotuSinir": 4.0,
                        "uyum": 0.3,
                        "durum": "bekliyor",
                        "zaman": None,
                    },
                ],
                "kayitlar": [],
                "atif": [],
            }
        ),
        encoding="utf-8",
    )

    # Ucus verisi
    boyut = 1400 if drone_buyuk else 200
    drone_rgb = rng.integers(40, 200, (boyut, boyut, 3), dtype=np.uint8)
    drone = Raster(rgb=drone_rgb, maske=np.ones((boyut, boyut), dtype=bool), x0=x0, y0=y0, gsd=1.0, epsg=32636)
    izgara.yaz(paket / "ucus/drone.tif", drone)
    (paket / "ucus/bilgi.json").write_text(json.dumps({"cift": "sinama", "halkalar": HALKA}), encoding="utf-8")

    return paket, arayuz, motor_harita


class SahteMotor:
    """kapali_dongu.ucus icin sahte konum motoru."""

    def __init__(self, hata_adimi: int | None = None, std_artisi: float = 0.0) -> None:
        self.hata_adimi = hata_adimi
        self.std_artisi = std_artisi
        self.adim = 0
        self.std = 3.0
        self.k = np.zeros(2)

    def baslat(self, bas: np.ndarray, std_m: float) -> None:
        self.k = np.array(bas, dtype=float)
        self.std = 3.0
        self.adim = 0

    def kare(self, kare: np.ndarray, olcum: dict[str, Any]) -> dict[str, Any]:
        self.adim += 1
        if self.hata_adimi is not None and self.adim == self.hata_adimi:
            raise RuntimeError("Sahte motor hatasi")
        self.k += [olcum["artim_e"], olcum["artim_n"]]
        self.std += self.std_artisi
        return {
            "filtre": {"e": float(self.k[0]), "n": float(self.k[1]), "std_m": self.std, "kalan_yol_m": 480.0},
            "olcum": {"konum": None, "p": 0.0, "pl_m": None, "sure_ms": 2.5, "adaylar": []},
        }


def _sunucu_baslat(
    paket: Path,
    arayuz: Path,
    motor_harita: Path,
    tanimla=None,
    motor_fabrikasi=None,
    motor_saglik=None,
    hiz: float = 100.0,
):
    if tanimla is None:

        def tanimla(parcalar):
            v = np.zeros((len(parcalar), 768), dtype=np.float32)
            v[:, 1] = 1.0
            return v

    sunucu = sunucu_kur(
        paket=paket,
        arayuz=arayuz,
        motor="http://127.0.0.1:9",
        motor_harita=motor_harita,
        modeller=motor_harita,
        adres="127.0.0.1",
        port=0,
        hiz=hiz,
        tanimla=tanimla,
        motor_fabrikasi=motor_fabrikasi or (lambda _h: SahteMotor()),
        motor_saglik=motor_saglik or (lambda: True),
    )
    ip = threading.Thread(target=sunucu.serve_forever, daemon=True)
    ip.start()
    adres = f"http://127.0.0.1:{sunucu.server_port}"
    return sunucu, adres


def test_onarim_hazirla_geri_al_ve_kalicilik(tmp_path: Path):
    paket, _, motor_harita = _sentetik_paket_kur(tmp_path)
    cagri_sayilari: list[int] = []

    def sahte_tanimla(parcalar):
        cagri_sayilari.append(len(parcalar))
        v = np.zeros((len(parcalar), 768), dtype=np.float32)
        v[:, 1] = 1.0
        return v

    onarimlar = Onarimlar(paket, motor_harita, sahte_tanimla)
    onarimlar.karar_ver("r1", "onaylandi")
    hedef = onarimlar.hazirla()

    eski_img = resim.oku(paket / "motor/eski/harita.png")
    yeni_img = resim.oku(hedef / "harita.png")
    etiket = np.load(paket / "bolgeler.npz")["etiket"]

    # Pikseller yalniz bolge 1 icinde degismeli
    degisen = np.any(yeni_img != eski_img, axis=2)
    assert np.any(degisen)
    assert not np.any(degisen & (etiket != 1))

    # Tanimlayicilar yalniz degisen piksellere dokunan karolarda yenilenmeli
    eski_t = np.fromfile(paket / "motor/eski/tanimlar.bin", dtype="<f4").reshape(-1, 768)
    yeni_t = np.fromfile(hedef / "tanimlar.bin", dtype="<f4").reshape(-1, 768)
    degisen_karo = np.any(yeni_t != eski_t, axis=1)
    assert int(degisen_karo.sum()) == cagri_sayilari[0]
    assert 0 < cagri_sayilari[0] < len(eski_t)

    # onarilmis.jpg eski.jpg ile ayni boyutta olmali
    eski_jpg = resim.oku(paket / "harita/eski.jpg")
    onar_jpg = resim.oku(next(motor_harita.glob("onarilmis-*.jpg")))
    assert onar_jpg is not None and onar_jpg.shape == eski_jpg.shape

    if os.name == "posix":  # motor kapta baska kullaniciyla okur
        assert hedef.stat().st_mode & 0o055 == 0o055

    # Ayni onay kumesi icin ikinci hazirla() atlanmali
    onarimlar.hazirla()
    assert len(cagri_sayilari) == 1

    # Yeniden baslatma kaliciligi
    onarimlar2 = Onarimlar(paket, motor_harita, sahte_tanimla)
    r1 = next(o for o in onarimlar2.listele() if o["id"] == "r1")
    assert r1["durum"] == "onaylandi"
    assert r1["zaman"] is not None

    # Geri alinca harita.png eski piksellerle birebir ayni olmali
    onarimlar2.karar_ver("r1", "geri_alindi")
    onarimlar2.hazirla()
    geri_img = resim.oku(motor_harita / "onarilmis/harita.png")
    geri_t = np.fromfile(motor_harita / "onarilmis/tanimlar.bin", dtype="<f4").reshape(-1, 768)
    assert np.array_equal(geri_img, eski_img)
    assert np.array_equal(geri_t, eski_t)


def test_http_statik_yol_gecisi_origin_ve_onarim_kurallari(tmp_path: Path):
    paket, arayuz, motor_harita = _sentetik_paket_kur(tmp_path)
    sunucu, adres = _sunucu_baslat(paket, arayuz, motor_harita)
    try:
        # Statik ve baslik denetimleri
        r = requests.get(f"{adres}/alt/", timeout=5)
        assert r.status_code == 200 and "alt" in r.text

        r_js = requests.get(f"{adres}/_next/static/uyg.js", timeout=5)
        assert r_js.status_code == 200
        assert "javascript" in r_js.headers["Content-Type"]
        assert "immutable" in r_js.headers["Cache-Control"]

        r_paket = requests.get(f"{adres}/veri/paket.json", timeout=5)
        assert r_paket.status_code == 200
        assert r_paket.headers["Cache-Control"] == "no-store"

        r_head = requests.head(f"{adres}/veri/paket.json", timeout=5)
        assert r_head.status_code == 200 and r_head.content == b""

        r_yok = requests.get(f"{adres}/olmayan", timeout=5)
        assert r_yok.status_code == 404 and "yok" in r_yok.text

        # Yol gecisi ve gizli dosya korumalari (ham HTTP baglantisi ile)
        for saldiri in ("/veri/../guven.json", "/veri/%2e%2e/guven.json", "/veri/taban.tif", "/veri/bolgeler.npz"):
            bag = http.client.HTTPConnection("127.0.0.1", sunucu.server_port, timeout=5)
            bag.request("GET", saldiri)
            yanit = bag.getresponse()
            yanit.read()
            bag.close()
            assert yanit.status == 404, f"Beklenen 404: {saldiri}"

        # geri_alindi kurali ve dogrulamalar
        assert requests.post(f"{adres}/api/onarimlar/r1", json={"durum": "geri_alindi"}, timeout=5).status_code == 409
        assert (
            requests.post(f"{adres}/api/onarimlar/bilinmeyen", json={"durum": "onaylandi"}, timeout=5).status_code
            == 404
        )
        assert requests.post(f"{adres}/api/onarimlar/r1", json={"durum": "bozuk"}, timeout=5).status_code == 400
        assert requests.post(f"{adres}/api/onarimlar/r1", json={"durum": "onaylandi"}, timeout=5).status_code == 200
        assert requests.post(f"{adres}/api/onarimlar/r1", json={"durum": "geri_alindi"}, timeout=5).status_code == 200

        # Onaysiz onarilmis ucus reddi
        r_ucus = requests.post(f"{adres}/api/ucus", json={"haritaId": "onarilmis"}, timeout=5)
        assert r_ucus.status_code == 409
        assert r_ucus.json()["hata"] == "Önce en az bir onarımı onaylayın."

        # Yabanci Origin reddi (POST ve DELETE)
        r_orig_post = requests.post(
            f"{adres}/api/onarimlar/r1",
            json={"durum": "onaylandi"},
            headers={"Origin": "http://saldirgan.example"},
            timeout=5,
        )
        assert r_orig_post.status_code == 403

        r_orig_del = requests.delete(
            f"{adres}/api/ucus",
            headers={"Origin": "http://saldirgan.example"},
            timeout=5,
        )
        assert r_orig_del.status_code == 403

        # Ayni Origin kabul edilir
        r_ok = requests.delete(f"{adres}/api/ucus", headers={"Origin": adres}, timeout=5)
        assert r_ok.status_code == 200
    finally:
        sunucu.ucus.kapat()
        sunucu.shutdown()
        sunucu.server_close()


def test_sse_ucus_ortasinda_baglanma_eksiksiz_ve_tekrarsiz(tmp_path: Path):
    paket, arayuz, motor_harita = _sentetik_paket_kur(tmp_path, drone_buyuk=True)
    sunucu, adres = _sunucu_baslat(paket, arayuz, motor_harita, hiz=30.0)
    try:
        ilk_adimlar_hazir = threading.Event()
        istemci1_adimlar: list[int] = []
        istemci2_adimlar: list[int] = []
        istemci2_bitti = threading.Event()

        def dinle(hedef: list[int], hazir_isareti: threading.Event | None, bitti_isareti: threading.Event | None):
            with requests.get(f"{adres}/api/akis", stream=True, timeout=15) as r:
                for satir in r.iter_lines(decode_unicode=True):
                    if not satir or not satir.startswith("data: "):
                        continue
                    m = json.loads(satir[6:])
                    if m["tur"] == "durum" and m["kayit"] is not None:
                        hedef.clear()
                        hedef.extend(a["no"] for a in m["kayit"]["adimlar"])
                    elif m["tur"] == "adim":
                        hedef.append(m["adim"]["no"])
                        if hazir_isareti is not None and len(hedef) >= 3:
                            hazir_isareti.set()
                    elif m["tur"] == "bitti":
                        if bitti_isareti is not None:
                            bitti_isareti.set()
                        break

        t1 = threading.Thread(target=dinle, args=(istemci1_adimlar, ilk_adimlar_hazir, None), daemon=True)
        t1.start()
        time.sleep(0.05)

        r = requests.post(f"{adres}/api/ucus", json={"haritaId": "eski", "gps": "baska"}, timeout=5)
        assert r.status_code == 400
        r = requests.post(f"{adres}/api/ucus", json={"haritaId": "eski", "gps": "kayan"}, timeout=5)
        assert r.status_code == 202 and "id" in r.json()

        assert ilk_adimlar_hazir.wait(timeout=10.0)
        t2 = threading.Thread(target=dinle, args=(istemci2_adimlar, None, istemci2_bitti), daemon=True)
        t2.start()

        assert istemci2_bitti.wait(timeout=15.0)
        t1.join(timeout=5.0)
        t2.join(timeout=5.0)

        assert len(istemci1_adimlar) > 10
        assert istemci2_adimlar == list(range(len(istemci1_adimlar)))
        assert istemci1_adimlar == istemci2_adimlar

        with sunucu.ucus._kilit:
            adimlar = sunucu.ucus._kayit["adimlar"]
        assert all(a["gps"] is not None and a["kalanYol"] == 480 for a in adimlar)

        # Bellekteki kare servisi (480 px genislikte JPEG)
        r_kare = requests.get(f"{adres}/api/kare/0.jpg", timeout=5)
        assert r_kare.status_code == 200
        assert r_kare.headers["Content-Type"] == "image/jpeg"
        img = cv2.imdecode(np.frombuffer(r_kare.content, dtype=np.uint8), cv2.IMREAD_COLOR)
        assert img is not None and img.shape[1] == 480
    finally:
        sunucu.ucus.kapat()
        sunucu.shutdown()
        sunucu.server_close()


def test_ucus_hatasi_sunucuyu_ayakta_tutar(tmp_path: Path):
    paket, arayuz, motor_harita = _sentetik_paket_kur(tmp_path, drone_buyuk=True)
    sunucu, adres = _sunucu_baslat(
        paket,
        arayuz,
        motor_harita,
        motor_fabrikasi=lambda _h: SahteMotor(hata_adimi=2),
        hiz=100.0,
    )
    try:
        bitti_mesaj: dict[str, Any] = {}
        bitti_olayi = threading.Event()

        def dinle():
            with requests.get(f"{adres}/api/akis", stream=True, timeout=10) as r:
                for satir in r.iter_lines(decode_unicode=True):
                    if not satir or not satir.startswith("data: "):
                        continue
                    m = json.loads(satir[6:])
                    if m["tur"] == "bitti":
                        bitti_mesaj.update(m)
                        bitti_olayi.set()
                        break

        t = threading.Thread(target=dinle, daemon=True)
        t.start()
        time.sleep(0.05)

        r = requests.post(f"{adres}/api/ucus", json={"haritaId": "eski"}, timeout=5)
        assert r.status_code == 202
        assert bitti_olayi.wait(timeout=10.0)
        assert bitti_mesaj == {"tur": "bitti", "durum": "motor_koptu"}

        # Sunucu hala saglikli cevap vermeli
        r_saglik = requests.get(f"{adres}/api/saglik", timeout=5)
        assert r_saglik.status_code == 200
        assert r_saglik.json() == {"durum": "hazir", "motor": True}
    finally:
        sunucu.ucus.kapat()
        sunucu.shutdown()
        sunucu.server_close()


def test_adim_cevir_adaysiz_ve_nedenli():
    kare = np.full((120, 160, 3), 128, dtype=np.uint8)
    adim = Adim(
        kayit={"adim": 1, "gercek": [500100.0, 4000100.0], "tahmin": [500102.0, 4000099.0], "std": 5.5},
        kare=kare,
        olcum={"yaw": -math.pi / 2, "pitch": 0.0, "roll": 0.0, "h": 100.0, "artim_e": 10.0, "artim_n": 0.0},
        cevap={
            "filtre": {"e": 500102.0, "n": 4000099.0, "std_m": 5.5},
            "olcum": {"konum": None, "p": 0.0, "pl_m": float("inf"), "sure_ms": 12.3, "adaylar": []},
        },
    )

    model = _sahte_neden_modeli(kullanilir=True)
    sonuc = adim_cevir(adim, 0, [500092.0, 4000099.0], None, model, "/api/kare/0.jpg")
    metin = json.dumps(sonuc, allow_nan=False)
    assert metin
    assert sonuc["sinir"] is None
    assert sonuc["konum"] is None
    assert sonuc["eslesme"] == 0
    assert sonuc["yon"] == pytest.approx(270.0)
    assert sonuc["neden"] == SINIFLAR[0]
    assert set(sonuc["nedenler"]) == set(SINIFLAR)

    # Kucuk sinirda neden hesaplanmamali
    adim.cevap["olcum"]["pl_m"] = 10.0
    adim.cevap["olcum"]["konum"] = {"e": 500101.0, "n": 4000100.0, "h": 100.0, "yaw": 0.0}
    adim.cevap["olcum"]["adaylar"] = [
        {
            "e": 500100.0,
            "n": 4000100.0,
            "skor": 0.9,
            "eslesme": 40,
            "konum": {
                "e": 500101.0,
                "n": 4000100.0,
                "h": 100.0,
                "yaw": 0.0,
                "ic": 22,
                "ic_orani": 0.55,
                "rms": 1.2,
                "yayilim": 0.4,
            },
        }
    ]
    sonuc_iyi = adim_cevir(adim, 1, [500092.0, 4000099.0], None, model, "/api/kare/1.jpg")
    assert sonuc_iyi["sinir"] == 10.0
    assert sonuc_iyi["eslesme"] == 22
    assert sonuc_iyi["konum"] == [500101.0, 4000100.0]
    assert sonuc_iyi["neden"] is None
    assert sonuc_iyi["nedenler"] == {}


def test_ucus_basladigini_harita_yuklenmeden_duyurur(tmp_path: Path):
    """Harita yuklenirken ekran bekleme durumuna gecebilsin: ilk mesaj bos kayitla 'ucuyor' olmali."""
    paket, arayuz, motor_harita = _sentetik_paket_kur(tmp_path, drone_buyuk=True)
    birak = threading.Event()

    def yavas_fabrika(_h):
        birak.wait(timeout=10.0)
        return SahteMotor()

    sunucu, adres = _sunucu_baslat(paket, arayuz, motor_harita, motor_fabrikasi=yavas_fabrika)
    try:
        with requests.get(f"{adres}/api/akis", stream=True, timeout=3) as r:
            satirlar = (json.loads(s[6:]) for s in r.iter_lines(decode_unicode=True) if s and s.startswith("data: "))
            assert next(satirlar)["hal"] == "bos"
            assert requests.post(f"{adres}/api/ucus", json={"haritaId": "eski"}, timeout=5).status_code == 202
            assert next(satirlar) == {"tur": "durum", "hal": "ucuyor", "kayit": None}
            birak.set()
            sonraki = next(satirlar)
            assert sonraki["tur"] == "durum" and sonraki["kayit"]["adimlar"] == []
    finally:
        birak.set()
        sunucu.ucus.kapat()
        sunucu.shutdown()
        sunucu.server_close()


def test_disa_aktarma_onay_ister_ve_uydu_pikseli_icermez(tmp_path: Path):
    paket, arayuz, motor_harita = _sentetik_paket_kur(tmp_path)
    sunucu, adres = _sunucu_baslat(paket, arayuz, motor_harita)
    try:
        kok = f"{adres}/api/disa-aktar"
        r = requests.get(f"{kok}/degisen-alanlar.geojson", timeout=10)
        assert r.ok and "attachment" in r.headers["Content-Disposition"]
        assert [f["properties"]["karar"] for f in r.json()["features"]] == ["bekliyor", "bekliyor"]
        assert requests.get(f"{kok}/onarim.tif", timeout=10).status_code == 409
        assert requests.get(f"{kok}/paket.json", timeout=10).status_code == 404

        assert requests.post(f"{adres}/api/onarimlar/r1", json={"durum": "onaylandi"}, timeout=10).ok
        with rasterio.open(io.BytesIO(requests.get(f"{kok}/onarim.tif", timeout=10).content)) as d:
            rgb, maske = d.read(), d.dataset_mask() > 0
            sol, alt, sag, ust = d.bounds
        assert maske.any() and not rgb[:, ~maske].any()
        assert sol >= 500039 and ust <= 4000361 and sag <= 500121 and alt >= 4000279  # yalniz onaylanan alan
        assert requests.get(f"{kok}/onarim.json", timeout=10).json()["acquisition_start"] == "2026-01-01"
    finally:
        sunucu.ucus.kapat()
        sunucu.shutdown()
        sunucu.server_close()


def test_baska_bolgenin_onayi_ve_resmi_kullanilmaz(tmp_path: Path):
    """Ortak alan baska bir pakette kalmis olabilir; onarim kimlikleri her pakette ayni."""
    paket, _, motor_harita = _sentetik_paket_kur(tmp_path)
    motor_harita.mkdir(parents=True, exist_ok=True)
    baska = [{"id": "r1", "kose": [0, 0, 1, 1], "durum": "onaylandi", "zaman": "2026-01-01T00:00:00Z"}]
    (motor_harita / "durum.json").write_text(json.dumps(baska), encoding="utf8")
    (motor_harita / "onarilmis-baska.jpg").write_bytes(b"baska bolge")
    onarimlar = Onarimlar(paket, motor_harita, lambda parcalar: np.zeros((len(parcalar), 768), np.float32))
    assert not onarimlar.onayli_var_mi()
    onarimlar.karar_ver("r1", "onaylandi")
    assert onarimlar.onarilmis_goruntu_yolu() == paket / "harita/eski.jpg"


def test_onnxruntime_yuklenirken_kullanim_bilgisi_gonderimi_kapalidir() -> None:
    """Kutuphane ortam degiskenine baslarken bakar; sonradan kapatmak gec kalir."""
    kod = """
import os, sys
os.environ.pop("ORT_DISABLE_TELEMETRY", None)
class Bak:
    def find_spec(self, ad, yol=None, hedef=None):
        if ad == "onnxruntime":
            print("deger", os.environ.get("ORT_DISABLE_TELEMETRY"))
sys.meta_path.insert(0, Bak())
import demo_sunucu
"""
    betikler = Path(__file__).resolve().parents[1] / "scripts"
    s = subprocess.run([sys.executable, "-c", kod], cwd=betikler, capture_output=True, text=True, timeout=60)
    assert s.returncode == 0, s.stderr
    assert s.stdout.split() == ["deger", "1"]
