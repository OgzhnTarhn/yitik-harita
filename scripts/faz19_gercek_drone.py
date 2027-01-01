"""Gercek drone kareleri kasirgadan onceki ve sonraki haritada -> results/faz19_gercek_drone.json (olcutler: ADR 0022)

python scripts/faz19_gercek_drone.py odak | dogrula | bak                          (yalniz kesif ucuslari)
python scripts/faz19_gercek_drone.py hareket | kos --kume kesif|olcum --tur tek,yerlesim [--dilim 0/2] | goster | ozet
tur: tek (sistem oldugu gibi), yerlesim (ADR 0023; skorlari faz17_skor.py gercek yazar), genisN (ADR 0022'deki ilk aday)
Veri: gercek_drone.py
"""

import argparse
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import astuple
from pathlib import Path

import cv2
import numpy as np

from bolge_hazirla import HARITA_GSD
from faz3_degisim import kabul_et
from gercek_drone import EPSG, KESIF, KLASOR, ucuslar
from goruntu_hareket import TURLAR, cift_esle, ozellik_cikar, sapma
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import konum_sozluk, tohum
from yitik import aday, eslestir, izgara, resim
from yitik.filtre import FiltreAyari
from yitik.genis_gorus import GenisGorus, GenisParca, kare_gecisi
from yitik.hareket import SAGLAM_IC, GoruntuHareketi, hareket_olc
from yitik.kamera import Kamera, Poz
from yitik.kanit import KanitAyari
from yitik.konumla import KareKonumlayici, Olcum
from yitik.yerlesim import YerlesimDizini
from yol_haritasi_teshis import DOGRU_M, ISINMA, TOHUM, ucus_izi

SONUC, ARA = KOK / "results/faz19_gercek_drone.json", KLASOR / "ara"
HARITALAR = ("once_2017", "once_2015", "sonra_2018", "sonra_2018_kaba")
KABA_GSD, PAY_M = 1.0, 620.0
GENISLIK = 640  # benzetimdeki kameranin genisligi
# Dosyadaki yon manyetik kuzeye gore: sapma yaklasik -3,8 derece, UTM izgarasi icin 0,8 derece daha.
# Kesif ucuslarinda gorulen: 2,6 ve 6,5 derece (odak komutu); ortalamasi alindi.
YON_DUZELTME = -4.5
SUREC = 3  # degerlendirmede yan yana surec; bellek siniri
DILIM = 25  # aralik icin: ardisik 25 kare, yaklasik 450 m


def kare_oku(k: dict) -> np.ndarray:
    g = cv2.cvtColor(resim.oku(KLASOR / f"kare/{k['ad']}.jpg"), cv2.COLOR_BGR2RGB)
    return cv2.resize(g, (GENISLIK, round(g.shape[0] * GENISLIK / g.shape[1])), interpolation=cv2.INTER_AREA)


def kamera(kare: np.ndarray, odak_px: float) -> Kamera:
    """odak_px: 640 piksel genislikteki karenin odak uzakligi."""
    return Kamera(kare.shape[1], kare.shape[0], 2 * math.atan(GENISLIK / 2 / odak_px))


def poz(k: dict) -> Poz:
    """Dosyadaki yon ve yukseklik; kamera butun karelerde dik asagi (90 +- 0,1 derece), egim sifirdir."""
    return Poz(k["e"], k["n"], k["h"], math.radians(k["yaw"] + YON_DUZELTME))


def harita_oku(ad: str, kareler: list[dict], pay_m: float = PAY_M) -> izgara.Raster:
    """Ucusun cevresindeki harita; kaba surum 1 m piksele indirilip geri buyutulur."""
    e, n = (np.array([k[a] for k in kareler]) for a in ("e", "n"))
    sinir = (e.min() - pay_m, n.min() - pay_m, e.max() + pay_m, n.max() + pay_m)
    r = izgara.oku_ortak([KLASOR / f"{ad.removesuffix('_kaba')}.tif"], EPSG, sinir, HARITA_GSD)
    if ad.endswith("_kaba"):
        (h, w), k = r.maske.shape, HARITA_GSD / KABA_GSD
        kucuk = cv2.resize(r.rgb, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
        r.rgb = cv2.resize(kucuk, (w, h), interpolation=cv2.INTER_LINEAR)
    return r


def inen_ucuslar() -> dict[str, list[dict]]:
    return {ad: u for ad, u in ucuslar().items() if all((KLASOR / f"kare/{k['ad']}.jpg").exists() for k in u)}


def odak() -> None:
    """Odagi ve yon tanimini haritasiz denetler: goruntuden olculen yol ile GPS'in yolu karsilastirilir."""
    e = eslestir.AlikedLightGlue()
    for ad, u in inen_ucuslar().items():
        f0, oran, yon = (u[0]["odak"] or 3032.0) / 4000 * GENISLIK, [], []
        for a, b in list(zip(u[:-1], u[1:], strict=True))[:: max(1, len(u) // 40)]:
            yol = np.array([b["e"] - a["e"], b["n"] - a["n"]])
            if not 10 < np.hypot(*yol) < 40:
                continue
            ka, kb = kare_oku(a), kare_oku(b)
            kam = kamera(ka, f0)
            m = cift_esle(e, kam, ozellik_cikar(e, kam, ka, poz(a)), ozellik_cikar(e, kam, kb, poz(b)))
            h = hareket_olc(kam, m[:, :2].astype(float), m[:, 2:].astype(float), poz(a), poz(b))
            if h is not None:
                oran.append(np.hypot(*h.artim) / np.hypot(*yol))
                yon.append(math.degrees(math.remainder(math.atan2(*h.artim) - math.atan2(*yol), 2 * math.pi)))
        ceyrek = [np.round(np.percentile(v, [25, 50, 75]), 3).tolist() for v in (oran, yon)]
        print(ad, u[0]["model"], "odak", round(f0, 1), "cift", len(oran), "yol orani, yon farki", *ceyrek, flush=True)


def dogrula(adim: int = 8) -> None:
    """Kesif ucuslarinda kareyi GPS'teki yerinde haritayla esler: haritalarin sabit kaymasi buradan okunur."""
    e, cikti = eslestir.AlikedLightGlue(), {}
    for harita_adi in HARITALAR:
        satir = []
        for ad in KESIF:
            u = ucuslar()[ad]
            r = harita_oku(harita_adi, u, 200.0)
            for k in u[::adim]:
                kare, p = kare_oku(k), poz(k)
                parca, x0, y0 = aday.parca_kes(r, np.array([k["e"], k["n"]]), 220.0, 0.25)
                if not parca.any(-1).mean() > 0.9:
                    continue
                kuzey, _ = aday.kuzeye_cevir(
                    kare, kamera(kare, k["odak"] / 4000 * GENISLIK), p.yaw, 0, 0, p.h, 0.25, 160.0
                )
                es = e.esle(e.ozellik(kuzey), e.ozellik(parca))
                ic = kuzey[es.uv_a[:, 1].astype(int).clip(0, 639), es.uv_a[:, 0].astype(int).clip(0, 639)].any(-1)
                a = (es.uv_a[ic] - (kuzey.shape[0] - 1) / 2) * 0.25 * [1, -1]
                b = np.column_stack(
                    [x0 + (es.uv_b[ic, 0] + 0.5) * 0.25 - k["e"], y0 - (es.uv_b[ic, 1] + 0.5) * 0.25 - k["n"]]
                )
                fark = b - a
                orta = np.median(fark, axis=0) if len(fark) else np.zeros(2)
                satir.append(
                    (ad, k["ad"], len(a), int((np.hypot(*(fark - orta).T) < 4).sum()), *orta.round(2).tolist())
                )
        iyi = np.array([s[4:] for s in satir if s[3] >= 12 and s[3] >= 0.4 * s[2]])
        kayma = np.median(iyi, axis=0) if len(iyi) else np.zeros(2)
        yayilim = np.percentile(np.hypot(*(iyi - kayma).T), 50).round(2) if len(iyi) else None
        cikti[harita_adi] = {"kare": len(satir), "oturan": len(iyi), "kayma_m": kayma.round(2).tolist(),
                             "yayilim_m": yayilim, "satirlar": satir}  # fmt: skip
        print(harita_adi, {a: v for a, v in cikti[harita_adi].items() if a != "satirlar"}, flush=True)
    ARA.mkdir(parents=True, exist_ok=True)
    (ARA / "dogrulama.json").write_text(json.dumps(cikti), encoding="utf8")


def olculenler(ad: str, u: list[dict]) -> list[dict]:
    """Kare basina olcum gurultusu: tek_kare ile ayni dagilim; harekette pusula ve yukseklik hatasi ucus boyu sabit."""
    rng, kareler = np.random.default_rng(tohum("rescuenet", ad)), []
    pusula, olcek = np.clip(rng.normal(0, 4), -8, 8), 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))
    for i, k in enumerate(u):
        p, aci, uzak = poz(k), rng.uniform(0, 2 * math.pi), 200 * math.sqrt(rng.uniform())
        egim = {a: math.radians(rng.normal(0, 0.7)) for a in ("olc_pitch", "olc_roll")}
        kareler.append({
            "no": i, "dosya": k["ad"], "e": p.e, "n": p.n, "h": p.h, "yaw": p.yaw, "pitch": 0.0, "roll": 0.0, **egim,
            "odak_px": (k["odak"] or 3032.0) / 4000 * GENISLIK,
            "olc_yaw": p.yaw + math.radians(np.clip(rng.normal(0, 5), -10, 10)),
            "olc_h": p.h * (1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))),
            "on": [p.e + uzak * math.sin(aci), p.n + uzak * math.cos(aci)],
            "ucus_yaw": p.yaw + math.radians(pusula + rng.normal(0, 1)), "ucus_h": p.h * olcek,
        })  # fmt: skip
    return kareler


def hareket() -> None:
    """Ard arda karelerin eslesen pikselleri; hem hareket olcumu hem genis gorus bunlari kullanir."""
    e = eslestir.AlikedLightGlue()
    for ad, u in inen_ucuslar().items():
        hedef = ARA / f"hareket_{ad}.npz"
        if hedef.exists():
            continue
        bas, cikti, once = time.time(), {}, None
        for t in olculenler(ad, u):
            kare = kare_oku({"ad": t["dosya"]})
            kam = kamera(kare, t["odak_px"])
            oz = ozellik_cikar(e, kam, kare, Poz(0, 0, t["ucus_h"], t["ucus_yaw"], t["olc_pitch"], t["olc_roll"]))
            if once is not None:
                cikti[f"{t['no'] - 1}_{t['no']}"] = cift_esle(e, kam, once, oz)
            once = oz
        ARA.mkdir(parents=True, exist_ok=True)
        np.savez(hedef, **cikti)
        print(ad, len(u), "kare", round(time.time() - bas), "sn", flush=True)


def kos(kume: str, turlar: list[str], haritalar: list[str], dilim: str) -> None:
    """Her kareyi her haritada konumlar; sonuclar bir kez yazilir, yazilmis olan yeniden olculmez."""
    i, n = map(int, dilim.split("/"))
    e, d = eslestir.AlikedLightGlue(), aday.DinoTanimlayici()
    isler = [(ad, h) for ad in inen_ucuslar() if (ad in KESIF) == (kume == "kesif") for h in haritalar]
    for ad, harita_adi in isler[i::n]:
        u = ucuslar()[ad]
        eksik = [t for t in turlar if not (ARA / f"{ad}__{t}__{harita_adi}.json").exists()]
        if not eksik:
            continue
        kareler, r, dizinler = olculenler(ad, u), harita_oku(harita_adi, u), {}
        artimlar = hareket_girdisi(ad, kareler, saglam=True)["olculen"]
        with np.load(ARA / f"hareket_{ad}.npz") as z:
            cift = {a: z[a] for a in z.files}
        for tur in eksik:
            bas, sonuclar, g, motor, yerlesimli = time.time(), [], None, None, tur == "yerlesim"
            if yerlesimli not in dizinler:
                dizinler[yerlesimli] = (YerlesimDizini if yerlesimli else aday.HaritaDizini)(r, d)
            for t, artim in zip(kareler, artimlar, strict=True):
                kare = kare_oku({"ad": t["dosya"]})
                if motor is None:
                    kam = kamera(kare, t["odak_px"])
                    if tur.startswith("genis"):
                        h = float(np.median([q["olc_h"] for q in kareler]))
                        g = GenisGorus(kam, int(tur.removeprefix("genis")), h)
                        kam = g.kamera
                    motor = KareKonumlayici(
                        kam, e, dizinler[yerlesimli], genis=GenisParca(dizinler[yerlesimli].gsd) if yerlesimli else None
                    )
                if g is not None:
                    m = cift.get(f"{t['no'] - 1}_{t['no']}")
                    kare = g.ekle(kare, None if m is None else kare_gecisi(m[:, :2], m[:, 2:]))
                olcum = Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], np.array(t["on"]))
                s = motor.konumla(kare, olcum, artim)
                sonuclar.append({
                    "no": t["no"], "gercek": [t["e"], t["n"]],
                    "harita_var": bool(aday.parca_kes(r, (t["e"], t["n"]), 80.0, 1.0)[0].any(-1).mean() > 0.9),
                    "adaylar": [{"merkez": [float(x) for x in a.merkez], "skor": float(a.aday_skoru),
                                 "eslesme": int(a.eslesme_sayisi), "konum": konum_sozluk(a.konum)} for a in s.adaylar],
                })  # fmt: skip
            kayit = {"bolge": ad, "grup": ad, "rol": "gercek", "kareler": kareler, "sonuclar": {"eski": sonuclar}}
            (ARA / f"{ad}__{tur}__{harita_adi}.json").write_text(json.dumps(kayit), encoding="utf8")
            print(ad, tur, harita_adi, round(time.time() - bas), "sn", flush=True)


def hareket_girdisi(ad: str, kareler: list[dict], saglam: bool = False) -> dict:
    """Filtrenin harita disindaki girdisi: baslangic tahmini ve goruntuden olculen hareket.

    saglam: az noktali hareketi kabul etmeyen, donuste belirsizligi sureye gore buyuten hareket (ADR 0023).
    """
    with np.load(ARA / f"hareket_{ad}.npz") as z:
        cift = {a: np.split(z[a].astype(float), 2, 1) for a in z.files}
    an = [k["t"] for k in ucuslar()[ad]]
    kam = kamera(np.empty((480, GENISLIK, 3)), kareler[0]["odak_px"])
    g = GoruntuHareketi(kam, lambda a, b: cift[f"{a}_{b}"], **({"en_az_ic": SAGLAM_IC} if saglam else {}))
    adim = []
    for i, t in enumerate(kareler):
        p = Poz(0, 0, t["ucus_h"], t["ucus_yaw"], t["olc_pitch"], t["olc_roll"])
        adim.append(g.ilerle(i, p, an[i] - an[i - 1] if saglam and i else None))
    return {
        "on": np.array(kareler[0]["on"]), "u": 0, "gercek": np.array([[t["e"], t["n"]] for t in kareler]),
        "artim": np.array([a.artim for a in adim]), "adim_std": np.array([a.std_m for a in adim]),
        "tahmin_adim": sum(a.kaynak == "tahmin" for a in adim),
        "olculen": [a.artim if i and a.kaynak == "goruntu" else None for i, a in enumerate(adim)],
    }  # fmt: skip


def ucus_sonucu(kayit: dict, paket, ayar: FiltreAyari, skor: Path | None = None) -> dict:
    """Kayitli harita olcumleri ve goruntuden olculen hareketle filtre ucusu; bir de yalniz hareketle gidilen yol.

    skor: butun yerlerin skor dosyasi; verilirse ADR 0023'teki kanit ve saglam hareket kullanilir.
    """
    kareler = kayit["kareler"]
    k = [paket.karar(s, t["olc_yaw"], t["olc_h"]) for t, s in zip(kareler, kayit["sonuclar"]["eski"], strict=True)]
    x = hareket_girdisi(kayit["bolge"], kareler, saglam=skor is not None)
    x |= {"aday": [q["adaylar"] for q in k], "p": [q["olasiliklar"] for q in k]}
    if skor is None:
        iz = np.array([ucus_izi(x, ayar, t) for t in range(TOHUM)])  # [tohum, kare, (hata, std)]
    else:
        from faz17_filtre import ucus_kos

        ad = {"rol": "gercek", "grup": kayit["bolge"], "ad": kayit["bolge"], "skor": skor}
        q = ucus_kos((x | ad, (True, astuple(KanitAyari()), {}, TOHUM)))
        iz = np.stack([q["hata"], q["std"]], 1).reshape(TOHUM, -1, 2)
    emin = 2 * iz[..., 1] <= DOGRU_M
    yalniz = np.hypot(*(np.cumsum(x["artim"], 0) + x["on"] - x["gercek"]).T)[ISINMA:]
    return {
        "basari": (iz[..., 0] <= DOGRU_M).mean(0), "emin_ama_yanlis": (emin & (iz[..., 0] > DOGRU_M)).mean(0),
        "emin": emin.mean(0), "hata": np.median(iz[..., 0], 0), "yalniz_hareket": (yalniz <= DOGRU_M).astype(float),
        "sapma": sapma(x["artim"], x["gercek"]), "yol_m": float(np.hypot(*np.diff(x["gercek"], axis=0).T).sum()),
        "tahmin_adim": x["tahmin_adim"],
    }  # fmt: skip


def dilimli(v: list[np.ndarray]) -> dict:
    """Once ucus icinde, sonra ucuslar arasinda ortalama; aralik 25 karelik dilimler yeniden cekilerek bulunur."""
    rng, n = np.random.default_rng(0), 2000
    cekim = np.zeros(n)
    for u in v:
        p = np.array_split(np.asarray(u, float), max(1, round(len(u) / DILIM)))
        t, b = np.array([x.sum() for x in p]), np.array([len(x) for x in p])
        i = rng.integers(0, len(p), (n, len(p)))
        cekim += t[i].sum(1) / b[i].sum(1) / len(v)
    alt, ust = np.percentile(cekim, [2.5, 97.5])
    return {"deger": float(np.mean([np.mean(u) for u in v])), "alt": float(alt), "ust": float(ust)}


def kayit_olc(yol: Path, kume: str, paket) -> dict | None:
    """Bir ucusun bir haritadaki tek kare ve ucus olculeri; harita ucusun yarisindan azini kapliyorsa bos."""
    ad, tur, harita_adi = yol.stem.split("__")
    kayit = json.loads(yol.read_text(encoding="utf8"))
    t, var = tablo([kayit]), np.array([s["harita_var"] for s in kayit["sonuclar"]["eski"]])
    if var.mean() < 0.5:
        return None
    kabul, dogru = kabul_et(t, {}, paket), np.nan_to_num(t.hata, nan=1e9) <= DOGRU_M
    skor = KOK / f"veri/sonuc/skor/{kume}/{ad}__parca4__{harita_adi}.npz"
    return {"basari": dogru[var], "kabul": kabul[var], "yanlis_guven": (kabul & ~dogru)[var], "kare": int(var.sum()),
            "iyi_hata": t.hata[dogru & kabul],
            "ucus": ucus_sonucu(kayit, paket, TURLAR[2][1], skor if tur == "yerlesim" else None)}  # fmt: skip


def degerlendir(kume: str) -> dict:
    """Her harita ve gorus bicimi icin tek kare ve ucus olculeri; kayitlar bagimsizdir, yan yana hesaplanir."""
    paketler, cikti = {}, {}
    for yerlesimli in (False, True):
        ek = "_yerlesim" if yerlesimli else ""
        paketler[yerlesimli] = paket_egit(tablo(oku("tek_kare", "temiz", "aliked-lightglue" + ek)), None, OLCEK_TURU)
    yollar = [y for y in sorted(ARA.glob("*__*__*.json")) if (y.stem.split("__")[0] in KESIF) == (kume == "kesif")]
    with ProcessPoolExecutor(SUREC) as havuz:
        isler = [havuz.submit(kayit_olc, y, kume, paketler[y.stem.split("__")[1] == "yerlesim"]) for y in yollar]
        for yol, d in zip(yollar, (i.result() for i in isler), strict=True):
            ad, tur, harita_adi = yol.stem.split("__")
            if d is not None:
                cikti.setdefault(harita_adi, {}).setdefault(tur, {})[ad] = d
    return {h: {tur: birlestir(w) for tur, w in turlar.items()} for h, turlar in cikti.items()}


def birlestir(w: dict[str, dict]) -> dict:
    """Ucuslari tek satira indirir; ucus basina degerler de saklanir."""
    d, iyi = list(w.values()), np.concatenate([x["iyi_hata"] for x in w.values()])
    tek = {o: dilimli([x[o] for x in d]) for o in ("basari", "kabul", "yanlis_guven")}
    ucusta = {o: dilimli([x["ucus"][o] for x in d]) for o in ("basari", "emin", "emin_ama_yanlis", "yalniz_hareket")}
    tek["kabul_ortanca_m"] = float(np.median(iyi)) if len(iyi) else None
    ucusta["ortanca_m"] = float(np.median(np.concatenate([x["ucus"]["hata"] for x in d])))
    tekler = {}
    for ad, x in w.items():
        u = x["ucus"]
        tekler[ad] = {
            "kare": x["kare"],
            "tek_kare": float(np.mean(x["basari"])),
            "sapma": u["sapma"],
            "yol_m": u["yol_m"],
        }
        tekler[ad] |= {o: float(np.mean(u[o])) for o in ("basari", "emin_ama_yanlis", "yalniz_hareket")}
    kare = sum(x["kare"] for x in d)
    return {"ucus": len(d), "kare": kare, "tek_kare": tek, "ucusta": ucusta, "ucuslar": tekler}


def goster(c: dict) -> None:
    for h, turlar in c.items():
        for tur, x in turlar.items():
            t, u = x["tek_kare"], x["ucusta"]
            yuzde = [f"{a} {100 * v['deger']:5.1f}" for a, v in (*list(t.items())[:3], *list(u.items())[:4])]
            print(f"{h:16s}{tur:8s}", x["ucus"], x["kare"], *yuzde, "ortanca", round(u["ortanca_m"], 1), sep="  ")


def ozet() -> None:
    """Olcum ucuslari, ADR 0022'deki olcutlerle; kesif ucuslari ayrica yazilir."""
    c = {k: degerlendir(k) for k in ("olcum", "kesif")}
    o, olcut = c["olcum"], {}
    for tur in ("tek", "yerlesim"):
        u = o["once_2017"][tur]["ucusta"]
        olcut[tur] = {
            "ucus_2017": u["basari"]["deger"] >= 0.8 and u["emin_ama_yanlis"]["deger"] <= 0.05,
            "tek_kare_guven": all(h[tur]["tek_kare"]["yanlis_guven"]["deger"] <= 0.03 for h in o.values()),
        }
    a, b = (o["once_2017"][t]["tek_kare"] for t in ("tek", "yerlesim"))
    fark = {k: b[k]["deger"] - a[k]["deger"] for k in ("basari", "yanlis_guven")}
    olcut["benimsenir"] = fark["basari"] >= 0.10 and fark["yanlis_guven"] <= 0.01
    SONUC.write_text(json.dumps(c | {"olcut": olcut}, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    goster(o)
    print(olcut)


def bak() -> None:
    """Kesif karelerini ve ayni yerin haritalarini yan yana koyar."""
    satirlar = []
    for ad in KESIF:
        u = ucuslar()[ad]
        rasterlar = [harita_oku(h, u, 200.0) for h in HARITALAR]
        for k in u[10 :: len(u) // 3]:
            kare = kare_oku(k)
            kuzey, _ = aday.kuzeye_cevir(
                kare, kamera(kare, k["odak"] / 4000 * GENISLIK), poz(k).yaw, 0, 0, k["h"], 0.25, 110.0
            )
            satirlar.append(
                np.hstack([kuzey] + [aday.parca_kes(r, (k["e"], k["n"]), 110.0, 0.25)[0] for r in rasterlar])
            )
    ARA.mkdir(parents=True, exist_ok=True)
    resim.yaz(ARA / "bak.jpg", cv2.cvtColor(np.vstack(satirlar), cv2.COLOR_RGB2BGR))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("odak", "dogrula", "bak", "hareket", "kos", "goster", "ozet"))
    a.add_argument("--kume", choices=("kesif", "olcum"), default="kesif")
    a.add_argument("--tur", default="tek")
    a.add_argument("--harita", default=",".join(HARITALAR))
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    if a.is_ == "kos":
        kos(a.kume, a.tur.split(","), a.harita.split(","), a.dilim)
    elif a.is_ == "goster":
        goster(degerlendir(a.kume))
    else:
        {"odak": odak, "dogrula": dogrula, "bak": bak, "hareket": hareket, "ozet": ozet}[a.is_]()
