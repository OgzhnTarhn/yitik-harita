"""Kapali dongu benzetimi: uydu konumu kesilir, arac kendi tahminine gore yol noktalarini izler.

Kareler GERCEK konumdan uretilir, konumu C++ sunucusu (yitik_sunucu) verir, yonlendirme TAHMINE gore yapilir; bu yuzden
konum hatasi araci gercekten yoldan cikarir. Arac noktasal kutledir; gercek ucus ya da otopilot benzetimi degildir.

Kullanim: python scripts/kapali_dongu.py CIFT HARITA_ADI --port 8090 [--ucus 5]
Cikti: veri/sonuc/kapali<ek>/<cift>/<harita_adi>.json
"""

import argparse
import json
import math
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import requests

from cift_referansi import CIFTLER, zinciri_tasi
from tek_kare import KAMERA, YARICAP_M, kare_yap, tohum
from yitik import izgara, yorunge
from yitik.uyari import GpsDenetimi

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "veri/gelistirme"
HIZ_MS, DT_S, KARE_ADIMI = 10.0, 1.0, 2  # her 2 saniyede bir kare (20 m)
NOKTA_ARALIGI_M, VARIS_M = 100.0, 15.0
UZUNLUKLAR_M = (1200.0, 800.0, 600.0, 400.0)  # alana sigan ilk uzunluk kullanilir
RUZGAR_STD_MS, BASLANGIC_STD_M = 0.8, 5.0
DUR_STD_M = 50.0  # filtre belirsizligi bunu asarsa arac gorevi durdurur
GPS_SENARYOLARI = ("yok", "dogru", "kayan")
GPS_KAYMA_MS, GPS_KAYMA_KARESI = 1.0, 10  # "kayan": 10. kareden sonra saniyede 1 m uzaklasir


def rota_alani(drone, halkalar, ilk_ucus) -> np.ndarray:
    """Ikinci ucusun goruntusunun, haritayi onaran ilk ucusun alanina dusen bolumu (drone.maske boyutunda)."""
    boy, en = drone.maske.shape
    adim = max(1, round(4.0 / drone.gsd))
    s, c = np.mgrid[0:boy:adim, 0:en:adim]
    en_d = np.stack([drone.x0 + (c + 0.5) * drone.gsd, drone.y0 - (s + 0.5) * drone.gsd], -1).reshape(-1, 2)
    p = zinciri_tasi(halkalar, en_d)
    sut = np.floor((p[:, 0] - ilk_ucus.x0) / ilk_ucus.gsd).astype(int)
    sat = np.floor((ilk_ucus.y0 - p[:, 1]) / ilk_ucus.gsd).astype(int)
    ic = (sat >= 0) & (sut >= 0) & (sat < ilk_ucus.maske.shape[0]) & (sut < ilk_ucus.maske.shape[1])
    ic[ic] = ilk_ucus.maske[sat[ic], sut[ic]]
    kaba = ic.reshape(s.shape).astype(np.uint8)
    tam = np.kron(kaba, np.ones((adim, adim), np.uint8))[:boy, :en]
    return (tam > 0) & drone.maske


def alan_oku(ucus_klasoru: Path) -> np.ndarray | None:
    """Demo paketindeki rota alani; yoksa rota butun drone goruntusunde kurulur."""
    yol = Path(ucus_klasoru) / "alan.npz"
    if not yol.exists():
        return None
    with np.load(yol) as d:
        return d["alan"]


def rota_sec(drone, cift: str, no: int, alan=None) -> tuple[np.ndarray, np.random.Generator, float] | None:
    """Alanda (verilmezse butun drone goruntusunde) yumusak rota, uretec ve uzunluk; yol noktalari 100 m aralikli."""
    maske = drone.maske if alan is None else alan
    for uzunluk in UZUNLUKLAR_M:
        rng = np.random.default_rng(tohum("kapali", cift, no))
        yol = yorunge.yorunge_uret(maske, drone.x0, drone.y0, drone.gsd, YARICAP_M + 25, uzunluk, 20.0, rng)
        if yol is not None:
            return yol[:: int(NOKTA_ARALIGI_M / 20)], rng, uzunluk
    return None


def yola_uzaklik(p: np.ndarray, rota: np.ndarray) -> float:
    """Noktanin kirik cizgiye en kisa uzakligi."""
    a, b = rota[:-1], rota[1:]
    d = b - a
    t = np.clip(((p - a) * d).sum(1) / (d * d).sum(1), 0, 1)
    return float(np.hypot(*(a + t[:, None] * d - p).T).min())


class Sunucu:
    """yitik_sunucu istemcisi; harita verilirse ucus o haritayla acilir."""

    def __init__(self, adres: str, harita: str | None = None) -> None:
        self.adres, self.harita, self.oturum = adres.rstrip("/"), harita, requests.Session()

    def baslat(self, bas: np.ndarray, std_m: float) -> None:
        k = {"genislik": KAMERA.genislik, "yukseklik": KAMERA.yukseklik, "yatay_fov": KAMERA.yatay_fov}
        g = {"e": float(bas[0]), "n": float(bas[1]), "std_m": std_m, "kamera": k}
        if self.harita:
            g["harita"] = self.harita
        self._denetle(self.oturum.post(f"{self.adres}/ucus", json=g, timeout=60))

    def kare(self, kare: np.ndarray, olcum: dict) -> dict:
        _, png = cv2.imencode(".png", cv2.cvtColor(kare, cv2.COLOR_RGB2BGR))
        dosya = {"kare": ("k.png", png.tobytes(), "image/png")}
        r = self.oturum.post(f"{self.adres}/kare", files=dosya, data={"olcum": json.dumps(olcum)}, timeout=120)
        return self._denetle(r).json()

    @staticmethod
    def _denetle(r: requests.Response) -> requests.Response:
        if not r.ok:
            raise RuntimeError(f"Konum motoru {r.status_code}: {r.text[:200]}")
        return r


class GpsBenzetimi:
    """Ekranda karsilastirilan uydu konumu. Sinyal uretilmez, konuma fark eklenir; arac bunu KULLANMAZ.

    Hata modeli scripts/faz15_uyari.py ile aynidir: yavas degisen 1,5 m, beyaz 1 m, sabit 2,33 m (eksen basina).
    """

    def __init__(self, senaryo: str, tohum_degeri: int) -> None:
        if senaryo not in GPS_SENARYOLARI:
            raise ValueError(f"Bilinmeyen GPS senaryosu: {senaryo}")
        self.senaryo, self._rng, self._no = senaryo, np.random.default_rng(tohum_degeri), 0
        self._yavas, self._sabit = self._rng.normal(0, 1.5, 2), self._rng.normal(0, 2.33, 2)
        aci = self._rng.uniform(0, 2 * math.pi)
        self._yon, self._denetim = np.array([math.sin(aci), math.cos(aci)]), GpsDenetimi()

    def kare(self, gercek, tahmin, std_m: float) -> dict | None:
        """Bu karenin GPS konumu ve haritayla karsilastirmasi; senaryo "yok" ise None."""
        if self.senaryo == "yok":
            return None
        a = math.exp(-KARE_ADIMI * DT_S / 100.0)
        if self._no:
            self._yavas = a * self._yavas + self._rng.normal(0, 1.5 * math.sqrt(1 - a * a), 2)
        sure = max(0, self._no - GPS_KAYMA_KARESI) * KARE_ADIMI * DT_S
        kayma = GPS_KAYMA_MS * sure if self.senaryo == "kayan" else 0.0
        self._no += 1
        p = np.asarray(gercek, float) + self._yavas + self._sabit + self._rng.normal(0, 1.0, 2) + kayma * self._yon
        d = self._denetim.kare(tuple(tahmin), std_m, tuple(p))
        return {"konum": [round(float(v), 2) for v in p], "fark": round(d.fark_m, 1), "uyari": d.uyari,
                "etkin": d.etkin}  # fmt: skip


@dataclass
class Adim:
    kayit: dict  # JSON'a yazilan ozet
    kare: np.ndarray  # aracin gordugu goruntu
    olcum: dict  # motora gonderilen
    cevap: dict  # motorun yaniti


def ucus(motor, drone, halkalar, cift: str, no: int, yalniz_odometri: bool = False, alan=None) -> Iterator[dict | Adim]:
    """Once {"rota"}, sonra her karede Adim, en son {"durum", "varis_hatasi_m"} verir."""
    secim = rota_sec(drone, cift, no, alan)
    if secim is None:
        return
    rota_d, rng, uzunluk = secim  # drone cercevesi
    rota = zinciri_tasi(halkalar, rota_d)  # harita cercevesi: gorev plani haritada cizilir
    yield {"rota": np.round(rota, 2).tolist()}
    gercek_d = rota_d[0].copy()
    olcek, yon = 1 + rng.normal(0, 0.02), 0.0
    pusula = math.radians(float(np.clip(rng.normal(0, 4), -8, 8)))
    h_olcek = 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))
    ruzgar = rng.normal(0, RUZGAR_STD_MS, 2)
    bas = rota[0] + rng.normal(0, BASLANGIC_STD_M, 2)
    motor.baslat(bas, 10.0)
    tahmin, std, hedef = bas.copy(), 10.0, 1
    toplam, yaw, durum = np.zeros(2), 0.0, "sure_bitti"
    for adim in range(int(1.6 * uzunluk / (HIZ_MS * DT_S))):
        fark = rota[hedef] - tahmin
        if np.hypot(*fark) <= VARIS_M:
            hedef += 1
            if hedef == len(rota):
                durum = "vardi"
                break
            fark = rota[hedef] - tahmin
        yon_vek = fark / max(1e-6, np.hypot(*fark))
        yaw = math.atan2(yon_vek[0], yon_vek[1])
        ruzgar = 0.95 * ruzgar + rng.normal(0, RUZGAR_STD_MS * 0.3, 2)
        hareket = (yon_vek * HIZ_MS + ruzgar) * DT_S
        gercek_d = gercek_d + hareket
        yon += rng.normal(0, math.radians(0.35))
        c, s = math.cos(yon), math.sin(yon)
        toplam += olcek * np.array([c * hareket[0] - s * hareket[1], s * hareket[0] + c * hareket[1]])
        toplam += rng.normal(0, 0.2, 2)
        if (adim + 1) % KARE_ADIMI:
            tahmin = tahmin + yon_vek * HIZ_MS * DT_S  # ruzgari bilmez; filtre karede duzeltir
            continue
        egim, h = np.radians(np.clip(rng.normal(0, 3, 2), -5, 5)), 100 + rng.normal(0, 1.5)
        t = {"no": adim, "e": float(gercek_d[0]), "n": float(gercek_d[1]), "h": h, "yaw": yaw, "pitch": float(egim[0]),
             "roll": float(egim[1]), "bulaniklik": rng.uniform(0, 3), "parlaklik": rng.uniform(-20, 20),
             "kontrast": rng.uniform(0.8, 1.2), "jpeg": int(rng.integers(60, 96))}  # fmt: skip
        olcum = {"yaw": yaw + pusula + math.radians(rng.normal(0, 1)),
                 "pitch": t["pitch"] + math.radians(rng.normal(0, 0.7)),
                 "roll": t["roll"] + math.radians(rng.normal(0, 0.7)), "h": h * h_olcek,
                 "artim_e": float(toplam[0]), "artim_n": float(toplam[1]),
                 "yalniz_odometri": yalniz_odometri}  # fmt: skip
        kare, oran = kare_yap(t, drone, "temiz")
        if oran < 0.5:
            durum = "goruntu_alanindan_cikti"
            break
        cevap = motor.kare(kare, olcum)
        toplam = np.zeros(2)
        tahmin, std = np.array([cevap["filtre"]["e"], cevap["filtre"]["n"]]), cevap["filtre"]["std_m"]
        gercek = zinciri_tasi(halkalar, gercek_d)
        o = cevap["olcum"]
        kayit = {"adim": adim, "gercek": np.round(gercek, 2).tolist(), "tahmin": np.round(tahmin, 2).tolist(),
                 "std": round(std, 2), "pl": o["pl_m"], "p": o["p"], "konum": o["konum"], "sure_ms": o["sure_ms"],
                 "yol_uzakligi": round(yola_uzaklik(gercek, rota), 2)}  # fmt: skip
        yield Adim(kayit, kare, olcum, cevap)
        if std > DUR_STD_M:
            durum = "belirsizlikte_durdu"
            break
    gercek = zinciri_tasi(halkalar, gercek_d)
    yield {"durum": durum, "varis_hatasi_m": round(float(np.hypot(*(gercek - rota[-1]))), 2)}


def topla(olaylar: Iterator[dict | Adim], no: int) -> dict | None:
    """Ucusu sonuna kadar yurutur ve kaydedilecek ozeti kurar."""
    s = {"no": no, "adimlar": []}
    for o in olaylar:
        if isinstance(o, Adim):
            s["adimlar"].append(o.kayit)
        else:
            s.update(o)
    return s if "durum" in s else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cift", choices=list(CIFTLER))
    p.add_argument("harita", help="sunucunun harita klasoru yanindaki ad; 'odometri' kareleri kullanmaz")
    p.add_argument("--port", type=int, default=8090)
    p.add_argument("--ucus", type=int, default=5)
    p.add_argument("--ek", default="", help="cikti klasorune ek ad")
    a = p.parse_args()
    halkalar = json.loads((KOK / "veri/sonuc/onarim" / a.cift / "referans.json").read_text(encoding="utf8"))["halkalar"]
    drone = izgara.oku(VERI / CIFTLER[a.cift][1] / "drone.tif")
    alan = rota_alani(drone, halkalar, izgara.oku(VERI / CIFTLER[a.cift][0] / "drone.tif"))
    odometri = a.harita == "odometri"
    motor = Sunucu(f"http://127.0.0.1:{a.port}", None if odometri else a.harita)
    yol = KOK / f"veri/sonuc/kapali{a.ek}" / a.cift / f"{a.harita}.json"
    yol.parent.mkdir(parents=True, exist_ok=True)
    s = json.loads(yol.read_text(encoding="utf8"))["ucuslar"] if yol.exists() else []
    for i in range(a.ucus):
        if any(x["no"] == i for x in s):
            continue
        x = topla(ucus(motor, drone, halkalar, a.cift, i, odometri, alan), i)
        if x:
            s.append(x)
            yol.write_text(json.dumps({"cift": a.cift, "harita": a.harita, "ucuslar": s}), encoding="utf8")
    for x in s:
        u = [q["yol_uzakligi"] for q in x["adimlar"]] or [0.0]
        print(a.cift, a.harita, x["no"], x["durum"], "varis", x["varis_hatasi_m"], "yol medyan",
              round(float(np.median(u)), 1),
              "en cok", max(u))  # fmt: skip


if __name__ == "__main__":
    main()
