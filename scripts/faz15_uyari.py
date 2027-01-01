"""Sahte GPS uyarisini ve haritasiz kalan yol tahminini olcer -> results/faz15_uyari.json (olcutler: ADR 0018)

Kullanim: python scripts/faz15_uyari.py --kume gelistirme|olcum     Gelistirme kumesi yalniz ekrana yazar.
"""

import argparse
import json
import math
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from faz3_ozet import aralik
from guven_ortak import KOK
from tek_kare import tohum
from yitik.filtre import Olcumler, ParcacikFiltresi
from yitik.uyari import GpsAyari, GpsDenetimi

SONUC = KOK / "results/faz15_uyari.json"
KARE_S, ADIM_M = 2.0, 20.0  # 10 m/s hizla 20 metrede bir kare
BAS_STD_M, TEKRAR = 5.0, 5
# GPS hatasi: yavas degisen kisim, kareden kareye gurultu ve haritanin yere oturma hatasi (eksen basina m)
GPS_YAVAS_M, GPS_SURE_S, GPS_BEYAZ_M, HARITA_M = 1.5, 100.0, 1.0, 2.33
HIZLAR, SAPMA_M, ILK_KARE = (0.5, 1.0, 2.0), 25.0, 5
KAYIP_ILK, KONUM_SINIRI_M, EN_COK_M = 10, 50.0, 5000.0
YAKALAMA_KAPISI, YANLIS_KAPISI, ETKIN_KAPISI, YOL_KAPISI = 0.90, 0.05, 0.70, 0.80
# Odometri hatasi: (olcek std, adim basina yon yuruyusu std derece, sabit yon hatasi std derece)
ODOMETRILER = {
    "filtrenin_bildigi": (0.02, 0.5, 0.0),
    "sabit_yon_4_derece": (0.02, 0.5, 4.0),
    "iki_kat": (0.04, 1.0, 0.0),
}


def gps_uret(gercek: np.ndarray, rng, hiz: float = 0.0, bas: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Benzetimdeki GPS konumlari ve eklenen kayma (m). Sinyal uretilmez; konum sayisina fark eklenir."""
    n, a = len(gercek), math.exp(-KARE_S / GPS_SURE_S)
    yavas = np.zeros((n, 2))
    yavas[0] = rng.normal(0, GPS_YAVAS_M, 2)
    for i in range(1, n):
        yavas[i] = a * yavas[i - 1] + rng.normal(0, GPS_YAVAS_M * math.sqrt(1 - a * a), 2)
    yon = rng.uniform(0, 2 * math.pi)
    kayma = np.maximum(0, np.arange(n) - bas) * KARE_S * hiz
    sabit = rng.normal(0, HARITA_M, 2)
    gurultu = rng.normal(0, GPS_BEYAZ_M, (n, 2))
    return gercek + yavas + sabit + gurultu + kayma[:, None] * [math.sin(yon), math.cos(yon)], kayma


def ilk_uyari(tahmin, std, gps, ayar: GpsAyari | None = None) -> int | None:
    d = GpsDenetimi(ayar)
    for i, (t, s, g) in enumerate(zip(tahmin, std, gps, strict=True)):
        if d.kare(t, s, g).uyari:
            return i
    return None


def gps_denemeleri(u: dict) -> list[dict]:
    """Bir ucusun temiz ve kaymali denemeleri. u: grup, ad, gercek, tahmin, std."""
    liste, n = [], len(u["gercek"])
    for t in range(TEKRAR):
        rng = np.random.default_rng(tohum("gps", u["ad"], t))
        gps, _ = gps_uret(u["gercek"], rng)
        uyari = ilk_uyari(u["tahmin"], u["std"], gps)
        liste.append({"grup": u["grup"], "hiz": 0.0, "uyari": uyari is not None})
        for hiz in HIZLAR:
            sure = math.ceil(SAPMA_M / (hiz * KARE_S))  # kayma bu kadar karede siniri asar
            if n - 1 - sure <= ILK_KARE:
                continue
            bas = int(rng.integers(ILK_KARE, n - sure))
            gps, kayma = gps_uret(u["gercek"], rng, hiz, bas)
            uyari = ilk_uyari(u["tahmin"], u["std"], gps)
            if uyari is not None and uyari <= bas:  # kaymadan once calan uyari yanlis alarmdir, yakalama degil
                sapma = None
            else:
                sapma = math.inf if uyari is None else float(kayma[uyari])
            # Uyarinin 25 metreden once gelebilecegi son iki karede denetim etkin miydi
            d = GpsDenetimi()
            son = range(max(bas, bas + sure - 2), bas + sure)
            etkin = all(d.kare(u["tahmin"][i], u["std"][i], gps[i]).etkin for i in son)
            liste.append({"grup": u["grup"], "hiz": hiz, "etkin": etkin, "sapma": sapma})
    return liste


def gps_ozeti(denemeler: list[dict]) -> dict:
    temiz = [d for d in denemeler if d["hiz"] == 0]
    kayan = [d for d in denemeler if d["hiz"] and d["sapma"] is not None]

    def yakalama(secim):
        return aralik([float(d["sapma"] <= SAPMA_M) for d in secim], yer(secim))

    def yer(secim):
        return np.array([d["grup"] for d in secim])

    hizlar = {}
    for h in HIZLAR:
        hepsi = [d for d in kayan if d["hiz"] == h]
        etkin = [d for d in hepsi if d["etkin"]]
        hizlar[str(h)] = {
            "deneme": len(hepsi),
            "etkin_oran": aralik([float(d["etkin"]) for d in hepsi], yer(hepsi)),
            "etkinken": yakalama(etkin),
            "hepsi": yakalama(hepsi),
            "sapma_ortanca_m": float(np.median([d["sapma"] for d in etkin])),
        }
    yanlis = aralik([float(d["uyari"]) for d in temiz], yer(temiz))
    ort = {a: round(float(np.mean([v[a]["deger"] for v in hizlar.values()])), 4) for a in ("etkinken", "etkin_oran")}
    return {
        "yer": len({d["grup"] for d in temiz}),
        "ucus": len(temiz) // TEKRAR,
        "temiz_deneme": len(temiz),
        "yanlis_alarm": yanlis,
        "hizlar": hizlar,
        "ortalama": ort,
        "gecti": ort["etkinken"] >= YAKALAMA_KAPISI
        and yanlis["deger"] <= YANLIS_KAPISI
        and ort["etkin_oran"] >= ETKIN_KAPISI,
    }


def ucusu_filtrele(x: dict) -> tuple[dict, list[dict]]:
    """Kayitli ucusu GPS'li kalkisla yeniden yurutur; bir yerde haritayi keser ve kalan yolu gercekle karsilastirir."""
    ad = f"{x['rol']}/{x['bolge']}/{x['u']}"
    rng = np.random.default_rng(tohum("uyari", ad))
    f = ParcacikFiltresi(x["gercek"][0] + rng.normal(0, BAS_STD_M, 2), 2 * BAS_STD_M, None, x["u"])
    n = len(x["gercek"])
    kayip, tahmin, std, yollar = int(rng.integers(KAYIP_ILK, n)), [], [], []
    for i, (a, p) in enumerate(zip(x["aday"], x["p"], strict=True)):
        if i:
            f.ilerle(x["artim"][i])
        if len(p):
            f.guncelle(Olcumler(a, p / max(1.0, p.sum() / 0.98), np.full(len(p), 5.0)))
        d = f.kestirim()
        tahmin.append((d.e, d.n))
        std.append(d.std_m)
        if i == kayip:
            son = x["gercek"][i] - x["gercek"][i - 1]
            yon = math.atan2(son[0], son[1])
            soz = f.kalan_yol(yon)
            hata0 = np.array([d.e, d.n]) - x["gercek"][i]
            yollar = [
                {"grup": x["grup"], "odometri": o, "std": d.std_m, "tahmin": soz, "gercek": gidilen(hata0, yon, v, rng)}
                for o, v in ODOMETRILER.items()
            ]
    return {"grup": x["grup"], "ad": ad, "gercek": x["gercek"], "tahmin": tahmin, "std": std}, yollar


def gidilen(hata0: np.ndarray, yon: float, odometri: tuple, rng) -> float:
    """Haritasiz duz giden aracin hatasinin 50 metreyi astigi yol (m); asmazsa EN_COK_M."""
    olcek_std, yuruyus, sabit = odometri
    olcek, aci = 1 + rng.normal(0, olcek_std), math.radians(rng.normal(0, sabit)) if sabit else 0.0
    hata = np.array(hata0, float)
    for i in range(1, round(EN_COK_M / ADIM_M) + 1):
        aci += math.radians(rng.normal(0, yuruyus))
        olculen = olcek * ADIM_M * np.array([math.sin(yon - aci), math.cos(yon - aci)]) + rng.normal(0, 0.3, 2)
        hata = hata + olculen - ADIM_M * np.array([math.sin(yon), math.cos(yon)])
        if math.hypot(*hata) > KONUM_SINIRI_M:
            return (i - 1) * ADIM_M
    return EN_COK_M


def yol_ozeti(yollar: list[dict]) -> dict:
    sonuc = {}
    for o in ODOMETRILER:
        s = [y for y in yollar if y["odometri"] == o]
        sonuc[o] = {
            "ucus": len(s),
            "uzun_degil": aralik([float(y["tahmin"] <= y["gercek"]) for y in s], np.array([y["grup"] for y in s])),
            "tahmin_ortanca_m": float(np.median([y["tahmin"] for y in s])),
            "gercek_ortanca_m": float(np.median([y["gercek"] for y in s])),
            "tahmin_aralik_m": [float(v) for v in np.percentile([y["tahmin"] for y in s], [10, 90])],
        }
    return sonuc | {"gecti": sonuc["filtrenin_bildigi"]["uzun_degil"]["deger"] >= YOL_KAPISI}


def motor_ucuslari() -> list[dict]:
    """Faz 6'da C++ motoruyla haritali ucan kapali dongu kayitlari."""
    liste = []
    for harita in ("eski", "onarilmis"):
        for yol in sorted((KOK / "veri/sonuc/kapali").glob(f"*/{harita}.json")):
            for x in json.loads(yol.read_text(encoding="utf8"))["ucuslar"]:
                a = x["adimlar"]
                liste.append({
                    "grup": yol.parent.name, "ad": f"{yol.parent.name}/{harita}/{x['no']}",
                    "gercek": np.array([q["gercek"] for q in a]), "tahmin": [q["tahmin"] for q in a],
                    "std": [q["std"] for q in a],
                })  # fmt: skip
    return liste


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kume", choices=("gelistirme", "olcum"), required=True)
    kume = p.parse_args().kume
    ekler = ("",) if kume == "gelistirme" else ("_yeni", "_yeni2")
    kayitlar = [
        x | {"u": x["u"] + 1000 * i}
        for i, e in enumerate(ekler)
        for x in pickle.loads((KOK / f"veri/sonuc/teshis/kararlar{e}.pkl").read_bytes())
    ]
    with ProcessPoolExecutor(8) as havuz:
        sonuclar = list(havuz.map(ucusu_filtrele, kayitlar, chunksize=4))
    s = {
        "ayar": vars(GpsAyari()),
        "gps": gps_ozeti([d for u, _ in sonuclar for d in gps_denemeleri(u)]),
        "kalan_yol": yol_ozeti([y for _, ys in sonuclar for y in ys]),
    }
    if kume == "olcum":
        s["gps_motor"] = gps_ozeti([d for u in motor_ucuslari() for d in gps_denemeleri(u)])
        SONUC.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(s, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
