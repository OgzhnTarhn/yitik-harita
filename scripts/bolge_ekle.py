"""Yeni bolgeyi tek komutla demoya hazirlar: eski harita + guncel drone mozaigi -> paket klasoru.

Kullanim:
    python scripts/bolge_ekle.py HARITA.tif MOZAIK.tif CIKTI --ad "Yer adi" --harita-tarihi 2024-02-06 \\
        --mozaik-tarihi 2024-10-12 [--atif "Kaynak, lisans" ...]

HARITA.tif yerine ayni goruntunun karolarini tutan bir klasor de verilebilir.

Hizalar, mozaikten benzetilmis ilk ucusu haritada konumlar, degisen alanlari cikarir ve demo paketini yazar.
Hizalama guvenilir degilse nedenini soyleyip 2 koduyla durur; paket yazilmaz.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import date
from pathlib import Path

import cv2
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, transform_bounds

from bolge_hazirla import DRONE_GSD, HARITA_GSD, KAYMA_GSD, PAY_M, haritayi_olc, kucult
from yitik import izgara, referans, yorunge

KOK = Path(__file__).resolve().parents[1]
EN_COK_M, KAPSAMA, EN_COK_PARLAK, EN_AZ_KARE = 1200.0, 0.9, 0.25, 10
HARITA_EN_KABA_M, MOZAIK_EN_KABA_M = 1.0, 0.3
UYARI = (
    "Simülasyon: bütün kareler tek bir drone mozaiğinden üretildi. İkinci uçuş da aynı mozaiği gördüğü için "
    "onarımın yararı olduğundan iyi görünür."
)
AZ_BULUNAN = 0.5


class Durdu(Exception):
    """Bolge eklenemiyor; ileti kullaniciya oldugu gibi gosterilir."""


def dosyalar(yol: Path) -> list[Path]:
    """Tek dosya ya da ayni goruntunun parcalarini tutan klasor."""
    liste = sorted(p for p in yol.iterdir() if p.suffix.lower() in (".tif", ".tiff")) if yol.is_dir() else [yol]
    if not liste or not liste[0].is_file():
        raise Durdu(f"{yol}: GeoTIFF dosyası bulunamadı.")
    return liste


def kunye(yollar: list[Path], epsg: int | None = None) -> tuple[int, tuple[float, float, float, float], float]:
    """Goruntunun UTM kodu, o duzlemde siniri ve metre olarak piksel boyu."""
    sinirlar, gsd = [], 0.0
    for yol in yollar:
        with rasterio.open(yol) as d:
            if d.crs is None:
                raise Durdu(f"{yol.name}: dosyada konum bilgisi (koordinat sistemi) yok.")
            if d.count < 3:
                raise Durdu(f"{yol.name}: renkli görüntü gerekiyor, dosyada {d.count} bant var.")
            derece = transform_bounds(d.crs, 4326, *d.bounds)
            epsg = epsg or izgara.utm_epsg((derece[0] + derece[2]) / 2, (derece[1] + derece[3]) / 2)
            t, _, _ = calculate_default_transform(d.crs, f"EPSG:{epsg}", d.width, d.height, *d.bounds)
            sinirlar.append(transform_bounds(d.crs, f"EPSG:{epsg}", *d.bounds, densify_pts=21))
            gsd = max(gsd, abs(t.a))
    s = np.array(sinirlar)
    return epsg, (*s[:, :2].min(0).tolist(), *s[:, 2:].max(0).tolist()), gsd


def pencere(maske: izgara.Raster, en_cok_m: float) -> tuple[float, float, float, float]:
    """Mozaigin en dolu, en cok en_cok_m kenarli penceresi."""
    boy, en = maske.maske.shape
    a, b = (min(n, max(1, round(en_cok_m / maske.gsd))) for n in (boy, en))
    t = cv2.integral(maske.maske.astype(np.uint8))
    dolu = t[a:, b:] - t[:-a, b:] - t[a:, :-b] + t[:-a, :-b]
    r, c = np.unravel_index(dolu.argmax(), dolu.shape)
    x, y = maske.x0 + c * maske.gsd, maske.y0 - r * maske.gsd
    return (x, y - a * maske.gsd, x + b * maske.gsd, y)


def hizalama_sorunu(o: dict) -> str | None:
    """Kayma olcumu guvenilir degilse nedeni; guvenilirse None."""
    if referans.kullanilabilir(o):
        return None
    guclu, uyan, u = o.get("guclu_blok") or 0, o.get("kullanilan") or 0, o.get("u_ref_m")
    if guclu < referans.EN_AZ_BLOK:
        return f"{o['blok']} parçanın yalnız {guclu} tanesinde iki görüntü arasında belirgin bir benzerlik bulundu."
    if uyan < referans.EN_AZ_BLOK or uyan / guclu < referans.EN_AZ_UZLASMA:
        return f"Benzeyen {guclu} parçanın yalnız {uyan} tanesi aynı kaymayı gösteriyor."
    return f"Kaymanın belirsizliği {u:.1f} m, sınır {referans.U_REF_SINIRI_M:g} m."


def hazirla(harita_yol: Path, mozaik_yol: Path, en_cok_m: float = EN_COK_M):
    """Iki goruntuyu ortak izgaraya koyar, denetler ve aralarindaki kaymayi olcer -> (drone, harita, kayma)."""
    haritalar = dosyalar(harita_yol)
    epsg, m_sinir, mozaik_gsd = kunye(dosyalar(mozaik_yol))
    _, h_sinir, harita_gsd = kunye(haritalar, epsg)
    for ad, gsd, sinir in (("Harita", harita_gsd, HARITA_EN_KABA_M), ("Mozaik", mozaik_gsd, MOZAIK_EN_KABA_M)):
        if gsd > sinir * 1.05:
            raise Durdu(f"{ad} çok kaba: piksel boyu {gsd:.2f} m, en çok {sinir:g} m olmalı.")
    ortak = [f(a, b) for f, a, b in zip((max, max, min, min), h_sinir, m_sinir, strict=True)]
    if ortak[0] >= ortak[2] or ortak[1] >= ortak[3]:
        uzak = math.hypot(*((m_sinir[i] + m_sinir[i + 2] - h_sinir[i] - h_sinir[i + 2]) / 2 for i in (0, 1)))
        raise Durdu(f"Harita ile mozaik aynı yeri göstermiyor; merkezleri {uzak / 1000:.1f} km uzakta.")
    sinir = pencere(izgara.oku_ortak(dosyalar(mozaik_yol), epsg, tuple(ortak), 1.0), en_cok_m)
    drone = izgara.oku_ortak(dosyalar(mozaik_yol), epsg, sinir, DRONE_GSD)
    cekirdek = np.ones((21, 21), np.uint8)  # mozaik kenarindaki yirtik ve seyrek parcalari at
    drone.maske = cv2.erode(cv2.morphologyEx(drone.maske.astype("uint8"), cv2.MORPH_CLOSE, cekirdek), cekirdek) > 0
    if not drone.maske.any():
        raise Durdu("Mozaiğin haritayla örtüşen bölümü boş.")
    dis = (sinir[0] - PAY_M, sinir[1] - PAY_M, sinir[2] + PAY_M, sinir[3] + PAY_M)
    harita, kaba = izgara.oku_ortak(haritalar, epsg, dis, HARITA_GSD), kucult(drone, KAYMA_GSD)
    h = kucult(harita, KAYMA_GSD).kes(*kaba.sinir)
    boy, en = (min(a, b) for a, b in zip(h.maske.shape, kaba.maske.shape, strict=True))
    m, hm = kaba.maske[:boy, :en], h.maske[:boy, :en]
    dolu = float(hm[m].mean())
    if dolu < KAPSAMA:
        raise Durdu(f"Harita, mozaiğin yalnız %{100 * dolu:.0f} kadarını kaplıyor; en az %{100 * KAPSAMA:.0f} gerekli.")
    parlak = float((h.rgb[:boy, :en].min(-1) > 225)[m & hm].mean())
    if parlak > EN_COK_PARLAK:
        raise Durdu(f"Haritanın %{100 * parlak:.0f} kadarı bembeyaz; bulutlu ya da aşırı parlak görünüyor.")
    kayma = haritayi_olc(kaba, harita)
    if neden := hizalama_sorunu(kayma):
        raise Durdu(f"Harita ile mozaik güvenilir biçimde hizalanamadı. {neden}")
    return drone, harita, kayma


def onar(drone, harita, kayma: dict, guven_yol: Path):
    """Ilk ucusu mozaikten uretip haritada konumlar; guvenilir karelerden onarim katmani kurar."""
    import onarim_deneyi as od
    from guven_ortak import GuvenPaketi
    from yitik import aday, eslestir

    gecerli = yorunge.gecerli_merkezler(drone.maske, drone.x0, drone.y0, drone.gsd, od.YARICAP_M)
    yol = od.tarama_yolu(gecerli, drone, od.ortusme(drone, drone))
    if len(yol) < EN_AZ_KARE:
        raise Durdu(f"Mozaik çok küçük: uçuşa {len(yol)} kare sığıyor, en az {EN_AZ_KARE} gerekli.")
    paket = GuvenPaketi.sozlukten(json.loads(guven_yol.read_text(encoding="utf8")))
    u = od.tarama_ucusu(
        drone, harita, kayma, yol, np.random.default_rng(0), paket,
        eslestir.eslestirici_yap("aliked-lightglue"), aday.DinoTanimlayici(),
    )  # fmt: skip
    goruntu = [od.kare_yap(k, drone, "temiz")[0] for k in u["kareler"]]
    pozlar = od.politikalar(u, harita, goruntu)[0]["uc_kapi"]
    return od.onar(harita, pozlar, u, goruntu), len(yol), sum(p is not None for p in pozlar)


def paket_uyarisi(kare: int, guvenilir: int) -> str:
    """Ekranda gorunen uyari; karelerin yarisindan azi bulunduysa bunu da soyler."""
    if guvenilir >= AZ_BULUNAN * kare:
        return UYARI
    return f"Bu haritada {kare} karenin yalnız {guvenilir} tanesi güvenilir bulundu; konum sık sık kaybolur. {UYARI}"


def gun(metin: str) -> str:
    return date.fromisoformat(metin).isoformat()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("harita", type=Path)
    p.add_argument("mozaik", type=Path)
    p.add_argument("cikti", type=Path)
    p.add_argument("--ad", required=True)
    p.add_argument("--harita-tarihi", type=gun, required=True)
    p.add_argument("--mozaik-tarihi", type=gun, required=True)
    p.add_argument("--atif", action="append", default=[])
    p.add_argument("--guven", type=Path, default=KOK / "demo/paket/guven.json")
    p.add_argument("--neden", type=Path, default=KOK / "demo/paket/neden.json")
    p.add_argument("--en-cok-m", type=float, default=EN_COK_M)
    a = p.parse_args(argv)
    bas = time.time()

    def yaz(metin: str) -> None:
        print(f"[{time.time() - bas:4.0f} sn] {metin}", flush=True)

    try:
        if a.cikti.exists() and any(a.cikti.iterdir()):
            raise Durdu(f"{a.cikti} boş değil; başka bir klasör verin.")
        yaz("Harita ve mozaik okunuyor, hizalanıyor.")
        drone, harita, kayma = hazirla(a.harita, a.mozaik, a.en_cok_m)
        yaz(f"Hizalandı: kayma {math.hypot(kayma['dx_m'], kayma['dy_m']):.1f} m, belirsizlik {kayma['u_ref_m']:.1f} m. "
            "İlk uçuş konumlanıyor.")  # fmt: skip
        katman, kare, guvenilir = onar(drone, harita, kayma, a.guven)
        yaz(f"{kare} karenin {guvenilir} tanesi güvenilir bulundu. Paket yazılıyor.")
        if not guvenilir:
            raise Durdu("Hiçbir kare güvenilir biçimde bulunamadı; bu harita bu bölgede işe yaramıyor.")
        import arayuz_verisi

        arayuz_verisi.paket_yaz(
            a.cikti, a.cikti.name, katman, drone, drone.maske, [kayma],
            {"eski": a.harita_tarihi, "ucus1": a.mozaik_tarihi, "ucus2": a.mozaik_tarihi},
            ad=a.ad, atif=a.atif, guven_yol=a.guven, neden_yol=a.neden,
            uyari=paket_uyarisi(kare, guvenilir),
        )  # fmt: skip
    except Durdu as neden:
        print(f"Durdu: {neden}", file=sys.stderr)
        return 2
    onarimlar = json.loads((a.cikti / "paket.json").read_text(encoding="utf8"))["onarimlar"]
    if guvenilir < AZ_BULUNAN * kare:
        yaz("Uyarı: karelerin çoğu bulunamadı. Bu harita bu bölgede zayıf; daha yeni bir harita deneyin.")
    yaz(f"Hazır: {len(onarimlar)} değişen alan, paket: {a.cikti}. Açmak için README, Kendi bölgeniz bölümü.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
