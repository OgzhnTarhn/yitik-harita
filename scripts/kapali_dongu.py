"""Kapali dongu benzetimi: uydu konumu kesilir, arac kendi tahminine gore yol noktalarini izler.

Kareler GERCEK konumdan uretilir, konumu C++ sunucusu (yitik_sunucu) verir, yonlendirme TAHMINE gore yapilir; bu yuzden
konum hatasi araci gercekten yoldan cikarir. Arac noktasal kutledir; gercek ucus ya da otopilot benzetimi degildir.

Kullanim: python scripts/kapali_dongu.py CIFT HARITA_ADI --port 8090 [--ucus 5]
Cikti: veri/sonuc/kapali/<cift>/<harita_adi>.json
"""

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
import requests

from cift_referansi import CIFTLER, zinciri_tasi
from tek_kare import KAMERA, YARICAP_M, kare_yap, tohum
from yitik import izgara, yorunge

KOK = Path(__file__).resolve().parents[1]
VERI = KOK / "veri/gelistirme"
HIZ_MS, DT_S, KARE_ADIMI = 10.0, 1.0, 2  # her 2 saniyede bir kare (20 m)
NOKTA_ARALIGI_M, VARIS_M, UZUNLUK_M = 100.0, 15.0, 1200.0
RUZGAR_STD_MS, BASLANGIC_STD_M = 0.8, 5.0
DUR_STD_M = 50.0  # filtre belirsizligi bunu asarsa arac gorevi durdurur


def rota_sec(drone, halkalar, cift: str, no: int):
    """Drone alaninda rastgele yumusak rota; yol noktalari 100 m aralikli."""
    rng = np.random.default_rng(tohum("kapali", cift, no))
    yol = yorunge.yorunge_uret(drone.maske, drone.x0, drone.y0, drone.gsd, YARICAP_M + 25, UZUNLUK_M, 20.0, rng)
    if yol is None:
        return None
    return yol[:: int(NOKTA_ARALIGI_M / 20)], rng


def yola_uzaklik(p: np.ndarray, rota: np.ndarray) -> float:
    """Noktanin kirik cizgiye en kisa uzakligi."""
    a, b = rota[:-1], rota[1:]
    d = b - a
    t = np.clip(((p - a) * d).sum(1) / (d * d).sum(1), 0, 1)
    return float(np.hypot(*(a + t[:, None] * d - p).T).min())


def ucus(sunucu: str, drone, halkalar, cift: str, no: int, yalniz_odometri: bool) -> dict | None:
    secim = rota_sec(drone, halkalar, cift, no)
    if secim is None:
        return None
    rota_d, rng = secim  # drone cercevesi
    rota = zinciri_tasi(halkalar, rota_d)  # harita cercevesi: gorev plani haritada cizilir
    gercek_d = rota_d[0].copy()
    olcek, yon = 1 + rng.normal(0, 0.02), 0.0
    pusula, h_olcek = (
        math.radians(float(np.clip(rng.normal(0, 4), -8, 8))),
        1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05)),
    )
    ruzgar = rng.normal(0, RUZGAR_STD_MS, 2)
    bas = rota[0] + rng.normal(0, BASLANGIC_STD_M, 2)
    k = {"genislik": KAMERA.genislik, "yukseklik": KAMERA.yukseklik, "yatay_fov": KAMERA.yatay_fov}
    requests.post(
        f"{sunucu}/ucus", json={"e": bas[0], "n": bas[1], "std_m": 10.0, "kamera": k}, timeout=30
    ).raise_for_status()
    tahmin, std, hedef, kayit = bas.copy(), 10.0, 1, []
    toplam, yaw, durum = np.zeros(2), 0.0, "sure_bitti"
    en_cok_adim = int(1.6 * UZUNLUK_M / (HIZ_MS * DT_S))
    for adim in range(en_cok_adim):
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
        toplam += olcek * np.array([c * hareket[0] - s * hareket[1], s * hareket[0] + c * hareket[1]]) + rng.normal(
            0, 0.2, 2
        )
        if (adim + 1) % KARE_ADIMI:
            tahmin = tahmin + hareket  # kareler arasinda komutla ilerle; filtre karede duzeltir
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
        ok, png = cv2.imencode(".png", cv2.cvtColor(kare, cv2.COLOR_RGB2BGR))
        r = requests.post(f"{sunucu}/kare", files={"kare": ("k.png", png.tobytes(), "image/png")},
                          data={"olcum": json.dumps(olcum)}, timeout=60)  # fmt: skip
        r.raise_for_status()
        c_ = r.json()
        toplam = np.zeros(2)
        tahmin, std = np.array([c_["filtre"]["e"], c_["filtre"]["n"]]), c_["filtre"]["std_m"]
        gercek = zinciri_tasi(halkalar, gercek_d)
        o = c_.get("olcum") or {}
        kayit.append({"adim": adim, "gercek": np.round(gercek, 2).tolist(), "tahmin": np.round(tahmin, 2).tolist(),
                      "std": round(std, 2),
                      "pl": o.get("pl_m"), "p": o.get("p"), "konum": o.get("konum"), "sure_ms": o.get("sure_ms"),
                      "yol_uzakligi": round(yola_uzaklik(gercek, rota), 2)})  # fmt: skip
        if std > DUR_STD_M:
            durum = "belirsizlikte_durdu"
            break
    gercek = zinciri_tasi(halkalar, gercek_d)
    return {"no": no, "durum": durum, "varis_hatasi_m": round(float(np.hypot(*(gercek - rota[-1]))), 2),
            "rota": np.round(rota, 2).tolist(), "adimlar": kayit}  # fmt: skip


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cift", choices=list(CIFTLER))
    p.add_argument("harita", help="odometri icin 'odometri' yaz; digerleri yalniz cikti adidir, harita sunucudan gelir")
    p.add_argument("--port", type=int, default=8090)
    p.add_argument("--ucus", type=int, default=5)
    a = p.parse_args()
    halkalar = json.loads((KOK / "veri/sonuc/onarim" / a.cift / "referans.json").read_text(encoding="utf8"))["halkalar"]
    drone = izgara.oku(VERI / CIFTLER[a.cift][1] / "drone.tif")
    s = [ucus(f"http://127.0.0.1:{a.port}", drone, halkalar, a.cift, i, a.harita == "odometri") for i in range(a.ucus)]
    s = [x for x in s if x]
    yol = KOK / "veri/sonuc/kapali" / a.cift / f"{a.harita}.json"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({"cift": a.cift, "harita": a.harita, "ucuslar": s}), encoding="utf8")
    for x in s:
        u = [q["yol_uzakligi"] for q in x["adimlar"]] or [0.0]
        print(a.cift, a.harita, x["no"], x["durum"], "varis", x["varis_hatasi_m"], "yol medyan",
              round(float(np.median(u)), 1),
              "en cok", max(u))  # fmt: skip


if __name__ == "__main__":
    main()
