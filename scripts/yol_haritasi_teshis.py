"""Kaybin nereden geldigini gosteren kesif olcumleri -> results/yol_haritasi.json (yalniz gelistirme verisi).

Bunlar kabul olcumu degildir: secenekler ayni veride denendi, secilen ayar yeni bir olcutle yeniden sinanmalidir.
Kullanim: kayip | arama --dilim i/n | kararlar | filtre --secenek AD | ozet
"""

import argparse
import json
import pickle

import numpy as np

import tek_kare
from guven_ortak import KOK, OLCEK_TURU, oku, paket_egit, tablo
from yitik import aday, izgara
from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi
from yitik.konumla import KareKonumlayici, Olcum

ARA = KOK / "veri/sonuc/teshis"
ROLLER = ("kontrol", "degismis")
NEDENLER = ("basari", "secim", "esleme", "arama")
ARAMALAR = {"k5": (5, 1.0), "k10": (10, 1.0), "k20": (20, 1.0), "k5_yakin": (5, 0.25)}  # aday sayisi, on hata carpani
SECENEKLER = {
    "simdiki": FiltreAyari(yumusatma=1.0, rastgele_oran=0.0),
    "kurtarma_2": FiltreAyari(yumusatma=1.0, rastgele_oran=0.02, kurtarma_kaniti=0.0),
    "kurtarma_5": FiltreAyari(yumusatma=1.0, rastgele_oran=0.05, kurtarma_kaniti=0.0),
    "yumusatma": FiltreAyari(rastgele_oran=0.0, yumusatma=0.5),
}
TOHUM, ISINMA, YAKIN_M, DOGRU_M = 3, 10, 60.0, 25.0


def grup_ortalamasi(gruplar: dict, rol: str) -> list[float]:
    """Once grup icinde, sonra gruplar arasinda ortalama."""
    return [
        round(float(x), 4) for x in np.mean([np.mean(v, axis=0) for (r, _), v in gruplar.items() if r == rol], axis=0)
    ]


def kayip_nedeni(s: dict) -> str:
    """Bulunamayan kare: dogru yer aday degildi (arama), adaydi ama eslesmedi, ya da yanlis aday secildi."""
    g = np.array(s["gercek"])
    if s["hata"] is not None and s["hata"] <= DOGRU_M:
        return "basari"
    konumlar = [a["konum"] for a in s["adaylar"] if a["konum"]]
    if any(np.hypot(k["e"] - g[0], k["n"] - g[1]) <= DOGRU_M for k in konumlar):
        return "secim"
    return "esleme" if any(np.abs(np.array(a["merkez"]) - g).max() <= YAKIN_M for a in s["adaylar"]) else "arama"


def kayip() -> dict:
    sonuc = {}
    for es in ("aliked-lightglue", "loftr", "roma"):
        gruplar = {}
        for b in oku("tek_kare", "temiz", es):
            for s in b["sonuclar"].get("eski", []):
                n = kayip_nedeni(s)
                gruplar.setdefault((b["rol"], b["grup"]), []).append([n == x for x in NEDENLER])
        sonuc[es] = {}
        for rol in sorted({r for r, _ in gruplar}):
            oran = dict(zip(NEDENLER, grup_ortalamasi(gruplar, rol), strict=True))
            sonuc[es][rol] = {"grup": sum(r == rol for r, _ in gruplar)} | oran
        if es == "aliked-lightglue":
            basari = [float(np.mean(v, axis=0)[0]) for v in gruplar.values()]
            sonuc["yer_arasi"] = {"en_dusuk": round(min(basari), 4), "en_yuksek": round(max(basari), 4)}
    return sonuc


def arama(dilim: str) -> None:
    """Her gruptan bir bolgede dogru yerin aday listesine girme oranini olcer; dilimler ayri surecte kosulabilir."""
    i, n = map(int, dilim.split("/"))
    secilen, gorulen = [], set()
    for b in sorted(oku("tek_kare", "temiz", "aliked-lightglue"), key=lambda b: b["bolge"]):
        if "eski" in b["sonuclar"] and (b["rol"], b["grup"]) not in gorulen:
            gorulen.add((b["rol"], b["grup"]))
            secilen.append(b)
    tanimlayici, cikti = aday.DinoTanimlayici(), []
    for b in secilen[i::n]:
        klasor = tek_kare.VERI / b["bolge"]
        dizin = aday.HaritaDizini.yukle(klasor / "dizin_eski.npz", izgara.oku(klasor / "harita_eski.tif"), tanimlayici)
        drone, motor = izgara.oku(klasor / "drone.tif"), KareKonumlayici(tek_kare.KAMERA, None, dizin)
        kareler, parcalar = b["kareler"][::3], []
        for t in kareler:
            kare, _ = tek_kare.kare_yap(t, drone, "temiz")
            o = Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], np.zeros(2))
            aci = dict(yaw=o.yaw, pitch=o.pitch, roll=o.roll, h=o.h)
            kuzey, _ = aday.kuzeye_cevir(kare, tek_kare.KAMERA, **aci, gsd=motor.gsd, kenar_m=160.0)
            parcalar.append(motor._tanim_parcasi(kare, kuzey, o, 160.0))
        oranlar = {ad: [] for ad in ARAMALAR}
        for t, s, q in zip(kareler, b["sonuclar"]["eski"][::3], tanimlayici.tanimla(parcalar), strict=True):
            g, on = np.array(s["gercek"]), np.array([t["on_de"], t["on_dn"]])
            for ad, (k, carpan) in ARAMALAR.items():
                bulunan = dizin.ara(q, g + carpan * on, motor.yaricap_m if carpan == 1 else 100.0, k)
                oranlar[ad].append(any(np.abs(a[0] - g).max() <= YAKIN_M for a in bulunan))
        cikti.append([[b["rol"], b["grup"]], oranlar])
        (ARA / f"arama_{i}.json").write_text(json.dumps(cikti, default=bool), encoding="utf8")
        print(b["bolge"], flush=True)


def arama_ozet() -> dict:
    gruplar, sonuc = {}, {}
    for yol in sorted(ARA.glob("arama_*.json")):
        gruplar |= {tuple(k): v for k, v in json.loads(yol.read_text(encoding="utf8"))}
    for rol in ROLLER:
        olculen = [v for (r, _), v in gruplar.items() if r == rol]
        sonuc[rol] = {"grup": len(olculen), "kare": sum(len(v["k5"]) for v in olculen)}
        sonuc[rol] |= {a: round(float(np.mean([np.mean(v[a]) for v in olculen])), 4) for a in ARAMALAR}
    return sonuc


def kararlar(ek: str = "", arama: str = "") -> list[dict]:
    """Ucus karelerinin guven kararlarini bir kez hesaplar; filtre secenekleri bunun ustunde kosar.

    arama: "" ozet vektorle, "_yerlesim" hucre hucre arama (ADR 0023); guven modeli ayni aramayla egitilir.
    """
    t, paketler, ucuslar = tablo(oku("tek_kare", "temiz", "aliked-lightglue" + arama)), {}, []
    for b in oku("ucus", "temiz", "aliked-lightglue" + arama + ek):
        if "eski" not in b["sonuclar"]:
            continue
        g = b["grup"]
        if g not in paketler:
            paketler[g] = paket_egit(t, g, OLCEK_TURU)
        for u in sorted({q["ucus"] for q in b["kareler"]}):
            ikili = [(q, s) for q, s in zip(b["kareler"], b["sonuclar"]["eski"], strict=True) if q["ucus"] == u]
            k = [paketler[g].karar(s, q["olc_yaw"], q["olc_h"]) for q, s in ikili]
            gercek = np.array([s["gercek"] for _, s in ikili])
            ucuslar.append({
                "rol": b["rol"], "grup": g, "bolge": b["bolge"], "u": u, "gercek": gercek,
                "on": gercek[0] + [ikili[0][0]["on_de"], ikili[0][0]["on_dn"]],
                "artim": np.array([q["artim"] for q, _ in ikili]),
                "aday": [np.array(x["adaylar"]) for x in k], "p": [np.array(x["olasiliklar"]) for x in k],
            })  # fmt: skip
    ARA.mkdir(parents=True, exist_ok=True)
    (ARA / f"kararlar{arama}{ek}.pkl").write_bytes(pickle.dumps(ucuslar))
    return ucuslar


def ucus_izi(x: dict, ayar: FiltreAyari, tohum: int) -> list[tuple[float, float]]:
    """Isinmadan sonraki her kare icin filtrenin (hatasi, bildirdigi std)."""
    f, satirlar = ParcacikFiltresi(x["on"], 110.0, ayar, x["u"] + 100 * tohum), []
    for i, (a, p) in enumerate(zip(x["aday"], x["p"], strict=True)):
        if i:
            f.ilerle(x["artim"][i], x["adim_std"][i] if "adim_std" in x else 0.0)
        if len(p):
            f.guncelle(Olcumler(a, p / max(1.0, p.sum() / 0.98), np.full(len(p), 5.0)))
        if i < ISINMA:
            continue
        d = f.kestirim()
        satirlar.append((float(np.hypot(*(np.array([d.e, d.n]) - x["gercek"][i]))), float(d.std_m)))
    return satirlar


def ucus_filtrele(x: dict, ayar: FiltreAyari, tohum: int) -> list[tuple[bool, bool, bool]]:
    """Isinmadan sonraki her kare icin (dogru, emin, emin ama yanlis)."""
    return [(h <= DOGRU_M, 2 * s <= DOGRU_M, 2 * s <= DOGRU_M < h) for h, s in ucus_izi(x, ayar, tohum)]


def filtre(secenek: str) -> None:
    """Uc tohumla ucus filtresi: dogru, emin, emin ama yanlis."""
    gruplar, yanlis_ucus = {}, {}
    for x in pickle.loads((ARA / "kararlar.pkl").read_bytes()):
        for t in range(TOHUM):
            satirlar = ucus_filtrele(x, SECENEKLER[secenek], t)
            gruplar.setdefault((x["rol"], x["grup"]), []).extend(satirlar)
            if yanlis := sum(s[2] for s in satirlar):
                anahtar = f"{x['rol']}/{x['bolge']}/{x['u']}"
                yanlis_ucus[anahtar] = yanlis_ucus.get(anahtar, 0) + yanlis
    o = {r: dict(zip(("basari", "emin", "emin_ama_yanlis"), grup_ortalamasi(gruplar, r), strict=True)) for r in ROLLER}
    o["yanlis_kareler"] = yanlis_ucus
    (ARA / f"filtre_{secenek}.json").write_text(json.dumps(o), encoding="utf8")
    print(secenek, o, flush=True)


def ozet() -> None:
    sonuc = {
        "not": "Kesif olcumu; secenekler ayni gelistirme verisinde denendi, kabul olcumu degildir.",
        "kayip": kayip(),
        "arama": arama_ozet(),
        "filtre": {"tohum": TOHUM}
        | {a: json.loads((ARA / f"filtre_{a}.json").read_text(encoding="utf8")) for a in SECENEKLER},
    }
    (KOK / "results/yol_haritasi.json").write_text(
        json.dumps(sonuc, ensure_ascii=False, indent=1) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", choices=("kayip", "arama", "kararlar", "filtre", "ozet"))
    ap.add_argument("--dilim", default="0/1")
    ap.add_argument("--secenek", choices=SECENEKLER, default="simdiki")
    s = ap.parse_args()
    ARA.mkdir(parents=True, exist_ok=True)
    if s.is_ == "kayip":
        print(json.dumps(kayip(), indent=1))
    elif s.is_ == "arama":
        arama(s.dilim)
    elif s.is_ == "filtre":
        filtre(s.secenek)
    else:
        {"kararlar": kararlar, "ozet": ozet}[s.is_]()
