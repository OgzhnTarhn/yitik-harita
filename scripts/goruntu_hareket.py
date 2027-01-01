"""Hareketi goruntuden olcer ve filtreyi bilmedigi gurultuyle sinar -> results/faz13_hareket.json (olcutler: ADR 0016)

python scripts/goruntu_hareket.py esle [--ek _yeni] [--dilim 0/2] | vpair | hazirla [--ek _yeni] | sec | ozet --tur 1|2
"""

import argparse
import json
import math
import pickle
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import gercek_kare
from faz3_ozet import aralik
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import KAMERA, VERI, kare_yap, tohum
from yitik import aday, eslestir, izgara, yorunge
from yitik.filtre import FiltreAyari
from yitik.hareket import SAGLAM_IC, Adim, GoruntuHareketi
from yitik.kamera import Kamera, Poz
from yol_haritasi_teshis import DOGRU_M, ISINMA, ROLLER, TOHUM, kararlar, ucus_izi

ARA = KOK / "veri/sonuc/hareket"
KAYIP_KARE, KARE_S = 3, 2.0  # 10 m/s hizla 20 metrede bir kare
RUZGAR_MS, RUZGAR_KARE = 6.0, 5
SAPMA_SINIRI, DUSUS_SINIRI, YANLIS_SINIRI = 0.03, 0.10, 0.05
GORUNTULU = ("G1", "G2", "G3", "G4")
PARCA_M = 800.0
SUREC = 8
OLCULER = ("basari", "emin", "emin_ama_yanlis", "arama_disi")
ARAMA_DISI_M = 200.0  # filtre bundan cok saparsa gercekte harita aramasi da kacirabilirdi
# Duzeltme adaylari: (filtre ayari, hareketin bildirdigi belirsizlik filtreye verilsin mi)
ADAYLAR = {
    "bugunku": (FiltreAyari(), False),
    "belirsizlik": (FiltreAyari(), True),
    "belirsizlik_onsel": (FiltreAyari(yon_std=math.radians(4), olcek_std=0.03), True),
    "belirsizlik_genis": (FiltreAyari(yon_std=math.radians(8), olcek_std=0.06), True),
    "belirsizlik_genis_yuruyus": (
        FiltreAyari(yon_std=math.radians(8), olcek_std=0.06, yon_yuruyus=math.radians(1)), True
    ),
}  # fmt: skip
TURLAR = {1: (("",), *ADAYLAR["bugunku"]), 2: (("_yeni", "_yeni2"), *ADAYLAR["belirsizlik_onsel"])}
OKUMALAR = {"hatasiz": None, "goruntu_payi": 0.0, "tam": 1.0}  # sapma hangi algilayici hatasiyla olculur


def olculen(t: dict, kat: float | None = 1.0) -> Poz:
    """Algilayici olcumu; kat hatayi buyutur, 0 iken yalniz egim hatasi kalir, None iken hic hata yoktur."""
    if kat is None:
        return Poz(0.0, 0.0, *(t[a] for a in ("h", "yaw", "pitch", "roll")))
    return Poz(0.0, 0.0, t["h"] + kat * (t["olc_h"] - t["h"]), t["yaw"] + kat * (t["olc_yaw"] - t["yaw"]),
               *(t[a] + max(kat, 1.0) * (t[f"olc_{a}"] - t[a]) for a in ("pitch", "roll")))  # fmt: skip


def kayip_bas(bolge: str, u: int, n: int) -> int:
    """Kayiptan onceki son saglam kare; kayip isinmadan sonra baslar ve ucus bitmeden biter."""
    return int(np.random.default_rng(tohum("kayip", bolge, u)).integers(ISINMA, n - KAYIP_KARE - 1))


def ozellik_cikar(e, kamera: Kamera, kare: np.ndarray, p: Poz):
    """Konum bulmanin kullandigi kuzeye cevrilmis parcadan ozellik ve pikselleri kareye geri tasiyan donusum."""
    parca, h = aday.kuzeye_cevir(kare, kamera, p.yaw, p.pitch, p.roll, p.h, 0.25, 160.0)
    return e.ozellik(parca), np.linalg.inv(h)


def cift_esle(e, kamera: Kamera, a, b) -> np.ndarray:
    """Iki karenin eslesen pikselleri (m, 4): ua, va, ub, vb."""
    es = e.esle(a[0], b[0])
    uv, ic = [], np.ones(len(es.uv_a), bool)
    for p, h in ((es.uv_a, a[1]), (es.uv_b, b[1])):
        q = np.column_stack([p, np.ones(len(p))]).astype(float) @ h.T
        q = q[:, :2] / q[:, 2:]
        ic &= (q >= 0).all(1) & (q[:, 0] < kamera.genislik) & (q[:, 1] < kamera.yukseklik)
        uv.append(q)
    return np.hstack(uv)[ic].astype(np.float32)


def ciftler(kareler: list[dict], bolge: str) -> list[tuple[int, int]]:
    """Art arda kareler ve her ucusta kaybin iki yanindaki kareler."""
    c = []
    for u in sorted({t["ucus"] for t in kareler}):
        i = [j for j, t in enumerate(kareler) if t["ucus"] == u]
        c += list(zip(i[:-1], i[1:], strict=True))
        k = kayip_bas(bolge, u, len(i))
        c.append((i[k], i[k + KAYIP_KARE + 1]))
    return c


def esle_ve_yaz(hedef, e, kamera: Kamera, kareler: list[dict], goruntu, cift) -> None:
    """Ciftlerin eslesmelerini bir kez hesaplayip saklar; olcum bunun ustunde kosar."""
    oz = [ozellik_cikar(e, kamera, goruntu(t), olculen(t)) for t in kareler]
    bas = time.perf_counter()
    cikti = {f"{i}_{j}": cift_esle(e, kamera, oz[i], oz[j]) for i, j in cift}
    ms = 1000 * (time.perf_counter() - bas) / len(cift)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    np.savez(hedef, ms=ms, **cikti)
    print(hedef.stem, len(kareler), "kare", len(cift), "cift", f"{ms:.0f} ms", flush=True)


def esle(ek: str, dilim: str, veri=VERI) -> None:
    i, n = map(int, dilim.split("/"))
    e = eslestir.AlikedLightGlue()
    kayitlar = [b for b in oku("ucus", "temiz", "aliked-lightglue" + ek) if b["kareler"] and "eski" in b["sonuclar"]]
    for b in kayitlar[i::n]:
        hedef = ARA / ("ucus" + ek) / f"{b['bolge']}.npz"
        if hedef.exists():
            continue
        drone = izgara.oku(veri / b["bolge"] / "drone.tif")
        c = ciftler(b["kareler"], b["bolge"])
        esle_ve_yaz(hedef, e, KAMERA, b["kareler"], lambda t, d=drone: kare_yap(t, d, "temiz")[0], c)


def parcala(yol: np.ndarray, uzunluk: float) -> list[tuple[int, int]]:
    """Yolu en az `uzunluk` metrelik ardisik parcalara boler; sondaki kisa artik atilir."""
    parca, bas, git = [], 0, 0.0
    for i, d in enumerate(np.hypot(*np.diff(yol, axis=0).T), 1):
        git += d
        if git >= uzunluk:
            parca.append((bas, i))
            bas, git = i, 0.0
    return parca


def vpair_kareleri() -> list[dict]:
    """Gercek kareler; pusula ve yukseklik hatasi ucus benzetimindeki gibi her parcada bir kez cekilir."""
    bicim = json.loads((gercek_kare.CALISMA / "dogrulama.json").read_text(encoding="utf8"))["secilen"]
    p = gercek_kare.pozlar()
    parca = parcala(np.array([[q["e"], q["n"]] for q in p]), PARCA_M)
    kareler = []
    for no, (a, b) in enumerate(parca):
        rng = np.random.default_rng(tohum("vpair-hareket", no))
        pusula, olcek = np.clip(rng.normal(0, 4), -8, 8), 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))
        for q in p[a : b + 1]:
            pitch, roll = gercek_kare.egim_bicimleri(q["pitch"], q["roll"])[bicim]
            kareler.append({
                "dosya": q["dosya"], "ucus": no, "e": q["e"], "n": q["n"], "h": q["h"], "yaw": q["yaw"],
                "pitch": pitch, "roll": roll, "olc_h": q["h"] * olcek,
                "olc_yaw": q["yaw"] + math.radians(pusula + rng.normal(0, 1)),
                "olc_pitch": pitch + math.radians(rng.normal(0, 0.7)),
                "olc_roll": roll + math.radians(rng.normal(0, 0.7)),
            })  # fmt: skip
    return kareler


def vpair() -> None:
    kareler = vpair_kareleri()
    c = [(i, i + 1) for i in range(len(kareler) - 1) if kareler[i]["ucus"] == kareler[i + 1]["ucus"]]
    esle_ve_yaz(ARA / "vpair.npz", eslestir.AlikedLightGlue(), gercek_kare.KAMERA, kareler, gercek_kare.kare_oku, c)


def hareketler(
    kamera: Kamera, kareler: list[dict], ilk: int, kayit, kat=1.0, kayip=None, ruzgar=None, saglam=False
) -> list[Adim]:
    """Kayitli eslesmelerle bir ucusun hareket adimlari; kayip: goruntusuz adimlar, ruzgar: o sirada gorulmeyen adim.

    saglam: az noktali hareketi kabul etmeyen, donuste belirsizligi buyuten hareket (ADR 0023).
    """

    def eslesme(i, j):
        m = kayit[f"{ilk + i}_{ilk + j}"]
        return m[:, :2].astype(float), m[:, 2:].astype(float)

    g, adimlar = GoruntuHareketi(kamera, eslesme, **({"en_az_ic": SAGLAM_IC} if saglam else {})), []
    kayip = kayip or range(0)
    for i, t in enumerate(kareler):
        if ruzgar is not None and len(kayip) and i == kayip[0]:
            g._hiz = g._hiz - ruzgar  # yol sabit: arac itildiyse kendi bildigi hiz gercekten bu kadar eksiktir
        adimlar.append(g.ilerle(None if i in kayip else i, olculen(t, kat), KARE_S if saglam else None))
    return adimlar


def olculen_artimlar(bolge: str, kareler: list[dict], ek: str) -> list[np.ndarray | None]:
    """Her karenin, onceki kareden goruntuyle olculen yolu; ucus basinda ve olculemeyen adimda None."""
    cikti = []
    with np.load(ARA / ("ucus" + ek) / f"{bolge}.npz") as z:
        for u in dict.fromkeys(t["ucus"] for t in kareler):
            sira = [j for j, t in enumerate(kareler) if t["ucus"] == u]
            kayit = {a: z[a] for a in z.files if a != "ms" and sira[0] <= int(a.split("_")[0]) <= sira[-1]}
            adim = hareketler(KAMERA, [kareler[j] for j in sira], sira[0], kayit, saglam=True)
            cikti += [q.artim if i and q.kaynak == "goruntu" else None for i, q in enumerate(adim)]
    return cikti


def sapma(artim: np.ndarray, yol: np.ndarray) -> float:
    """Yolun sonundaki hatanin gidilen yola orani."""
    return float(np.hypot(*(artim.sum(0) - (yol[-1] - yol[0]))) / np.hypot(*np.diff(yol, axis=0).T).sum())


def sapma_ozeti(s: list[float]) -> dict:
    return {
        "ucus": len(s),
        "ortanca": float(np.median(s)),
        "p90": float(np.percentile(s, 90)),
        "en_buyuk": max(s),
        "sinirda": float(np.mean(np.array(s) <= SAPMA_SINIRI)),
    }


def olcut1(d: dict) -> dict[str, bool]:
    return {"1a": d["goruntu_payi"]["p90"] <= SAPMA_SINIRI, "1b": d["tam"]["ortanca"] <= SAPMA_SINIRI}


def olcut2(roller: dict) -> bool:
    """Iki rolde de dusus en cok 10 puan, emin ama yanlis en cok %5."""
    return all(
        r["basari_farki"]["deger"] >= -DUSUS_SINIRI and r["emin_ama_yanlis"]["deger"] <= YANLIS_SINIRI
        for r in roller.values()
    )


def adim_ozeti(adimlar: list[Adim], yol: np.ndarray) -> list[tuple[bool, float, float]]:
    """Ilk kareden sonraki her adim: olculdu mu, eksen basina hata, bildirilen std."""
    f = np.array([a.artim for a in adimlar[1:]]) - np.diff(yol, axis=0)
    return [(a.kaynak == "goruntu", float(np.hypot(*d) / math.sqrt(2)), a.std_m)
            for a, d in zip(adimlar[1:], f, strict=True)]  # fmt: skip


def yol_olc(ucus) -> tuple[dict[str, float], list]:
    """Bir ucusun uc okumayla sapmasi ve adim adim hatasi. ucus: (kamera, kareler, ilk kare no, eslesme kaydi)."""
    yol, s, adim = np.array([[t["e"], t["n"]] for t in ucus[1]]), {}, []
    for ad, kat in OKUMALAR.items():
        a = hareketler(*ucus, kat)
        s[ad] = sapma(np.array([x.artim for x in a]), yol)
        if ad == "goruntu_payi":
            adim = adim_ozeti(a, yol)
    return s, adim


def hareket_olcumu(sonuc: list[tuple[dict[str, float], list]]) -> dict:
    """Butun ucuslarda sapma, adim hatasi ve bildirilen belirsizlik."""
    s, adim = {ad: [q[ad] for q, _ in sonuc] for ad in OKUMALAR}, [x for _, a in sonuc for x in a]
    olculdu, hata, std = (np.array(x) for x in zip(*adim, strict=True))
    c = {ad: sapma_ozeti(v) for ad, v in s.items()}
    return c | {
        "adim": len(adim), "olculen_adim": float(olculdu.mean()),
        "adim_hatasi_rms_m": float(np.sqrt(np.mean(hata[olculdu] ** 2))),
        "bildirilen_std_rms_m": float(np.sqrt(np.mean(std[olculdu] ** 2))),
        "olcut": olcut1(c),
    }  # fmt: skip


def yon(*anahtar) -> np.ndarray:
    aci = np.random.default_rng(tohum(*anahtar)).uniform(0, 2 * math.pi)
    return RUZGAR_MS * KARE_S * np.array([math.sin(aci), math.cos(aci)])


def durumlar(x: dict, kareler: list[dict], ilk: int, kayit) -> dict[str, dict]:
    """ADR 0016'daki durumlar: ayni ucusun hareketi ve harita olcumleri degistirilmis kopyalari."""
    k, n = (x["bolge"], x["u"]), len(kareler)
    b = kayip_bas(*k, n)
    kayip = range(b + 1, b + 1 + KAYIP_KARE)
    yol = np.array([[t["e"], t["n"]] for t in kareler])

    def goruntu(kareler=kareler, **s):
        a = hareketler(KAMERA, kareler, ilk, kayit, **s)
        return {"artim": np.array([q.artim for q in a]), "adim_std": np.array([q.std_m for q in a])}

    rng = np.random.default_rng(tohum("egim", *k))
    bagimsiz = [t | {f"olc_{a}": t[a] + math.radians(rng.normal(0, 0.7)) for a in ("pitch", "roll")} for t in kareler]
    kor = {"p": [np.empty(0) if i in kayip else p for i, p in enumerate(x["p"])]}
    kotu = yorunge.odometri_uret(
        yol, yorunge.OdometriModeli(0.04, math.radians(1.0), 0.6), np.random.default_rng(tohum("iki-kat", *k))
    )
    esinti = x["artim"].copy()
    r = int(np.random.default_rng(tohum("ruzgar-ani", *k)).integers(ISINMA, n - RUZGAR_KARE))
    esinti[r : r + RUZGAR_KARE] -= yon("ruzgar", *k)
    return {
        "G1": x | goruntu(),
        "G1k": x | goruntu(bagimsiz),
        "G2": x | goruntu(kat=2.0),
        "G3": x | goruntu(kayip=kayip) | kor,
        "G4": x | goruntu(kayip=kayip, ruzgar=yon("ruzgar", *k)) | kor,
        "E1": x | {"artim": np.vstack([np.zeros(2), kotu])},
        "E2": x | {"artim": esinti},
    }


def ucus_hazirla(veri) -> dict:
    """Bir ucusun hareketle ilgili her seyi: sapma, bozulma durumlari, kayiptan sonra goruntu yeniden eslesti mi."""
    x, ucus = veri
    _, kareler, ilk, kayit = ucus
    b = kayip_bas(x["bolge"], x["u"], len(kareler))
    kayip = range(b + 1, b + 1 + KAYIP_KARE)
    donus = hareketler(*ucus, kayip=kayip)[kayip[-1] + 1].kaynak == "goruntu"
    yol = np.array([[t["e"], t["n"]] for t in kareler])
    durum = {"taban": x} | durumlar(x, kareler, ilk, kayit)
    return {"durum": durum, "donus": donus, "olcum": yol_olc(ucus), "yapay": sapma(x["artim"], yol)}


def hazirla(ek: str) -> None:
    """Hareketi bir kez hesaplayip saklar; filtre ayarlari bunun ustunde sinanir."""
    kayitlar, isler = {b["bolge"]: b["kareler"] for b in oku("ucus", "temiz", "aliked-lightglue" + ek)}, []
    for x in kararlar(ek):
        i = [j for j, t in enumerate(kayitlar[x["bolge"]]) if t["ucus"] == x["u"]]
        with np.load(ARA / ("ucus" + ek) / f"{x['bolge']}.npz") as z:
            kayit = {a: z[a] for a in z.files if a != "ms" and i[0] <= int(a.split("_")[0]) <= i[-1]}
        isler.append((x, (KAMERA, [kayitlar[x["bolge"]][j] for j in i], i[0], kayit)))
    with ProcessPoolExecutor(SUREC) as havuz:
        sonuc = list(havuz.map(ucus_hazirla, isler))
    (ARA / f"durum{ek}.pkl").write_bytes(pickle.dumps(sonuc))
    print("hazir", ek or "ilk", len(sonuc), "ucus")


def filtre_kos(veri) -> dict[str, list]:
    """Bir ucusu butun durumlarda uc tohumla kosar. std_ver: hareketin bildirdigi belirsizlik filtreye verilir."""
    durum, ayar, taban_ayari, std_ver = veri
    satir = {}
    for ad, y in durum.items():
        if not std_ver:
            y = {a: v for a, v in y.items() if a != "adim_std"}
        satir[ad] = [
            [(h <= DOGRU_M, 2 * q <= DOGRU_M, 2 * q <= DOGRU_M < h, h > ARAMA_DISI_M)
             for h, q in ucus_izi(y, taban_ayari if ad == "taban" else ayar, t)]
            for t in range(TOHUM)
        ]  # fmt: skip
    return satir


def filtre_olcumu(havuz, hazir: list[dict], ayar: FiltreAyari, std_ver: bool) -> dict:
    """Her durumu verilen ayarla kosar; taban her zaman bugunku ayar ve yapay harekettir."""
    satir, kunye = {}, []
    sonuc = havuz.map(filtre_kos, [(q["durum"], ayar, FiltreAyari(), std_ver) for q in hazir])
    for q, sonuc_u in zip(hazir, sonuc, strict=True):
        x = q["durum"]["taban"]
        for ad, tohumlar in sonuc_u.items():
            satir.setdefault(ad, []).extend(a for s in tohumlar for a in s)
        kunye += [(x["rol"], x["grup"], t) for t, s in enumerate(sonuc_u["taban"]) for _ in s]
    rol, grup, no = (np.array(v) for v in zip(*kunye, strict=True))
    d = {ad: np.array(v, float) for ad, v in satir.items()}
    c = {}
    for ad, v in d.items():
        c[ad] = {"roller": {}}
        for r in ROLLER:
            m = rol == r
            c[ad]["roller"][r] = {o: aralik(v[m, j], grup[m]) for j, o in enumerate(OLCULER)}
            c[ad]["roller"][r]["basari_farki"] = aralik(v[m, 0], grup[m], d["taban"][m, 0])
        if ad != "taban":
            c[ad]["tuttu"] = olcut2(c[ad]["roller"])
    ilk = {r: aralik(d["taban"][(rol == r) & (no == 0), 0], grup[(rol == r) & (no == 0)])["deger"] for r in ROLLER}
    return c | {"taban_tek_tohum": ilk, "is_tuttu": all(c[g]["tuttu"] for g in GORUNTULU)}


def yuvarla(x):
    if isinstance(x, dict):
        return {k: yuvarla(v) for k, v in x.items()}
    return round(x, 4) if isinstance(x, float) else x


def oku_hazir(ekler: tuple[str, ...]) -> list[dict]:
    return [q for ek in ekler for q in pickle.loads((ARA / f"durum{ek}.pkl").read_bytes())]


def gercek_kare_olcumu() -> dict:
    kareler, gercek = vpair_kareleri(), []
    with np.load(ARA / "vpair.npz") as z:
        kayit = {a: z[a] for a in z.files}
    for no in sorted({t["ucus"] for t in kareler}):
        i = [j for j, t in enumerate(kareler) if t["ucus"] == no]
        gercek.append((gercek_kare.KAMERA, [kareler[j] for j in i], i[0], kayit))
    return hareket_olcumu([yol_olc(u) for u in gercek])


def gercek_ucus(ayar: FiltreAyari) -> dict:
    """199 gercek kare tek ucus olarak: hareket goruntuden, harita olcumu ADR 0015 kosusundan. Kapi degil, gosterim."""
    kareler, no = vpair_kareleri(), tohum("vpair-ucus")
    with np.load(ARA / "vpair.npz") as z:
        cift = {(kareler[i]["dosya"], kareler[i + 1]["dosya"]): z[f"{i}_{i + 1}"]
                for i in range(len(kareler) - 1) if f"{i}_{i + 1}" in z.files}  # fmt: skip
    rng = np.random.default_rng(no)
    pusula, olcek = np.clip(rng.normal(0, 4), -8, 8), 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))
    tek = list({t["dosya"]: t for t in kareler}.values())
    tek = [t | {"olc_h": t["h"] * olcek, "olc_yaw": t["yaw"] + math.radians(pusula + rng.normal(0, 1))} for t in tek]

    def eslesme(a, b):
        m = cift[a, b].astype(float)
        return m[:, :2], m[:, 2:]

    g = GoruntuHareketi(gercek_kare.KAMERA, eslesme)
    adim = [g.ilerle(t["dosya"], olculen(t)) for t in tek]
    olcum = json.loads((gercek_kare.CALISMA / "kareler.json").read_text(encoding="utf8"))
    paket = paket_egit(tablo(oku("tek_kare", "temiz", "aliked-lightglue")), None, OLCEK_TURU)
    k = [paket.karar(s, t["olc_yaw"], t["olc_h"])
         for t, s in zip(olcum["kareler"], olcum["sonuclar"]["eski"], strict=True)]  # fmt: skip
    assert [t["dosya"] for t in olcum["kareler"]] == [t["dosya"] for t in tek]
    gercek = np.array([[t["e"], t["n"]] for t in tek])
    aci, uzak = rng.uniform(0, 2 * math.pi), 200 * math.sqrt(rng.uniform())
    x = {"on": gercek[0] + uzak * np.array([math.sin(aci), math.cos(aci)]), "u": 0, "gercek": gercek,
         "artim": np.array([a.artim for a in adim]), "adim_std": np.array([a.std_m for a in adim]),
         "aday": [q["adaylar"] for q in k], "p": [q["olasiliklar"] for q in k]}  # fmt: skip
    iz = np.array([q for t in range(TOHUM) for q in ucus_izi(x, ayar, t)])
    yalniz = np.nan_to_num([np.nan if s["hata"] is None else s["hata"] for s in olcum["sonuclar"]["eski"]], nan=1e9)
    return {
        "kare": len(tek), "yol_m": float(np.hypot(*np.diff(gercek, axis=0).T).sum()),
        "pusula_hatasi_derece": float(pusula),
        "yalniz_harita_basari": float(np.mean(yalniz[ISINMA:] <= DOGRU_M)),
        "basari": float(np.mean(iz[:, 0] <= DOGRU_M)),
        "ortanca_m": float(np.median(iz[:, 0])), "en_buyuk_m": float(iz[:, 0].max()),
        "emin": float(np.mean(2 * iz[:, 1] <= DOGRU_M)),
        "emin_ama_yanlis": float(np.mean((2 * iz[:, 1] <= DOGRU_M) & (iz[:, 0] > DOGRU_M))),
        "yalniz_hareket_sapma": sapma(x["artim"], gercek),
    }  # fmt: skip


def yaz(ad: str, c: dict) -> None:
    c = yuvarla(c)
    (KOK / "results" / ad).write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for a in ("benzetim", "gercek_kare"):
        if a in c:
            print(a, {k: v for k, v in c[a].items() if k in (*OKUMALAR, "yapay_hareket", "olcut")})
    for ad, v in [*c["filtre"].items(), *((f"onceki {a}", v) for a, v in c.get("onceki_ayar", {}).items())]:
        print(ad, v if not isinstance(v, dict) or "roller" not in v else
              (v.get("tuttu"), {r: {o: q["deger"] for o, q in w.items()} for r, w in v["roller"].items()}))  # fmt: skip


def ozet(tur: int) -> None:
    ekler, ayar, std_ver = TURLAR[tur]
    hazir = oku_hazir(ekler)
    with ProcessPoolExecutor(SUREC) as havuz:
        f = filtre_olcumu(havuz, hazir, ayar, std_ver)
        # duzeltme gercekten gerekli miydi: ayni yeni ucuslar bugunku ayarla
        onceki = filtre_olcumu(havuz, hazir, *ADAYLAR["bugunku"]) if tur == 2 else None
    ms = [float(np.load(p)["ms"]) for ek in ekler for p in sorted((ARA / f"ucus{ek}").glob("*.npz"))]
    ek_bilgi = {"yapay_hareket": sapma_ozeti([q["yapay"] for q in hazir]), "esleme_ms": float(np.median(ms))}
    ek_bilgi["kayiptan_sonra_eslesen"] = float(np.mean([q["donus"] for q in hazir]))
    c = {"benzetim": hareket_olcumu([q["olcum"] for q in hazir]) | ek_bilgi, "filtre": f}
    if tur == 1:
        c["gercek_kare"] = gercek_kare_olcumu()
    else:
        c |= {"onceki_ayar": onceki, "gercek_ucus": gercek_ucus(ayar)}
        print("gercek_ucus", yuvarla(c["gercek_ucus"]))
    yaz(f"faz13_hareket{'' if tur == 1 else f'_{tur}'}.json", c)


def sec() -> None:
    """Duzeltme adaylarini, gorulmus 0-2 numarali ucuslarda yan yana koyar."""
    hazir, c = oku_hazir(("",)), {}
    with ProcessPoolExecutor(SUREC) as havuz:
        for ad, (ayar, std_ver) in ADAYLAR.items():
            f = filtre_olcumu(havuz, hazir, ayar, std_ver)
            c[ad] = {"is_tuttu": f["is_tuttu"], "tutan": [g for g in GORUNTULU if f[g]["tuttu"]]}
            for g in GORUNTULU:
                w = f[g]["roller"].values()
                c[ad][g] = {
                    "en_kotu_fark": min(r["basari_farki"]["deger"] for r in w),
                    "en_kotu_yanlis": max(r["emin_ama_yanlis"]["deger"] for r in w),
                }
            c[ad]["en_kotu_fark"] = min(c[ad][g]["en_kotu_fark"] for g in GORUNTULU)
            c[ad]["en_kotu_yanlis"] = max(c[ad][g]["en_kotu_yanlis"] for g in GORUNTULU)
            c[ad]["tutan_sayisi"] = len(c[ad]["tutan"])
            print(ad, c[ad], flush=True)
    (KOK / "results/faz13_hareket_secim.json").write_text(json.dumps(yuvarla(c), indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("esle", "vpair", "hazirla", "sec", "ozet"))
    a.add_argument("--ek", default="")
    a.add_argument("--dilim", default="0/1")
    a.add_argument("--tur", type=int, choices=TURLAR, default=1)
    s = a.parse_args()
    {
        "esle": lambda: esle(s.ek, s.dilim),
        "vpair": vpair,
        "hazirla": lambda: hazirla(s.ek),
        "sec": sec,
        "ozet": lambda: ozet(s.tur),
    }[s.is_]()
