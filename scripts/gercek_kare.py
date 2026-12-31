"""Gercek kamera kareleri (VPAIR ornegi), ayar degistirilmeden bir kez olculur -> results/faz12_vpair.json (ADR 0015)

python scripts/gercek_kare.py hazirla | dogrula | kos | ozet
"""

import argparse
import csv
import json
import math

import cv2
import numpy as np
from pyproj import Transformer

import bolge_hazirla
from faz3_degisim import kabul_et, ozetle
from faz4_sinir import yuvarla
from guven_ortak import AL_M, KOK, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import konum_sozluk, tohum
from yitik import aday, eslestir, izgara, resim
from yitik.kamera import Kamera
from yitik.konumla import KareKonumlayici, Olcum

PAKET = KOK / "veri/vpair/acik/vpair_sample"
CALISMA = KOK / "veri/vpair/calisma"
SONUC = KOK / "results/faz12_vpair.json"
EPSG = 25832
ODAK_PX = 758.0  # ardisik referans goruntulerinin kaymasindan (ADR 0015)
KAMERA = Kamera(800, 600, 2 * math.atan(400 / ODAK_PX))
ORTU = {"1": "yerlesim", "2": "tarla", "3": "orman", "5": "su"}  # paketin kodlari; anlamlari karelere bakilarak yazildi
DILIM = 25  # aralik icin: ardisik 25 kare, yaklasik 1,1 km


def yer_haritasi(goruntuler, f: float, gsd: float, epsg: int) -> izgara.Raster:
    """Asagi bakan goruntuleri (rgb, derinlik, merkez) derinlikle yere oturtur; her hucre en yakin goruntuden gelir."""
    kutular = []
    for rgb, z, (e, n) in goruntuler:
        yari = np.array([rgb.shape[1], rgb.shape[0]]) / 2 * float(np.max(z)) / f
        kutular.append((e - yari[0], n - yari[1], e + yari[0], n + yari[1]))
    k = np.array(kutular)
    x0, y0 = float(np.floor(k[:, 0].min())), float(np.ceil(k[:, 3].max()))
    sekil = (math.ceil((y0 - k[:, 1].min()) / gsd), math.ceil((k[:, 2].max() - x0) / gsd))
    harita, uzaklik = np.zeros((*sekil, 3), np.uint8), np.full(sekil, np.inf, np.float32)
    for (rgb, z, (e, n)), (xa, ya, xb, yb) in zip(goruntuler, kutular, strict=True):
        s0, s1 = max(0, int((y0 - yb) / gsd)), min(sekil[0], int((y0 - ya) / gsd) + 1)
        k0, k1 = max(0, int((xa - x0) / gsd)), min(sekil[1], int((xb - x0) / gsd) + 1)
        de = (x0 + (np.arange(k0, k1) + 0.5) * gsd - e)[None, :].astype(np.float32)
        dn = (n - (y0 - (np.arange(s0, s1) + 0.5) * gsd))[:, None].astype(np.float32)
        cx, cy = (rgb.shape[1] - 1) / 2, (rgb.shape[0] - 1) / 2
        d = np.full((s1 - s0, k1 - k0), float(np.median(z)), np.float32)
        for _ in range(8):  # hucrenin derinligi gorundugu piksele, pikseli derinligine bagli: sabit nokta
            u, v = cx + de * f / d, cy + dn * f / d
            d = cv2.remap(z, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        uz = np.hypot(de, dn)
        yeni = (u >= 0) & (u <= rgb.shape[1] - 1) & (v >= 0) & (v <= rgb.shape[0] - 1) & (uz < uzaklik[s0:s1, k0:k1])
        parca = cv2.remap(rgb, u, v, cv2.INTER_LINEAR)
        harita[s0:s1, k0:k1][yeni] = parca[yeni]
        uzaklik[s0:s1, k0:k1][yeni] = np.broadcast_to(uz, yeni.shape)[yeni]
    return izgara.Raster(harita, np.isfinite(uzaklik), x0, y0, gsd, epsg)


def egim_bicimleri(pitch: float, roll: float) -> dict[str, tuple[float, float]]:
    """Veri setinin egim tanimi bilinmedigi icin denenecek sekiz isaret ve sira bicimi."""
    b = {}
    for ad1, ad2, a, c in (("pitch", "roll", pitch, roll), ("roll", "pitch", roll, pitch)):
        for i1 in ("", "-"):
            for i2 in ("", "-"):
                b[f"{i1}{ad1},{i2}{ad2}"] = (-a if i1 else a, -c if i2 else c)
    return b


def pozlar() -> list[dict]:
    """Ucus karelerinin UTM konumu, egimi ve yer ustu yuksekligi (kare merkezinin derinligi)."""
    cografi = Transformer.from_crs("EPSG:4978", "EPSG:4979", always_xy=True)
    utm = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    liste = []
    with (PAKET / "poses_query.txt").open(encoding="utf8") as d:
        for i, r in enumerate(csv.DictReader(d)):
            lon, lat, _ = cografi.transform(float(r["x"]), float(r["y"]), float(r["z"]))
            e, n = utm.transform(lon, lat)
            z = np.load(PAKET / f"reference_views/depth_{i + 1:05d}.npy", mmap_mode="r")
            q = {"no": i, "dosya": r["filepath"], "e": e, "n": n, "h": float(z[300, 400]), "ortu": r["landcover"]}
            liste.append(q | {a: float(r[a]) for a in ("yaw", "pitch", "roll")})
    return liste


def hazirla() -> None:
    CALISMA.mkdir(parents=True, exist_ok=True)
    goruntuler = []
    for i, p in enumerate(pozlar(), 1):
        rgb = cv2.cvtColor(resim.oku(PAKET / f"reference_views/{i:05d}.png"), cv2.COLOR_BGR2RGB)
        goruntuler.append((rgb, np.load(PAKET / f"reference_views/depth_{i:05d}.npy"), (p["e"], p["n"])))
    r = yer_haritasi(goruntuler, ODAK_PX, bolge_hazirla.HARITA_GSD, EPSG)
    izgara.yaz(CALISMA / "harita.tif", r)
    print("harita", r.rgb.shape, "dolu", round(float(r.maske.mean()), 3))


def kare_oku(p: dict) -> np.ndarray:
    return cv2.cvtColor(resim.oku(PAKET / p["dosya"]), cv2.COLOR_BGR2RGB)


def dogrula() -> None:
    """Bes karede sekiz egim bicimini gercek konumla karsilastirir; konum bulma calistirmaz."""
    p = pozlar()
    egim = np.degrees([[abs(q["roll"]), abs(q["pitch"])] for q in p])
    secilen = [int(egim[:, 0].argmax()), int(egim[:, 1].argmax()), 0, len(p) // 2, len(p) - 1]
    harita, e = izgara.oku(CALISMA / "harita.tif"), eslestir.AlikedLightGlue()
    cikti = {"kareler": [], "ortanca_kayma_m": {}}
    kaymalar: dict[str, list[float]] = {}
    for i in secilen:
        q, satir = p[i], {}
        parca, x0, y0 = aday.parca_kes(harita, np.array([q["e"], q["n"]]), 220.0, 0.25)
        oz = e.ozellik(parca)
        for ad, (pitch, roll) in egim_bicimleri(q["pitch"], q["roll"]).items():
            kuzey, _ = aday.kuzeye_cevir(kare_oku(q), KAMERA, q["yaw"], pitch, roll, q["h"], 0.25, 160.0)
            es = e.esle(e.ozellik(kuzey), oz)
            a = (es.uv_a - (kuzey.shape[0] - 1) / 2) * 0.25 * [1, -1]
            b = np.column_stack(
                [x0 + (es.uv_b[:, 0] + 0.5) * 0.25 - q["e"], y0 - (es.uv_b[:, 1] + 0.5) * 0.25 - q["n"]]
            )
            kayma = float(np.hypot(*np.median(b - a, axis=0))) if len(a) >= 15 else None
            satir[ad] = {"eslesme": len(a), "kayma_m": kayma}
            kaymalar.setdefault(ad, []).append(np.inf if kayma is None else kayma)
        cikti["kareler"].append({"no": i, "roll": egim[i, 0], "pitch": egim[i, 1], "bicimler": satir})
    cikti["ortanca_kayma_m"] = {ad: float(np.median(v)) for ad, v in kaymalar.items()}
    cikti["en_buyuk_kayma_m"] = {ad: float(np.max(v)) for ad, v in kaymalar.items()}
    cikti["secilen"] = min(kaymalar, key=lambda ad: np.median(kaymalar[ad]))
    (CALISMA / "dogrulama.json").write_text(json.dumps(cikti, indent=1), encoding="utf8")
    for ad in kaymalar:
        print(f"{ad:14s}", [round(x, 1) for x in kaymalar[ad]])
    print("secilen", cikti["secilen"], "kareler", secilen)


def kos() -> None:
    """Konumu verilmis 199 kareyi bir kez olcer; olcum gurultusu tek_kare.kare_tanimlari ile ayni dagilimdan gelir."""
    hedef = CALISMA / "kareler.json"
    if hedef.exists():
        raise SystemExit("Zaten olculdu (ADR 0015: bir kez).")
    bicim = json.loads((CALISMA / "dogrulama.json").read_text(encoding="utf8"))["secilen"]
    rng, harita = np.random.default_rng(tohum("vpair")), izgara.oku(CALISMA / "harita.tif")
    dizin = aday.HaritaDizini(harita, aday.DinoTanimlayici())
    motor = KareKonumlayici(KAMERA, eslestir.AlikedLightGlue(), dizin)
    kareler, sonuclar = [], []
    for q in pozlar():
        pitch, roll = egim_bicimleri(q["pitch"], q["roll"])[bicim]
        acik, uzak = rng.uniform(0, 2 * math.pi), 200 * math.sqrt(rng.uniform())
        t = q | {
            "olc_yaw": q["yaw"] + float(np.deg2rad(np.clip(rng.normal(0, 5), -10, 10))),
            "olc_pitch": pitch + float(np.deg2rad(rng.normal(0, 0.7))),
            "olc_roll": roll + float(np.deg2rad(rng.normal(0, 0.7))),
            "olc_h": q["h"] * (1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))),
        }
        gercek = np.array([q["e"], q["n"]])
        on = gercek + uzak * np.array([math.sin(acik), math.cos(acik)])
        s = motor.konumla(kare_oku(q), Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], on))
        en = s.en_iyi
        kareler.append(t | {"aday_havuzu": int((np.hypot(*(dizin.merkezler - on).T) <= motor.yaricap_m).sum())})
        sonuclar.append({
            "no": q["no"], "gercek": gercek.tolist(),
            "hata": None if en is None else float(np.hypot(en.konum.e - gercek[0], en.konum.n - gercek[1])),
            "adaylar": [{"merkez": [float(x) for x in a.merkez], "skor": float(a.aday_skoru),
                         "eslesme": int(a.eslesme_sayisi), "konum": konum_sozluk(a.konum)} for a in s.adaylar],
        })  # fmt: skip
    kayit = {"bolge": "vpair", "grup": "vpair", "rol": "gercek", "kareler": kareler, "sonuclar": {"eski": sonuclar}}
    hedef.write_text(json.dumps(kayit), encoding="utf8")
    print("olculdu", len(kareler))


def ozet() -> None:
    from yol_haritasi_teshis import NEDENLER, kayip_nedeni

    kayit = json.loads((CALISMA / "kareler.json").read_text(encoding="utf8"))
    dogru = json.loads((CALISMA / "dogrulama.json").read_text(encoding="utf8"))
    paket = paket_egit(tablo(oku("tek_kare", "temiz", "aliked-lightglue")), None, OLCEK_TURU)
    t = tablo([kayit])
    kabul = kabul_et(t, {}, paket)
    dilim = np.array([f"{q['no'] // DILIM}" for q in kayit["kareler"]])
    ortu = np.array([q["ortu"] for q in kayit["kareler"]])
    neden = [kayip_nedeni(s) for s in kayit["sonuclar"]["eski"]]
    hata = np.nan_to_num(t.hata, nan=1e9)
    c = {
        "kareler": ozetle(t.hata, kabul, dilim),
        "kabul_sayisi": int(kabul.sum()), "yanlis_guven_sayisi": int((kabul & (hata > AL_M)).sum()),
        "neden": {n: neden.count(n) / len(neden) for n in NEDENLER},
        "dilimler": {d: {"basari": float((hata[dilim == d] <= AL_M).mean()), "kabul": float(kabul[dilim == d].mean())}
                     for d in dict.fromkeys(dilim)},
        "bulunan": int((hata <= AL_M).sum()),
        "ortu": {ad: {"kare": int((ortu == k).sum()), "bulunan": int((hata[ortu == k] <= AL_M).sum())}
                 for k, ad in ORTU.items()},
        "yalniz_baslangic_tahmini": (AL_M / 200) ** 2,  # hicbir sey olcmeden 25 m icinde kalma olasiligi
        "aday_havuzu_ortanca": float(np.median([q["aday_havuzu"] for q in kayit["kareler"]])),
        "yukseklik_m": [min(q["h"] for q in kayit["kareler"]), max(q["h"] for q in kayit["kareler"])],
        "en_buyuk_yatis_derece": math.degrees(max(abs(q["roll"]) for q in kayit["kareler"])),
        "dogrulama": {a: dogru[a] for a in ("secilen", "ortanca_kayma_m", "en_buyuk_kayma_m")},
    }  # fmt: skip
    SONUC.write_text(json.dumps(yuvarla(c), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(json.dumps(yuvarla({k: v for k, v in c.items() if k != "dogrulama"}), ensure_ascii=False))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("hazirla", "dogrula", "kos", "ozet"))
    {"hazirla": hazirla, "dogrula": dogrula, "kos": kos, "ozet": ozet}[a.parse_args().is_]()
