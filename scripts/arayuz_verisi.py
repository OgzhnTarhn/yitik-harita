"""Arayuz sunucusu icin demo veri paketini ve kayitli ucuslari olusturur.

Kullanim:
    python scripts/arayuz_verisi.py CIFT CIKTI [--guven FILE] [--neden FILE] [--dizin FILE.npz] [--ad AD] [--atif METIN]
    python scripts/arayuz_verisi.py --kayit CIKTI HARITA_ID --motor http://127.0.0.1:8090 [--no 0] [--id AD]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cift_referansi import CIFTLER, zinciri_tasi
from motor_harita import donustur
from yitik import aday, izgara, kilit, onarim, resim
from yitik.izgara import Raster
from yitik.neden import NedenModeli
from yitik.onarim import OnarimKatmani

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "veri" / "gelistirme"
SONUC_ONARIM = KOK / "veri" / "sonuc" / "onarim"
ONNX_KLASOR = KOK / "veri" / "onnx"

PAY_M = 250.0
UCUS_PAY_M = 150.0  # kare yaricapi ve durma siniri kadar sapma goruntunun icinde kalsin
KAPAMA_M = 10.0
BOLME_HA = 6.0
IZGARA_M = 200.0
GECIS_M = 1.5
GECERSIZ_RENK = (225, 224, 218)
HARITA_EN_UZUN_PX = 2400
PAKET_KALITE = 92  # pakete giren GeoTIFF'lerin JPEG kalitesi; paket git'e girdigi icin kucuk tutulur
HARITA_KALITE = 85
KARE_GENISLIK_PX = 480
KARE_KALITE = 80
UYARI_METNI = "Simülasyon: kareler ikinci uçuşun mozaiğinden üretildi, gerçek uçuş değildir."


def json_yaz(yol: Path, veri: Any) -> None:
    """Veriyi NaN veya Inf icermeden gecerli JSON olarak atomik bicimde yazar."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    metin = json.dumps(veri, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    gecici = yol.with_name(yol.name + ".tmp")
    gecici.write_text(metin, encoding="utf-8")
    try:
        os.replace(gecici, yol)
    except PermissionError:
        yol.write_text(metin, encoding="utf-8")
        gecici.unlink(missing_ok=True)


def sakli_denetle(hazirlik_veri: dict[str, Any], yol: Path | None = None) -> None:
    """Bolgenin sakli test verisi olmadigini kilit ve hazirlik alanlariyla dogrular."""
    if yol is not None:
        kilit.denetle(yol)
    if hazirlik_veri.get("sakli"):
        raise kilit.SakliVeriHatasi("Sakli test bolgesi icin demo paketi olusturulamaz.")
    rol = str(hazirlik_veri.get("rol", "")).lower()
    if rol in {"sakli", "test", "sinama"} or "sakli" in rol:
        raise kilit.SakliVeriHatasi(f"Sakli rol engellendi: {rol}")
    for alan in ("bolge", "grup", "olay"):
        deger = str(hazirlik_veri.get(alan, "")).lower()
        if "turkey-earthquake" in deger or deger.startswith("tr-"):
            raise kilit.SakliVeriHatasi(f"Sakli bolge engellendi: {deger}")


def kesim_penceresi(raster: Raster, sinir: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    """Verilen dunya sinirlari icin (r0, r1, c0, c1) tam piksel penceresini dondurur."""
    xmin, ymin, xmax, ymax = sinir
    h, w = raster.rgb.shape[:2]
    c0 = max(0, min(w, int(math.floor((xmin - raster.x0) / raster.gsd))))
    c1 = max(c0, min(w, int(math.ceil((xmax - raster.x0) / raster.gsd))))
    r0 = max(0, min(h, int(math.floor((raster.y0 - ymax) / raster.gsd))))
    r1 = max(r0, min(h, int(math.ceil((raster.y0 - ymin) / raster.gsd))))
    return r0, r1, c0, c1


def raster_kes(raster: Raster, sinir: tuple[float, float, float, float]) -> Raster:
    """Rasteri tam piksel penceresiyle kesip kopyalanmis alt raster dondurur."""
    r0, r1, c0, c1 = kesim_penceresi(raster, sinir)
    return Raster(
        rgb=raster.rgb[r0:r1, c0:c1].copy(),
        maske=raster.maske[r0:r1, c0:c1].copy(),
        x0=raster.x0 + c0 * raster.gsd,
        y0=raster.y0 - r0 * raster.gsd,
        gsd=raster.gsd,
        epsg=raster.epsg,
    )


def katman_kes(katman: OnarimKatmani, sinir: tuple[float, float, float, float]) -> OnarimKatmani:
    """Onarim katmanini taban rasterle ayni tam piksel penceresinden tutarli bicimde keser."""
    taban = katman._taban
    r0, r1, c0, c1 = kesim_penceresi(taban, sinir)
    yeni_taban = Raster(
        rgb=taban.rgb[r0:r1, c0:c1].copy(),
        maske=taban.maske[r0:r1, c0:c1].copy(),
        x0=taban.x0 + c0 * taban.gsd,
        y0=taban.y0 - r0 * taban.gsd,
        gsd=taban.gsd,
        epsg=taban.epsg,
    )
    yeni = OnarimKatmani(yeni_taban)
    yeni._rgb = katman._rgb[r0:r1, c0:c1].copy()
    yeni._yama_indeks = katman._yama_indeks[r0:r1, c0:c1].copy()
    yeni._kayitlar = list(katman._kayitlar)
    return yeni


def gecerli_sinir(raster: Raster) -> tuple[float, float, float, float]:
    """Rasterin gecerli maske piksellerini saran dis dunya sinirini dondurur."""
    satir, sutun = np.nonzero(raster.maske)
    if len(satir) == 0:
        raise ValueError("Raster icinde gecerli piksel yok.")
    r0, r1 = int(satir.min()), int(satir.max()) + 1
    c0, c1 = int(sutun.min()), int(sutun.max()) + 1
    xmin = raster.x0 + c0 * raster.gsd
    xmax = raster.x0 + c1 * raster.gsd
    ymax = raster.y0 - r0 * raster.gsd
    ymin = raster.y0 - r1 * raster.gsd
    return (xmin, ymin, xmax, ymax)


def _komsu_grafi(etiket: np.ndarray) -> dict[int, dict[int, int]]:
    """Komsu etiketler arasindaki 4-baglantili paylasilan sinir uzunluklarini cikarir."""
    graf: dict[int, dict[int, int]] = {}
    for a, b in ((etiket[:, :-1], etiket[:, 1:]), (etiket[:-1, :], etiket[1:, :])):
        farkli = (a != b) & (a > 0) & (b > 0)
        if not np.any(farkli):
            continue
        u = a[farkli].astype(np.int64)
        v = b[farkli].astype(np.int64)
        lo = np.minimum(u, v)
        hi = np.maximum(u, v)
        anahtar = (lo << 32) | hi
        tekil, adet = np.unique(anahtar, return_counts=True)
        for k, s in zip(tekil.tolist(), adet.tolist(), strict=True):
            x, y = k >> 32, k & 0xFFFFFFFF
            graf.setdefault(x, {})[y] = graf.get(x, {}).get(y, 0) + s
            graf.setdefault(y, {})[x] = graf.get(y, {}).get(x, 0) + s
    return graf


def _etiket_birlestir(
    kaynak: int,
    hedef: int,
    alan: dict[int, float],
    graf: dict[int, dict[int, int]],
    esleme: dict[int, int],
) -> None:
    """Kaynak etiketi hedef etikete birlestirir (hedef == 0 ise siler)."""
    komsular = graf.pop(kaynak, {})
    for nb, agirlik in komsular.items():
        if nb in graf:
            graf[nb].pop(kaynak, None)
        if hedef > 0 and nb != hedef:
            graf.setdefault(hedef, {})[nb] = graf.get(hedef, {}).get(nb, 0) + agirlik
            graf.setdefault(nb, {})[hedef] = graf.get(nb, {}).get(hedef, 0) + agirlik
    if hedef > 0:
        alan[hedef] += alan[kaynak]
    del alan[kaynak]
    for ilk, mevcut in list(esleme.items()):
        if mevcut == kaynak:
            esleme[ilk] = hedef


def bolgele(
    katman_maske: np.ndarray,
    gsd: float,
    en_az_ha: float = 0.3,
    en_cok: int = 12,
) -> np.ndarray:
    """Onarilan maskeyi operatorun degerlendirebilecegi deterministik bolgelere ayirir."""
    maske = np.asarray(katman_maske, dtype=bool)
    h, w = maske.shape
    if h == 0 or w == 0 or not np.any(maske):
        return np.zeros((h, w), dtype=np.int16)

    piksel_ha = (float(gsd) ** 2) / 1e4
    cek_boy = max(1, int(round(KAPAMA_M / gsd)))
    if cek_boy % 2 == 0:
        cek_boy += 1
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (cek_boy, cek_boy))
    kapali = cv2.morphologyEx(maske.astype(np.uint8), cv2.MORPH_CLOSE, cekirdek) > 0

    n_bilesen, bilesen = cv2.connectedComponents(kapali.astype(np.uint8), connectivity=8)
    izgara_px = max(1, int(round(IZGARA_M / gsd)))

    ham = np.zeros((h, w), dtype=np.int32)
    sonraki_id = 1
    for cid in range(1, n_bilesen):
        cm = bilesen == cid
        alan_ha = float(np.count_nonzero(cm & maske)) * piksel_ha
        if alan_ha <= 0.0:
            continue
        if alan_ha <= BOLME_HA:
            ham[cm] = sonraki_id
            sonraki_id += 1
            continue

        satir, sutun = np.nonzero(cm)
        r0, r1 = int(satir.min()), int(satir.max()) + 1
        c0, c1 = int(sutun.min()), int(sutun.max()) + 1
        ny = max(1, int(math.ceil((r1 - r0) / izgara_px)))
        nx = max(1, int(math.ceil((c1 - c0) / izgara_px)))
        r_sinir = np.linspace(r0, r1, ny + 1, dtype=int)
        c_sinir = np.linspace(c0, c1, nx + 1, dtype=int)
        for iy in range(ny):
            for ix in range(nx):
                ra, rb = int(r_sinir[iy]), int(r_sinir[iy + 1])
                ca, cb = int(c_sinir[ix]), int(c_sinir[ix + 1])
                hucre = cm[ra:rb, ca:cb]
                if not np.any(hucre):
                    continue
                n_alt, alt = cv2.connectedComponents(hucre.astype(np.uint8), connectivity=8)
                for aid in range(1, n_alt):
                    ham[ra:rb, ca:cb][alt == aid] = sonraki_id
                    sonraki_id += 1

    if sonraki_id == 1:
        return np.zeros((h, w), dtype=np.int16)

    # Onarilan piksellere gore her parcanin alanini hesapla
    onarilan_etiket = ham[maske]
    sayim = np.bincount(onarilan_etiket, minlength=sonraki_id)
    alan: dict[int, float] = {i: float(sayim[i]) * piksel_ha for i in range(1, sonraki_id)}
    graf = _komsu_grafi(ham)
    esleme = {i: i for i in range(1, sonraki_id)}

    while True:
        kucukler = [k for k, a in alan.items() if a < en_az_ha]
        if not kucukler:
            break
        k = min(kucukler, key=lambda x: (alan[x], x))
        komsular = graf.get(k, {})
        if komsular:
            hedef = max(komsular.items(), key=lambda kv: (kv[1], alan[kv[0]], -kv[0]))[0]
        else:
            hedef = 0
        _etiket_birlestir(k, hedef, alan, graf, esleme)

    while len(alan) > en_cok:
        komsulu = [k for k in alan if graf.get(k)]
        if komsulu:
            k = min(komsulu, key=lambda x: (alan[x], x))
            hedef = max(graf[k].items(), key=lambda kv: (kv[1], alan[kv[0]], -kv[0]))[0]
        else:
            k = min(alan, key=lambda x: (alan[x], x))
            hedef = 0
        _etiket_birlestir(k, hedef, alan, graf, esleme)

    tablo = np.zeros(sonraki_id, dtype=np.int32)
    for ilk, hedef in esleme.items():
        tablo[ilk] = hedef
    etiket = tablo[ham]
    etiket[~maske] = 0

    kalan = [int(k) for k in np.unique(etiket) if k > 0]
    if not kalan:
        return np.zeros((h, w), dtype=np.int16)

    # Kuzeyden guneye (satir artar), sonra batidan doguya (sutun artar) sirala
    sira_anahtar: list[tuple[int, int, float, float, int]] = []
    for k in kalan:
        satir, sutun = np.nonzero(etiket == k)
        sira_anahtar.append((int(satir.min()), int(sutun.min()), float(satir.mean()), float(sutun.mean()), k))
    sira_anahtar.sort()

    sonuc_tablo = np.zeros(sonraki_id, dtype=np.int16)
    for yeni_no, (_, _, _, _, eski_k) in enumerate(sira_anahtar, start=1):
        sonuc_tablo[eski_k] = yeni_no
    return sonuc_tablo[etiket]


def onarim_listesi(katman: OnarimKatmani, etiket: np.ndarray, ucus_tarihi: str) -> list[dict[str, Any]]:
    """Bolgelenmis onarim katmani icin paket.json onarimlar listesini uretir."""
    taban = katman._taban
    h, w = etiket.shape
    piksel_ha = (taban.gsd**2) / 1e4
    arama_px = max(1, int(math.ceil(3.0 / taban.gsd)))
    kayitlar = katman.kayitlar
    sonuc: list[dict[str, Any]] = []

    en_buyuk = int(etiket.max()) if etiket.size else 0
    for k in range(1, en_buyuk + 1):
        m = etiket == k
        satir, sutun = np.nonzero(m)
        if len(satir) == 0:
            continue
        r0, r1 = int(satir.min()), int(satir.max()) + 1
        c0, c1 = int(sutun.min()), int(sutun.max()) + 1
        xmin = taban.x0 + c0 * taban.gsd
        xmax = taban.x0 + c1 * taban.gsd
        ymax = taban.y0 - r0 * taban.gsd
        ymin = taban.y0 - r1 * taban.gsd

        yama_idx = np.unique(katman._yama_indeks[m])
        yama_idx = yama_idx[yama_idx >= 0]
        pl_list = [kayitlar[int(i)].pl_m for i in yama_idx if math.isfinite(kayitlar[int(i)].pl_m)]
        en_kotu_sinir = round(float(max(pl_list)), 2) if pl_list else 999.0

        pr0, pr1 = max(0, r0 - arama_px), min(h, r1 + arama_px)
        pc0, pc1 = max(0, c0 - arama_px), min(w, c1 + arama_px)
        m_kutu = m[pr0:pr1, pc0:pc1] & taban.maske[pr0:pr1, pc0:pc1]
        skor, hmask = onarim.degisim_haritasi(
            katman._rgb[pr0:pr1, pc0:pc1],
            taban.rgb[pr0:pr1, pc0:pc1],
            m_kutu,
            taban.gsd,
        )
        if not np.any(hmask):
            skor, hmask = onarim.degisim_haritasi(
                katman._rgb[pr0:pr1, pc0:pc1],
                taban.rgb[pr0:pr1, pc0:pc1],
                m_kutu,
                taban.gsd,
                hucre_m=max(4.0, taban.gsd * 4.0),
            )
        if np.any(hmask):
            uyum = round(float(np.clip(1.0 - float(skor[hmask].mean()), 0.0, 1.0)), 3)
        else:
            uyum = 0.0

        sonuc.append(
            {
                "id": f"o{k}",
                "alanHa": round(float(len(satir)) * piksel_ha, 3),
                "kose": [round(xmin, 2), round(ymin, 2), round(xmax, 2), round(ymax, 2)],
                "kareSayisi": int(len(yama_idx)),
                "ucusTarihi": ucus_tarihi,
                "enKotuSinir": en_kotu_sinir,
                "uyum": uyum,
                "durum": "bekliyor",
                "zaman": None,
            }
        )
    return sonuc


def bolge_birlesik(katman: OnarimKatmani, etiket: np.ndarray) -> Raster:
    """Taban harita uzerine etiket > 0 olan tum onarim bolgelerini harmanlayarak uygular."""
    taban = katman._taban
    aktif = etiket > 0
    if not np.any(aktif):
        return Raster(
            rgb=taban.rgb.copy(),
            maske=taban.maske.copy(),
            x0=taban.x0,
            y0=taban.y0,
            gsd=taban.gsd,
            epsg=taban.epsg,
        )
    uzaklik_m = cv2.distanceTransform(aktif.astype(np.uint8), cv2.DIST_L2, 5) * float(taban.gsd)
    agirlik = np.clip(uzaklik_m / GECIS_M, 0.0, 1.0).astype(np.float32)
    agirlik = np.where(aktif & (~taban.maske), 1.0, agirlik)
    w3 = agirlik[..., None]
    karisim = np.rint(katman._rgb.astype(np.float32) * w3 + taban.rgb.astype(np.float32) * (1.0 - w3))
    sonuc_rgb = np.where(aktif[..., None], np.clip(karisim, 0, 255).astype(np.uint8), taban.rgb)
    return Raster(
        rgb=sonuc_rgb,
        maske=taban.maske | aktif,
        x0=taban.x0,
        y0=taban.y0,
        gsd=taban.gsd,
        epsg=taban.epsg,
    )


def goruntu_yaz(raster: Raster, yol: Path, en_uzun: int = HARITA_EN_UZUN_PX, kalite: int = HARITA_KALITE) -> None:
    """Rasteri gecersiz pikselleri notr gri yaparak en uzun kenari sinirli JPEG olarak yazar."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    rgb = raster.rgb.copy()
    rgb[~raster.maske] = GECERSIZ_RENK
    h, w = rgb.shape[:2]
    if max(h, w) > en_uzun:
        olcek = en_uzun / float(max(h, w))
        rgb = cv2.resize(rgb, (max(1, int(round(w * olcek))), max(1, int(round(h * olcek)))), cv2.INTER_AREA)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    resim.yaz(yol, bgr, kalite)


def _dino_onnx_yap(model_klasor: Path) -> Any:
    """demo_sunucu.DinoOnnx sinifini tembel yukleyip ornegini dondurur."""
    import demo_sunucu

    return demo_sunucu.DinoOnnx(model_klasor / "dino.onnx")


def _motor_harita_yaz(taban: Raster, taban_yol: Path, cikti_klasor: Path, dizin_yol: Path | None) -> None:
    """motor/eski klasorunu verilen npz dizini veya ONNX DINO ile olusturur."""
    if dizin_yol is not None:
        donustur(taban_yol, dizin_yol, cikti_klasor, sinir=taban.sinir)
        return
    tanimlayici = _dino_onnx_yap(ONNX_KLASOR)
    dizin = aday.HaritaDizini(taban, tanimlayici)
    with tempfile.TemporaryDirectory() as gecici:
        gecici_npz = Path(gecici) / "dizin.npz"
        dizin.kaydet(gecici_npz)
        donustur(taban_yol, gecici_npz, cikti_klasor, sinir=taban.sinir)


def paket_kur(
    cift: str,
    cikti: Path,
    ad: str | None = None,
    atif: list[str] | None = None,
    guven_yol: Path | None = None,
    neden_yol: Path | None = None,
    dizin_yol: Path | None = None,
    veri_klasor: Path = VERI,
    sonuc_klasor: Path = SONUC_ONARIM,
) -> Path:
    """Bir onarim cifti icin sunucunun okuyacagi demo paket klasorunu olusturur."""
    if cift not in CIFTLER:
        raise ValueError(f"Bilinmeyen cift: {cift}")
    bolge_a, bolge_b = CIFTLER[cift]

    ha_yol = veri_klasor / bolge_a / "hazirlik.json"
    hb_yol = veri_klasor / bolge_b / "hazirlik.json"
    hazirlik_a = json.loads(Path(kilit.denetle(ha_yol)).read_text(encoding="utf-8"))
    hazirlik_b = json.loads(Path(kilit.denetle(hb_yol)).read_text(encoding="utf-8"))
    sakli_denetle(hazirlik_a, ha_yol)
    sakli_denetle(hazirlik_b, hb_yol)

    referans_veri = json.loads((sonuc_klasor / cift / "referans.json").read_text(encoding="utf-8"))
    halkalar = referans_veri["halkalar"]
    if not halkalar:
        raise ValueError(f"{cift}: ikinci ucusun referans halkalari bos.")

    drone_b = izgara.oku(veri_klasor / bolge_b / "drone.tif")
    # Paket yalniz ilk ucusun cevresini tasir: rota orada kurulur, gerisi kullanilmaz
    import kapali_dongu

    alan = kapali_dongu.rota_alani(drone_b, halkalar, izgara.oku(veri_klasor / bolge_a / "drone.tif"))
    if not alan.any():
        raise ValueError(f"{cift}: iki ucusun ortak alani yok.")
    eski_harita = izgara.oku(veri_klasor / bolge_a / "harita_eski.tif")
    return paket_yaz(
        cikti,
        cift,
        OnarimKatmani.yukle(sonuc_klasor / cift / "katman", eski_harita),
        drone_b,
        alan,
        halkalar,
        tarihler={
            "eski": str(hazirlik_a["haritalar"]["eski"]["tarih"]),
            "ucus1": str(hazirlik_a["drone_tarihi"]),
            "ucus2": str(hazirlik_b["drone_tarihi"]),
        },
        ad=ad,
        atif=atif,
        guven_yol=guven_yol,
        neden_yol=neden_yol,
        dizin_yol=dizin_yol,
    )


def paket_yaz(
    cikti: Path,
    cift: str,
    katman_tam: OnarimKatmani,
    drone_b: Raster,
    alan: np.ndarray,
    halkalar: list[dict[str, Any]],
    tarihler: dict[str, str],
    ad: str | None = None,
    atif: list[str] | None = None,
    guven_yol: Path | None = None,
    neden_yol: Path | None = None,
    dizin_yol: Path | None = None,
    uyari: str = UYARI_METNI,
) -> Path:
    """Onarim katmani ve ikinci ucusun goruntusunden paketi yazar; rota `alan` icinde kurulur."""
    b_tam, ortak = gecerli_sinir(drone_b), gecerli_sinir(replace(drone_b, maske=alan))
    b_gecerli = (
        max(b_tam[0], ortak[0] - UCUS_PAY_M),
        max(b_tam[1], ortak[1] - UCUS_PAY_M),
        min(b_tam[2], ortak[2] + UCUS_PAY_M),
        min(b_tam[3], ortak[3] + UCUS_PAY_M),
    )
    koseler = np.array(
        [
            [b_gecerli[0], b_gecerli[1]],
            [b_gecerli[2], b_gecerli[1]],
            [b_gecerli[2], b_gecerli[3]],
            [b_gecerli[0], b_gecerli[3]],
        ],
        dtype=np.float64,
    )
    tasinan = zinciri_tasi(halkalar, koseler)
    istenen = (
        float(tasinan[:, 0].min()) - PAY_M,
        float(tasinan[:, 1].min()) - PAY_M,
        float(tasinan[:, 0].max()) + PAY_M,
        float(tasinan[:, 1].max()) + PAY_M,
    )

    a_sinir = katman_tam._taban.sinir
    kesim = (
        max(istenen[0], a_sinir[0]),
        max(istenen[1], a_sinir[1]),
        min(istenen[2], a_sinir[2]),
        min(istenen[3], a_sinir[3]),
    )
    if kesim[0] >= kesim[2] or kesim[1] >= kesim[3]:
        raise ValueError(f"{cift}: ikinci ucus ile eski harita ortusmuyor.")

    katman = katman_kes(katman_tam, kesim)
    taban = katman._taban

    cikti.mkdir(parents=True, exist_ok=True)
    taban_yol = cikti / "taban.tif"
    izgara.yaz(taban_yol, taban, PAKET_KALITE)
    katman.kaydet(cikti / "katman")
    _motor_harita_yaz(taban, taban_yol, cikti / "motor" / "eski", dizin_yol)

    etiket = bolgele(katman.onarilan_maske(), taban.gsd)
    np.savez_compressed(cikti / "bolgeler.npz", etiket=etiket.astype(np.int16))

    ucus1_tarih, eski_tarih, ucus2_tarih = tarihler["ucus1"], tarihler["eski"], tarihler["ucus2"]
    onarimlar = onarim_listesi(katman, etiket, ucus1_tarih)

    goruntu_yaz(taban, cikti / "harita" / "eski.jpg")
    goruntu_yaz(bolge_birlesik(katman, etiket), cikti / "harita" / "yeni.jpg")

    drone_kesik = raster_kes(drone_b, b_gecerli)
    izgara.yaz(cikti / "ucus" / "drone.tif", drone_kesik, PAKET_KALITE)
    alan_kesik = raster_kes(replace(drone_b, maske=alan), b_gecerli).maske
    np.savez_compressed(cikti / "ucus" / "alan.npz", alan=alan_kesik)
    json_yaz(cikti / "ucus" / "bilgi.json", {"cift": cift, "halkalar": halkalar, "tarih": ucus2_tarih})

    if guven_yol is not None:
        shutil.copyfile(guven_yol, cikti / "guven.json")
    if neden_yol is not None:
        shutil.copyfile(neden_yol, cikti / "neden.json")

    sinir_liste = [round(float(x), 4) for x in taban.sinir]
    paket = {
        "bolge": ad if ad else cift,
        "uyari": uyari,
        "haritalar": {
            "eski": {
                "goruntu": "/veri/harita/eski.jpg",
                "sinir": sinir_liste,
                "tarih": eski_tarih,
                "ad": "Eski uydu haritası",
            },
            "onarilmis": {
                "goruntu": "/veri/harita/onarilmis.jpg",
                "sinir": sinir_liste,
                "tarih": ucus1_tarih,
                "ad": "Onarılmış harita",
            },
            # Butun oneriler uygulanmis goruntu: karsilastirma ekrani ve kayitli ucus icin
            "yeni": {
                "goruntu": "/veri/harita/yeni.jpg",
                "sinir": sinir_liste,
                "tarih": ucus1_tarih,
                "ad": "Bütün onarımlar",
            },
        },
        "onarimlar": onarimlar,
        "kayitlar": [],
        "atif": list(atif or []),
    }
    json_yaz(cikti / "paket.json", paket)
    return cikti


def _kayit_aciklama(harita_adi: str, durum: str, varis_hatasi_m: float | None = None) -> str:
    """Ucus sonucunu sade bir cumleyle ozetler; "vardi" aracin kendi tahminidir, gercek uzaklik ayrica yazilir."""
    if durum == "vardi" and varis_hatasi_m is not None:
        uzak = f"{varis_hatasi_m:.0f} m"
        if varis_hatasi_m > 25.0:
            return f"{harita_adi}: araç hedefe vardığını sandı, gerçekte {uzak} uzaktaydı."
        return f"{harita_adi}: uçuş hedefe {uzak} kala bitti."
    sonuc_metni = {
        "vardi": "hedefe vardı.",
        "sure_bitti": "süre dolduğu için sona erdi.",
        "belirsizlikte_durdu": "belirsizlik eşiği aşıldığı için durdu.",
        "goruntu_alanindan_cikti": "görüntü alanından çıktığı için durdu.",
        "motor_koptu": "motor yanıt vermediği için kesildi.",
    }.get(durum, f"{durum} durumuyla sona erdi.")
    return f"{harita_adi} ile uçuş {sonuc_metni}"


def _kare_jpg_yaz(kare: np.ndarray, yol: Path) -> None:
    """Ucus karesini 480 px genislige indirip JPEG olarak yazar."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    h, w = kare.shape[:2]
    yeni_h = max(1, int(round(h * KARE_GENISLIK_PX / float(w))))
    kucuk = cv2.resize(kare, (KARE_GENISLIK_PX, yeni_h), interpolation=cv2.INTER_AREA)
    bgr = cv2.cvtColor(kucuk, cv2.COLOR_RGB2BGR)
    resim.yaz(yol, bgr, KARE_KALITE)


def kayit_ekle(
    paket_klasor: Path,
    harita_id: str,
    motor_adresi: str,
    ucus_no: int = 0,
    kayit_id: str | None = None,
    kayit_ad: str | None = None,
    gps: str = "yok",
) -> dict[str, Any]:
    """Calisan motorda bir kapali dongu ucusu yurutup pakete kayit olarak ekler."""
    import demo_sunucu
    import kapali_dongu

    paket_yol = paket_klasor / "paket.json"
    paket = json.loads(paket_yol.read_text(encoding="utf-8"))
    bilgi = json.loads((paket_klasor / "ucus" / "bilgi.json").read_text(encoding="utf-8"))
    drone = izgara.oku(paket_klasor / "ucus" / "drone.tif")
    taban = izgara.oku(paket_klasor / "taban.tif")

    neden_yol = paket_klasor / "neden.json"
    # Haritasiz ucusta eslesme hic denenmez; "goruntu haritayla uyusmuyor" demek yanlis olur
    neden_modeli = NedenModeli.oku(neden_yol) if neden_yol.exists() and harita_id != "odometri" else None

    cid = kayit_id if kayit_id else (harita_id if ucus_no == 0 else f"{harita_id}-{ucus_no}")
    yalniz_odometri = harita_id == "odometri"
    # Motorda butun onarimlari tasiyan klasorun adi "onarilmis"tir
    motor = kapali_dongu.Sunucu(
        motor_adresi, None if yalniz_odometri else {"yeni": "onarilmis"}.get(harita_id, harita_id)
    )

    gps_benzetimi = kapali_dongu.GpsBenzetimi(gps, ucus_no)
    rota: list[list[float]] = []
    adimlar: list[dict[str, Any]] = []
    onceki_tahmin: list[float] | None = None
    durum, varis_hatasi_m = "sure_bitti", None

    for olay in kapali_dongu.ucus(
        motor,
        drone,
        bilgi["halkalar"],
        bilgi["cift"],
        ucus_no,
        yalniz_odometri=yalniz_odometri,
        alan=kapali_dongu.alan_oku(paket_klasor / "ucus"),
    ):
        if isinstance(olay, kapali_dongu.Adim):
            no = len(adimlar)
            _kare_jpg_yaz(olay.kare, paket_klasor / "kare" / cid / f"{no}.jpg")
            kare_yolu = f"/veri/kare/{cid}/{no}.jpg"
            gps_kare = gps_benzetimi.kare(olay.kayit["gercek"], olay.kayit["tahmin"], olay.kayit["std"])
            adim_sozluk = demo_sunucu.adim_cevir(olay, no, onceki_tahmin, taban, neden_modeli, kare_yolu, gps_kare)
            onceki_tahmin = olay.kayit["tahmin"]
            adimlar.append(adim_sozluk)
        else:
            if "rota" in olay:
                rota = olay["rota"]
            if "durum" in olay:
                durum, varis_hatasi_m = str(olay["durum"]), olay.get("varis_hatasi_m")

    if harita_id in paket.get("haritalar", {}):
        harita_adi = str(paket["haritalar"][harita_id]["ad"])
    elif yalniz_odometri:
        harita_adi = "Yalnız odometri"
    else:
        harita_adi = harita_id

    ad_metni = kayit_ad if kayit_ad else harita_adi
    aciklama = _kayit_aciklama(harita_adi, durum, varis_hatasi_m)
    kayit_veri = {
        "id": cid,
        "ad": ad_metni,
        "aciklama": aciklama,
        "haritaId": harita_id,
        "durum": durum,
        "rota": rota,
        "adimlar": adimlar,
    }
    json_yaz(paket_klasor / "kayit" / f"{cid}.json", kayit_veri)

    ozet = {"id": cid, "ad": ad_metni, "aciklama": aciklama, "haritaId": harita_id}
    mevcut = [k for k in paket.get("kayitlar", []) if k.get("id") != cid]
    mevcut.append(ozet)
    paket["kayitlar"] = mevcut
    json_yaz(paket_yol, paket)
    return kayit_veri


def _argumanlari_coz(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Demo arayuz veri paketi ve kayitli ucus ureticisi.")
    p.add_argument("--kayit", action="store_true", help="Pakete yeni bir kayitli ucus ekler.")
    p.add_argument("ilk", help="Paket modunda CIFT, --kayit modunda CIKTI klasoru.")
    p.add_argument("ikinci", help="Paket modunda CIKTI klasoru, --kayit modunda HARITA_ID.")
    p.add_argument("--ad", default=None, help="Okunur bolge veya kayit adi.")
    p.add_argument("--atif", action="append", default=[], help="Kaynak atif satiri (tekrarlanabilir).")
    p.add_argument("--guven", type=Path, default=None, help="Pakete kopyalanacak guven.json dosyasi.")
    p.add_argument("--neden", type=Path, default=None, help="Pakete kopyalanacak neden.json dosyasi.")
    p.add_argument("--dizin", type=Path, default=None, help="Hazir HaritaDizini npz dosyasi.")
    p.add_argument("--motor", default="http://127.0.0.1:8090", help="Konum motoru HTTP adresi.")
    p.add_argument("--no", type=int, default=0, help="Kapali dongu ucus numarasi.")
    p.add_argument("--id", dest="kayit_id", default=None, help="Kayit kimligi.")
    p.add_argument("--gps", default="yok", choices=["yok", "dogru", "kayan"], help="Karsilastirilacak uydu konumu.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    arg = _argumanlari_coz(argv)
    if arg.kayit:
        kayit_ekle(
            paket_klasor=Path(arg.ilk),
            harita_id=arg.ikinci,
            motor_adresi=arg.motor,
            ucus_no=arg.no,
            kayit_id=arg.kayit_id,
            kayit_ad=arg.ad,
            gps=arg.gps,
        )
    else:
        paket_kur(
            cift=arg.ilk,
            cikti=Path(arg.ikinci),
            ad=arg.ad,
            atif=arg.atif,
            guven_yol=arg.guven,
            neden_yol=arg.neden,
            dizin_yol=arg.dizin,
        )


if __name__ == "__main__":
    main()
