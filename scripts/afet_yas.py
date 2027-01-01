"""Afetin ve harita yasinin payini ayirir (ADR 0017): kareler uydu goruntusunden kesilir, cunku tarihler ancak orada secilebiliyor.

Kullanim: indir | kos [--dilim 0/2] | ozet     Pencereler configs/afet_yas.json, cikti results/faz14_afet_yas.json
"""  # noqa: E501

import argparse
import csv
import glob
import json
import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from pathlib import Path

import cv2
import numpy as np
from pyproj import Transformer

from yitik import izgara

KOK = Path(__file__).resolve().parents[1]
VERI, AYAR = KOK / "veri/afet_yas", KOK / "configs/afet_yas.json"
SONUC = KOK / "results/faz14_afet_yas.json"
PAY_M, GSD, AL_M = 480.0, 0.30, 25.0
SINIR, EN_AZ_YER = 0.10, 3
EN_AZ_DOLU, BLOK_M = 0.99, 250.0
LEKE_PX = 100  # bundan kucuk bosluk golgedeki siyah pikseldir, eksik goruntu degil (9 metrekare)


def pencereler(ayar: dict) -> list[dict]:
    """Olculecek pencereler: ad, merkez, sorunun tarihi ve {harita rolu: tarih}."""
    liste = []
    for a in ayar["afet"]:
        for yer in ("hasarli", "saglam"):
            haritalar = {"yakin": a["yakin"] or a["soru"], "once": a["once"]}
            liste.append({"ad": f"{a['ad']}-{yer}", "merkez": a[yer], "soru": a["soru"], "haritalar": haritalar})
    for y in ayar["yas"]:
        haritalar = {"yakin": y["yakin"]} | {t: t for t in y["eski"]}
        liste.append({"ad": y["ad"], "merkez": y["merkez"], "soru": y["soru"], "haritalar": haritalar})
    return liste


def kutular(p: dict, yari: float):
    """Pencerenin UTM kodu, kare alani ve harita alani."""
    enlem, boylam = p["merkez"]
    epsg = izgara.utm_epsg(boylam, enlem)
    x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(boylam, enlem)
    return epsg, *((x - r, y - r, x + r, y + r) for r in (yari, yari + PAY_M))


def katalog() -> list[tuple]:
    kayit = []
    for yol in glob.glob(str(KOK / "veri/maxar-katalog/datasets/*.tsv")):
        if "turkey" in Path(yol).stem.lower():  # sakli test verisi
            continue
        with open(yol, encoding="utf8") as f:
            for s in csv.DictReader(f, delimiter="\t"):
                epsg = int(float((s.get("proj:epsg") or s.get("proj:code")).split(":")[-1]))
                kayit.append((epsg, list(map(float, s["proj:bbox"].split(","))), s))
    return kayit


def indir(ayar: dict) -> None:
    from cog_pencere import pencere_indir

    isler, kat = [], katalog()
    for p in pencereler(ayar):
        epsg, _, dis = kutular(p, ayar["yarim_kenar_m"])
        t = Transformer.from_crs(epsg, 4326, always_xy=True)
        (b0, e0), (b1, e1) = t.transform(dis[0], dis[1]), t.transform(dis[2], dis[3])
        gunler = {p["soru"], *p["haritalar"].values()}
        for ep, b, s in kat:
            ad = f"{s['datetime'][:10]}_{s['catalog_id']}_{s['quadkey']}.tif"
            if not any(ad.startswith(g) for g in gunler) or abs(b0 - ((ep % 100) * 6 - 183)) > 4:
                continue
            if (ep // 100 == 326) != (p["merkez"][0] > 0):
                continue
            x0, y0, x1, y1 = Transformer.from_crs(4326, ep, always_xy=True).transform_bounds(b0, e0, b1, e1)
            if min(x1, b[2]) - max(x0, b[0]) < 5 or min(y1, b[3]) - max(y0, b[1]) < 5:
                continue
            isler.append((s["visual"], VERI / "ham" / p["ad"] / ad, 0.36, [b0, e0, b1, e1]))

    def cek(i):
        try:
            pencere_indir(*i, is_parcacigi=3)
            return None
        except Exception as hata:  # tek dosya butun indirmeyi durdurmasin
            return f"HATA {i[1].parent.name}/{i[1].name} {hata!r}"[:200]

    with ThreadPoolExecutor(8) as havuz:
        sorun = [s for s in havuz.map(cek, isler) if s]
    print(len(isler), "dosya", *sorun, sep="\n")


def goruntu(p: dict, gun: str, epsg: int, kutu) -> izgara.Raster:
    yollar = sorted((VERI / "ham" / p["ad"]).glob(f"{gun}_*.tif"))
    if len({y.name.split("_")[1] for y in yollar}) != 1:
        raise SystemExit(f"{p['ad']} {gun}: tek bir uydu cekimi bekleniyordu")
    return lekeleri_doldur(izgara.oku_ortak(yollar, epsg, kutu, GSD))


def lekeleri_doldur(r: izgara.Raster) -> izgara.Raster:
    """Dosyada bos deger ile siyah piksel ayni sayidir; kucuk lekeler gercek goruntudur."""
    _, etiket, olcu, _ = cv2.connectedComponentsWithStats((~r.maske).astype(np.uint8), connectivity=8)
    leke = olcu[:, cv2.CC_STAT_AREA] < LEKE_PX
    leke[0] = False  # 0: dolu alan
    return replace(r, maske=r.maske | leke[etiket])


def kayma_olc(soru: izgara.Raster, harita: izgara.Raster) -> dict:
    """Iki uydu goruntusu arasindaki kayma alani; drone bolgelerindeki olcumun aynisi, eslestirici kullanmaz."""
    from bolge_hazirla import KAYMA_GSD, haritayi_olc, kucult

    return haritayi_olc(kucult(soru, KAYMA_GSD), harita)


def kos(ayar: dict, dilim: str) -> None:
    import tek_kare
    from yitik import aday, eslestir, referans
    from yitik.konumla import KareKonumlayici, Olcum

    i, n = map(int, dilim.split("/"))
    klasor = VERI / "sonuc"
    klasor.mkdir(parents=True, exist_ok=True)
    kalan = [p for p in pencereler(ayar)[i::n] if not (klasor / f"{p['ad']}.json").exists()]
    if not kalan:
        return
    e, d = eslestir.eslestirici_yap("aliked-lightglue"), aday.DinoTanimlayici()
    for p in kalan:
        epsg, ic, dis = kutular(p, ayar["yarim_kenar_m"])
        genis = goruntu(p, p["soru"], epsg, dis)
        soru = genis.kes(*ic)
        kareler = tek_kare.kare_tanimlari(p["ad"], soru, ayar["kare"])
        resim = [tek_kare.kare_yap(t, soru, "temiz")[0] for t in kareler]
        yerler = np.array([[t["e"], t["n"]] for t in kareler])
        dolu = {"soru": float(soru.maske.mean())}
        cikti = {"yer": yerler.round(1).tolist(), "dolu": dolu, "kayma": {}, "hata": {}}
        for rol, gun in p["haritalar"].items():
            harita = goruntu(p, gun, epsg, dis)
            dolu[rol] = float(harita.maske.mean())
            if min(dolu.values()) < EN_AZ_DOLU or len(kareler) != ayar["kare"]:
                raise SystemExit(f"{p['ad']} {rol}: eksik goruntu ya da kare {dolu} {len(kareler)}")
            k = kayma_olc(genis, harita)
            olculdu = referans.kullanilabilir(k)
            cikti["kayma"][rol] = {"olculdu": olculdu} | {
                a: k[a] for a in ("dx_m", "dy_m", "u_ref_m", "kullanilan", "blok")
            }
            gercek = referans.haritaya_tasi(k, yerler) if olculdu else yerler
            motor = KareKonumlayici(tek_kare.KAMERA, e, aday.HaritaDizini(harita, d))
            hatalar = []
            for t, kare, yer in zip(kareler, resim, gercek, strict=True):
                on = yer + [t["on_de"], t["on_dn"]]
                en = motor.konumla(kare, Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], on)).en_iyi
                hatalar.append(None if en is None else round(math.dist((en.konum.e, en.konum.n), yer), 2))
            cikti["hata"][rol] = hatalar
        (klasor / f"{p['ad']}.json").write_text(json.dumps(cikti), encoding="utf8")
        print(p["ad"], cikti["kayma"], {r: float(basari(h).mean()) for r, h in cikti["hata"].items()}, flush=True)


def basari(hatalar: list) -> np.ndarray:
    return np.array([h is not None and h <= AL_M for h in hatalar], dtype=float)


def bloklar(yer) -> np.ndarray:
    """Karenin dustugu 250 m'lik blogun numarasi; komsu kareler ayni yeri gordugu icin birlikte orneklenir."""
    yer = np.asarray(yer, float)
    return np.unique((yer - yer.min(0)) // BLOK_M, axis=0, return_inverse=True)[1].ravel()


def fark_ozeti(ciftler: list[tuple], tekrar=10000) -> dict:
    """ciftler: (basari, basari, blok). Ilk ciftin farki eksi ikinci ciftin farki; bloklar yeniden orneklenir."""
    rng = np.random.default_rng(17)
    ornek, deger = np.zeros(tekrar), 0.0
    for isaret, (a, b, blok) in zip((1.0, -1.0), ciftler, strict=False):
        adet, toplam = np.bincount(blok), np.bincount(blok, a - b)
        sec = rng.integers(0, len(adet), (tekrar, len(adet)))
        ornek += isaret * toplam[sec].sum(1) / adet[sec].sum(1)
        deger += isaret * (a - b).mean()
    alt, ust = np.percentile(ornek, [2.5, 97.5])
    return {"deger": round(float(deger), 4), "alt": round(float(alt), 4), "ust": round(float(ust), 4)}


def goruldu(f: dict) -> bool:
    return f["deger"] >= SINIR and f["alt"] > 0


def gun_farki(a: str, b: str) -> int:
    return abs((date.fromisoformat(a[:10]) - date.fromisoformat(b[:10])).days)


def mevsim_farki(a: str, b: str) -> int:
    """Iki tarihin yil icindeki gun uzakligi (0-182)."""
    f = abs(date.fromisoformat(a[:10]).timetuple().tm_yday - date.fromisoformat(b[:10]).timetuple().tm_yday)
    return min(f, 365 - f)


def hesapla(ayar: dict, oku) -> dict:
    """oku(pencere adi) -> {"yer": ..., "hata": {harita rolu: hatalar}}. ADR 0017'deki iki etkiyi ve karari hesaplar."""

    def al(ad):
        o = oku(ad)
        h = {r: basari(x) for r, x in o["hata"].items()}
        return h, {r: round(float(v.mean()), 4) for r, v in h.items()}, bloklar(o["yer"])

    afet, yas = {}, {}
    for a in ayar["afet"]:
        (h, h_ort, hb), (s, s_ort, sb) = al(f"{a['ad']}-hasarli"), al(f"{a['ad']}-saglam")
        etki = fark_ozeti([(h["yakin"], h["once"], hb), (s["yakin"], s["once"], sb)])
        afet[a["ad"]] = {
            "olay": a["olay"],
            "karar": a["karar"],
            "gun": gun_farki(a["soru"], a["once"]),
            "hasarli": h_ort,
            "saglam": s_ort,
            "etki": etki,
            "goruldu": goruldu(etki),
        }
    for y in ayar["yas"]:
        h, ort, blok = al(y["ad"])
        haritalar = {
            t: {
                "yil": round(gun_farki(y["soru"], t) / 365.25, 2),
                "mevsim_farki_gun": mevsim_farki(y["soru"], t),
                "basari": ort[t],
                "etki": fark_ozeti([(h["yakin"], h[t], blok)]),
            }
            for t in y["eski"]
        }
        asil = haritalar[y["asil"]]
        yas[y["ad"]] = {
            "yakin": ort["yakin"],
            "haritalar": haritalar,
            "asil": asil,
            "goruldu": goruldu(asil["etki"]),
        }
    sayilan = [v for v in afet.values() if v["karar"]]
    afet_yer, yas_yer = sum(v["goruldu"] for v in sayilan), sum(v["goruldu"] for v in yas.values())
    return {
        "kare": ayar["kare"],
        "afet": afet,
        "yas": yas,
        "afet_goruldu": {"yer": afet_yer, "toplam": len(sayilan), "iddia": afet_yer >= EN_AZ_YER},
        "yas_goruldu": {"yer": yas_yer, "toplam": len(yas), "iddia": yas_yer >= EN_AZ_YER},
        "afet_ortalama": round(float(np.mean([v["etki"]["deger"] for v in sayilan])), 4),
        "yas_ortalama": round(float(np.mean([v["asil"]["etki"]["deger"] for v in yas.values()])), 4),
    }


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", metavar="is", choices=["indir", "kos", "ozet"])
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    ayar = json.loads(AYAR.read_text(encoding="utf8"))
    if a.is_ == "indir":
        indir(ayar)
    elif a.is_ == "kos":
        kos(ayar, a.dilim)
    else:
        oku = {p["ad"]: json.loads((VERI / f"sonuc/{p['ad']}.json").read_text("utf8")) for p in pencereler(ayar)}
        eski = json.loads(SONUC.read_text(encoding="utf8")) if SONUC.exists() else {}
        s = eski | hesapla(ayar, oku.__getitem__)
        s["kayma"] = {ad: o["kayma"] for ad, o in oku.items()}
        SONUC.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
        print(json.dumps({k: s[k] for k in ("afet_goruldu", "yas_goruldu", "afet_ortalama", "yas_ortalama")}))


if __name__ == "__main__":
    main()
