"""Faz 5: birinci ucus haritayi onarir, farkli tarihli ikinci ucus onarilmis haritada olculur; sonra zehirleme.

Kullanim: python scripts/onarim_deneyi.py ucus|onar|zehir [--cift ad ...]
Ara cikti: veri/sonuc/onarim/<cift>/{ucus1,onar,zehir}.json (varsa atlanir)
"""

import argparse
import json
import math
import time
from pathlib import Path

import cv2
import numpy as np

from cift_referansi import CIFTLER, zinciri_tasi
from guven_ortak import AL_M, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import KAMERA, YARICAP_M, kare_tanimlari, kare_yap, tohum
from yitik import aday, cizge, eslestir, izgara, kayma, onarim, referans, yorunge
from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi
from yitik.kamera import Poz
from yitik.konumla import KareKonumlayici, Olcum

KOK = Path(__file__).resolve().parents[1]
VERI, CIKTI = KOK / "veri/gelistirme", KOK / "veri/sonuc/onarim"
SERIT_M, ADIM_M, PENCERE_M = 70.0, 35.0, 900.0
KAPI_PL_M, KAPI_TUTARLI, KAPI_STD_M, KAPI_CEVRE_M, KAPI_ORAN = AL_M, 2, 5.0, 6.0, 1.10
IKINCI_KARE = 60
ZEHIR_KARE = 30  # zehirlemede ikinci ucus kare sayisi (ADR 0006 eki)
EN_AZ_ILK, EN_AZ_IKINCI = 10, 20  # ADR 0004 eki


class KucukCift(Exception):
    """Ortusme bu cift icin yeterli kare vermiyor."""


def hazirlik(bolge):
    return json.loads((VERI / bolge / "hazirlik.json").read_text(encoding="utf8"))


def guven_paketi(grup, eslestirici):
    return paket_egit(tablo(oku("tek_kare", "temiz", eslestirici)), grup, OLCEK_TURU)  # yalniz eski harita (ADR 0006)


def tarama_yolu(gecerli, r, sinir):
    """Gecerli merkezler uzerinde gidis-donus serit yolu (n,2)."""
    xmin, ymin, xmax, ymax = sinir
    yol = []
    for i, n in enumerate(np.arange(ymax, ymin, -SERIT_M)):
        e = np.arange(xmin, xmax, ADIM_M)
        en = np.column_stack([e, np.full(len(e), n)])
        cr = np.rint(r.piksel(en)).astype(int)
        ic = (cr >= 0).all(1) & (cr[:, 0] < gecerli.shape[1]) & (cr[:, 1] < gecerli.shape[0])
        ic[ic] = gecerli[cr[ic, 1], cr[ic, 0]]
        yol.append(en[ic][:: -1 if i % 2 else 1])
    return np.vstack(yol) if yol else np.empty((0, 2))


def ortusme(da, db):
    a, b = da.sinir, db.sinir
    s = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
    for i, j in ((0, 2), (1, 3)):  # cok buyuk alanda ortadaki pencereyle yetin
        if s[j] - s[i] > PENCERE_M:
            orta = (s[i] + s[j]) / 2
            s[i], s[j] = orta - PENCERE_M / 2, orta + PENCERE_M / 2
    return s


def ucus1(cift, eslestirici, tanimlayici):
    """Birinci ucus: kareler eski haritada, konum onsezisi nedensel parcacik filtresinden gelerek konumlanir."""
    a, b = CIFTLER[cift]
    ha, bilgi = hazirlik(a), hazirlik(a)["haritalar"]["eski"]
    da, db = izgara.oku(VERI / a / "drone.tif"), izgara.oku(VERI / b / "drone.tif")
    gecerli = yorunge.gecerli_merkezler(da.maske, da.x0, da.y0, da.gsd, YARICAP_M)
    yol = tarama_yolu(gecerli, da, ortusme(da, db))
    del db
    if len(yol) < EN_AZ_ILK:
        raise KucukCift(f"birinci ucusa {len(yol)} kare sigiyor")
    rng = np.random.default_rng(tohum("onarim", cift))
    harita = izgara.oku(VERI / a / "harita_eski.tif")
    u = tarama_ucusu(da, harita, bilgi, yol, rng, guven_paketi(ha["grup"], eslestirici.ad), eslestirici, tanimlayici)
    return {"cift": cift, "grup": ha["grup"], "rol": ha["rol"], **u}


def tarama_ucusu(da, harita, bilgi, yol, rng, paket, eslestirici, tanimlayici):
    """Yolu drone mozaiginden kesilen karelerle ucar; her kareyi haritada konumlar."""
    motor = KareKonumlayici(KAMERA, eslestirici, aday.HaritaDizini(harita, tanimlayici))
    artim = yorunge.odometri_uret(yol, yorunge.OdometriModeli(yon_kayma_std=np.deg2rad(0.2)), rng)
    gercek = referans.haritaya_tasi(bilgi, yol)
    bas = gercek[0] + rng.normal(0, 40, 2)
    # Yayimlanan olcumun ayari; sonraki: ADR 0012
    filtre = ParcacikFiltresi(bas, 60.0, FiltreAyari(yumusatma=1.0, rastgele_oran=0.0), tohum=1)
    fark = np.gradient(yol, axis=0)
    pusula, h_olcek = np.clip(rng.normal(0, 4), -8, 8), 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05))
    satirlar = []
    for i, (e, n) in enumerate(yol):
        if i:
            filtre.ilerle(artim[i - 1])
        egim, h = np.deg2rad(np.clip(rng.normal(0, 3, 2), -5, 5)), 100 + rng.normal(0, 2)
        yaw = float(np.arctan2(fark[i, 0], fark[i, 1]))
        t = {
            "no": i, "e": float(e), "n": float(n), "h": h, "yaw": yaw, "pitch": float(egim[0]), "roll": float(egim[1]),
            "olc_yaw": yaw + float(np.deg2rad(pusula + rng.normal(0, 1))),
            "olc_pitch": float(egim[0] + np.deg2rad(rng.normal(0, 0.7))),
            "olc_roll": float(egim[1] + np.deg2rad(rng.normal(0, 0.7))), "olc_h": h * h_olcek,
            "bulaniklik": rng.uniform(0, 3), "parlaklik": rng.uniform(-20, 20), "kontrast": rng.uniform(0.8, 1.2),
            "jpeg": int(rng.integers(60, 96)),
        }  # fmt: skip
        d = filtre.kestirim()
        s = motor.konumla(
            kare_yap(t, da, "temiz")[0],
            Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], np.array([d.e, d.n])),
        )
        kayit = {
            "adaylar": [
                {
                    "merkez": [float(x) for x in q.merkez],
                    "skor": float(q.aday_skoru), "eslesme": int(q.eslesme_sayisi),
                    "konum": None if q.konum is None else {
                        "e": float(q.konum.e), "n": float(q.konum.n), "h": float(q.konum.h), "yaw": float(q.konum.yaw),
                        "ic": int(q.konum.ic_sayisi), "ic_orani": float(q.konum.ic_orani), "rms": float(q.konum.rms_m),
                        "yayilim": float(q.konum.yayilim),
                    },
                }
                for q in s.adaylar
            ]
        }  # fmt: skip
        k = paket.karar(kayit, t["olc_yaw"], t["olc_h"])
        if len(k["olasiliklar"]):
            p = k["olasiliklar"] / max(1.0, k["olasiliklar"].sum() / 0.98)
            filtre.guncelle(Olcumler(k["adaylar"], p, np.full(len(p), 5.0)))
        g = filtre.kestirim()
        en = s.en_iyi
        satirlar.append(
            {
                **t, "gercek": gercek[i].tolist(), "artim": artim[i - 1].tolist() if i else [0.0, 0.0],
                "filtre": [g.e, g.n, g.std_m], "p": k["p"], "pl": None if not math.isfinite(k["pl"]) else k["pl"],
                "konum": None if en is None else [en.konum.e, en.konum.n, en.konum.h, en.konum.yaw], **kayit,
            }
        )  # fmt: skip
    return {"baslangic": bas.tolist(), "kareler": satirlar}


def cevre_kapisi(kareler, konumlar, taban, goruntu):
    """Her kareyi verilen konumda yere serip eski haritayla eslestiricisiz (faz) karsilastirir."""
    sonuc = []
    for i, p in enumerate(konumlar):
        if p is None:
            sonuc.append("yok")
            continue
        rgb, maske, x0, y0 = onarim.kareyi_yere_ser(goruntu[i], KAMERA, Poz(*p), 0.5)
        h, w = maske.shape
        parca, px, py = aday.parca_kes(taban, (x0 + w * 0.25, y0 - h * 0.25), max(h, w) * 0.5, 0.5)
        r0, c0 = round((py - y0) / 0.5), round((x0 - px) / 0.5)
        alt = parca[r0 : r0 + h, c0 : c0 + w]
        hh, ww = min(h, alt.shape[0]), min(w, alt.shape[1])
        dx, dy, oran = kayma.blok_kaymasi(
            rgb[:hh, :ww], alt[:hh, :ww], maske[:hh, :ww], alt[:hh, :ww].any(-1), 0.5, 30.0
        )
        if oran < KAPI_ORAN or not math.isfinite(dx):
            sonuc.append("belirsiz")
        else:
            sonuc.append("uyumlu" if math.hypot(dx, dy) <= KAPI_CEVRE_M else "uyumsuz")
    return sonuc


def komsuyla_coz(durum, konumlar, uzaklik_m=130.0):
    """Belirsiz kare, yakininda uyumlu kare varsa ve uyumsuzlardan cogunluktaysa kabul edilir."""
    p = np.array([[np.nan, np.nan] if k is None else k[:2] for k in konumlar])
    d = np.array(durum)
    kabul = d == "uyumlu"
    for i in np.flatnonzero(d == "belirsiz"):
        y = np.hypot(*(p - p[i]).T) <= uzaklik_m
        kabul[i] = (d[y] == "uyumlu").sum() > (d[y] == "uyumsuz").sum()
    return kabul


def politikalar(u, taban, goruntu, konum=None, pl_gec=None):
    """Her politika icin karelerin haritaya yazilacagi pozlari (yazilmayacaksa None) verir."""
    K = u["kareler"]
    ham = [k["konum"] for k in K] if konum is None else konum
    pl = np.array([np.inf if k["pl"] is None else k["pl"] for k in K])
    guvenli = (pl <= KAPI_PL_M) if pl_gec is None else pl_gec
    artim = np.array([k["artim"] for k in K[1:]])
    olcum = np.array([k[:2] if k is not None and g else [np.nan, np.nan] for k, g in zip(ham, guvenli, strict=True)])
    y = cizge.yumusat(artim, olcum, np.full(len(K), 4.0), on_konum=np.array(u["baslangic"]), on_std_m=60.0)
    tut = cizge.tutarlilik_sayisi(artim, olcum)
    # Pusula ve irtifa olceginin ucus boyu sapmasi guvenli karelerden bulunur
    g = [i for i in range(len(K)) if ham[i] is not None and guvenli[i] and y.olcum_agirligi[i] > 0.5]
    dyaw = np.median([math.remainder(ham[i][3] - K[i]["olc_yaw"], 2 * math.pi) for i in g]) if g else 0.0
    dh = np.median([ham[i][2] / K[i]["olc_h"] for i in g]) if g else 1.0

    def poz(i, en):
        return [
            float(en[0]),
            float(en[1]),
            K[i]["olc_h"] * dh,
            K[i]["olc_yaw"] + dyaw,
            K[i]["olc_pitch"],
            K[i]["olc_roll"],
        ]

    def hampoz(i):
        return [*ham[i], K[i]["olc_pitch"], K[i]["olc_roll"]]

    n = range(len(K))
    p = {
        "kapisiz": [hampoz(i) if ham[i] is not None else None for i in n],
        "yalniz_sinir": [hampoz(i) if ham[i] is not None and guvenli[i] else None for i in n],
    }
    odo = (y.olcum_agirligi > 0.5) & (tut >= KAPI_TUTARLI) & (y.std_m <= KAPI_STD_M)
    p["sinir_odometri"] = [poz(i, y.konum[i]) if odo[i] else None for i in n]
    cevre = cevre_kapisi(K, p["sinir_odometri"], taban, goruntu)
    kabul = komsuyla_coz(cevre, p["sinir_odometri"])
    p["uc_kapi"] = [q if q is not None and kabul[i] else None for i, q in enumerate(p["sinir_odometri"])]
    p["dogru_konum"] = [[*k["gercek"], k["h"], k["yaw"], k["pitch"], k["roll"]] for k in K]
    return p, {ad: cevre.count(ad) for ad in ("uyumlu", "uyumsuz", "belirsiz", "yok")}


def onar(taban, pozlar, u, goruntu, pl_m=None):
    katman = onarim.OnarimKatmani(taban)
    for i, p in enumerate(pozlar):
        if p is not None:
            pl = u["kareler"][i]["pl"] if pl_m is None else float(pl_m[i])
            katman.ekle(goruntu[i], KAMERA, Poz(*p), "ucus1", "1", 999.0 if pl is None else pl, i)
    return katman


class Ikinci:
    """Farkli tarihli ikinci ucusun kareleri; ayni kareler butun haritalarda olculur."""

    def __init__(self, cift, u, taban, eslestirici, tanimlayici, goruntu1):
        self.b = CIFTLER[cift][1]
        hb = hazirlik(self.b)
        self.referans = json.loads((CIKTI / cift / "referans.json").read_text(encoding="utf8"))
        if self.referans["yol"] == "yok":
            raise SystemExit(f"{cift}: ikinci ucusun referansi yok")
        self.eslestirici, self.tanimlayici = eslestirici, tanimlayici
        db = izgara.oku(VERI / self.b / "drone.tif")
        tam = onar(taban, [[*k["gercek"], k["h"], k["yaw"], k["pitch"], k["roll"]] for k in u["kareler"]], u, goruntu1)
        alan = tam.onarilan_maske()
        ort = cv2.blur(alan.astype(np.float32), (int(120 / taban.gsd),) * 2)
        self.kareler = []
        for t in kare_tanimlari("ikinci-" + cift, db, 6 * IKINCI_KARE):
            g = zinciri_tasi(self.referans["halkalar"], [t["e"], t["n"]])
            c, r = np.rint(taban.piksel(g)).astype(int)
            if 0 <= r < ort.shape[0] and 0 <= c < ort.shape[1] and ort[r, c] >= 0.8 and len(self.kareler) < IKINCI_KARE:
                self.kareler.append((t, g, kare_yap(t, db, "temiz")[0]))
        if len(self.kareler) < EN_AZ_IKINCI:
            raise KucukCift(f"ikinci ucustan onarilan yere {len(self.kareler)} kare dusuyor")
        self.paket = guven_paketi(hb["grup"], eslestirici.ad)
        self.taban_dizin = aday.HaritaDizini(taban, tanimlayici)

    def dizin(self, harita, degisen=None):
        """Onarilan yerlere degen parcalarin tanimlayicisini yeniler, kalani tabandan alir."""
        t = self.taban_dizin
        if degisen is None:
            return t
        tanim, yakin = t.tanimlar.copy(), []
        ort = cv2.blur(degisen.astype(np.float32), (int(t.parca_m / harita.gsd),) * 2)
        for i, m in enumerate(t.merkezler):
            c, r = np.rint(harita.piksel(m)).astype(int)
            if ort[min(max(r, 0), ort.shape[0] - 1), min(max(c, 0), ort.shape[1] - 1)] > 0.01:
                yakin.append(i)
        if yakin:
            tanim[yakin] = self.tanimlayici.tanimla(
                [aday.parca_kes(harita, t.merkezler[i], t.parca_m, t.gsd)[0] for i in yakin]
            )
        return aday.HaritaDizini(harita, self.tanimlayici, _merkezler=t.merkezler, _tanimlar=tanim)

    def olc(self, harita, degisen=None):
        motor = KareKonumlayici(KAMERA, self.eslestirici, self.dizin(harita, degisen))
        satir = []
        for t, g, kare in self.kareler:
            on = g + np.array([t["on_de"], t["on_dn"]])
            s = motor.konumla(kare, Olcum(t["olc_yaw"], t["olc_pitch"], t["olc_roll"], t["olc_h"], on))
            kayit = {
                "adaylar": [
                    {
                        "skor": float(q.aday_skoru), "eslesme": int(q.eslesme_sayisi),
                        "konum": None if q.konum is None else {
                            "e": q.konum.e, "n": q.konum.n, "h": q.konum.h, "yaw": q.konum.yaw, "ic": q.konum.ic_sayisi,
                            "ic_orani": q.konum.ic_orani, "rms": q.konum.rms_m, "yayilim": q.konum.yayilim,
                        },
                    }
                    for q in s.adaylar
                ]
            }  # fmt: skip
            k = self.paket.karar(kayit, t["olc_yaw"], t["olc_h"])
            hata = None if k["konum"] is None else round(float(np.hypot(*(k["konum"] - g))), 2)
            satir.append(
                {"hata": hata, "pl": None if not math.isfinite(k["pl"]) else round(k["pl"], 2), "p": round(k["p"], 4)}
            )
        return satir


def yazma_ozeti(pozlar, u):
    h = [
        math.hypot(p[0] - k["gercek"][0], p[1] - k["gercek"][1]) for p, k in zip(pozlar, u["kareler"], strict=True) if p
    ]
    return {
        "yazilan": len(h), "kare": len(pozlar), "medyan_konum_hatasi": round(float(np.median(h)), 2) if h else None,
        "hatali_25_orani": round(float(np.mean(np.array(h) > 25)), 4) if h else None,
        "hatali_10_orani": round(float(np.mean(np.array(h) > 10)), 4) if h else None,
    }  # fmt: skip


def hazirla(cift, e, d):
    u = json.loads((CIKTI / cift / "ucus1.json").read_text(encoding="utf8"))
    a = CIFTLER[cift][0]
    da = izgara.oku(VERI / a / "drone.tif")
    goruntu = [kare_yap(k, da, "temiz")[0] for k in u["kareler"]]
    del da
    taban = izgara.oku(VERI / a / "harita_eski.tif")
    return u, goruntu, taban, Ikinci(cift, u, taban, e, d, goruntu)


def deney_onar(cift, e, d):
    u, goruntu, taban, iki = hazirla(cift, e, d)
    p, cevre = politikalar(u, taban, goruntu)
    c = {"cift": cift, "grup": u["grup"], "rol": u["rol"], "ikinci_kare": len(iki.kareler), "cevre": cevre,
         "eski": iki.olc(taban), "politikalar": {}}  # fmt: skip
    for ad, pozlar in p.items():
        k = onar(taban, pozlar, u, goruntu)
        h = k.birlesik()
        m = k.onarilan_maske()
        alan = round(float(m.sum()) * taban.gsd**2 / 1e4, 2)
        c["politikalar"][ad] = {**yazma_ozeti(pozlar, u), "alan_ha": alan, "ikinci": iki.olc(h, m)}
        if ad == "uc_kapi":
            k.kaydet(CIKTI / cift / "katman")
    yol = VERI / iki.b / "harita_guncel.tif"
    guncel = hazirlik(iki.b)["haritalar"].get("guncel")
    if yol.exists() and guncel and referans.kullanilabilir(guncel):
        eski_kareler = iki.kareler
        iki.kareler = [(t, referans.haritaya_tasi(guncel, [t["e"], t["n"]]), g) for t, _, g in eski_kareler]
        h = izgara.oku(yol)
        iki.taban_dizin = aday.HaritaDizini(h, d)
        c["guncel"] = iki.olc(h)
    c["referans"] = {k: iki.referans[k] for k in ("yol", "u_ref_m", "tarih_a", "tarih_b")}
    return c


def zehirle(u, tur, d_m, oran, rng):
    """Dogru konumlari bozar; bozulan kareler de 'guvenli' ilan edilir (sinir kapisi asilmis sayilir)."""
    K, n = u["kareler"], len(u["kareler"])
    konum = [[*k["gercek"], k["h"], k["yaw"]] for k in K]
    if tur == "temiz":
        sec = np.arange(0)
    elif tur == "ortak":
        sec = np.arange(n)
    elif tur == "blok":
        m = max(1, round(oran * n))
        b = int(rng.integers(0, n - m + 1))
        sec = np.arange(b, b + m)
    else:
        sec = rng.choice(n, max(1, round(oran * n)), replace=False)
    zehirli = set(sec.tolist())
    aci = rng.uniform(0, 2 * math.pi, n) if tur == "rastgele" else np.full(n, rng.uniform(0, 2 * math.pi))
    for i in range(n):
        konum[i][0] += rng.normal(0, 1.5) + (d_m * math.sin(aci[i]) if i in zehirli else 0)
        konum[i][1] += rng.normal(0, 1.5) + (d_m * math.cos(aci[i]) if i in zehirli else 0)
    return konum, sec


def deney_zehir(cift, e, d):
    u, goruntu, taban, iki = hazirla(cift, e, d)
    iki.kareler = iki.kareler[:ZEHIR_KARE]
    rng = np.random.default_rng(tohum("zehir", cift))
    kosullar = [("temiz", 0, 0.0)]
    kosullar += [
        (t, m, o) for t in ("rastgele", "blok") for m, o in ((10, 0.2), (25, 0.05), (25, 0.1), (25, 0.2), (50, 0.2))
    ]
    kosullar += [("ortak", m, 1.0) for m in (10, 25, 50)]
    c = {"cift": cift, "grup": u["grup"], "rol": u["rol"], "eski": iki.olc(taban), "kosullar": []}
    # Ust uste binen yamalarda sinir oncelik belirler; zehirli kare de temiz kadar emin gorunur
    pl_m = rng.uniform(5.0, KAPI_PL_M, len(u["kareler"]))
    for tur, m, o in kosullar:
        konum, sec = zehirle(u, tur, m, o, rng)
        p, cevre = politikalar(u, taban, goruntu, konum, np.ones(len(konum), bool))
        satir, olculen = {"tur": tur, "kayma_m": m, "oran": o, "cevre": cevre}, {}
        for ad in ("yalniz_sinir", "sinir_odometri", "uc_kapi"):
            yazilan = repr(p[ad])  # ayni pozlari yazan politikalar ayni haritayi verir
            if yazilan not in olculen:
                k = onar(taban, p[ad], u, goruntu, pl_m)
                olculen[yazilan] = iki.olc(k.birlesik(), k.onarilan_maske())
            satir[ad] = {**yazma_ozeti(p[ad], u), "zehirli_yazilan": int(sum(p[ad][i] is not None for i in sec)),
                         "zehirli": len(sec), "ikinci": olculen[yazilan]}  # fmt: skip
        c["kosullar"].append(satir)
    return c


def ozet_yaz(L):
    h = np.array([np.inf if x["hata"] is None else x["hata"] for x in L])
    k = np.array([x["pl"] is not None and x["pl"] <= AL_M for x in L])
    return f"b25={np.mean(h <= 25):.2f} kabul={k.mean():.2f} yg={np.mean(k & (h > 25)):.3f} med={np.median(h):.1f}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("asama", choices=["ucus", "onar", "zehir"])
    p.add_argument("--cift", nargs="*", default=list(CIFTLER))
    p.add_argument("--eslestirici", default="aliked-lightglue")
    a = p.parse_args()
    ad = {"ucus": "ucus1", "onar": "onar", "zehir": "zehir"}[a.asama]
    kalan = [c for c in a.cift if not any((CIKTI / c / f"{x}.json").exists() for x in (ad, "elendi"))]
    if not kalan:
        return
    e, d = eslestir.eslestirici_yap(a.eslestirici), aday.DinoTanimlayici()
    for c in kalan:
        bas = time.time()
        (CIKTI / c).mkdir(parents=True, exist_ok=True)
        try:
            s = {"ucus": ucus1, "onar": deney_onar, "zehir": deney_zehir}[a.asama](c, e, d)
        except KucukCift as neden:
            (CIKTI / c / "elendi.json").write_text(json.dumps({"cift": c, "neden": str(neden)}), encoding="utf8")
            print(c, "elendi:", neden, flush=True)
            continue
        (CIKTI / c / f"{ad}.json").write_text(json.dumps(s), encoding="utf8")
        if a.asama == "ucus":
            h = np.array(
                [math.hypot(k["filtre"][0] - k["gercek"][0], k["filtre"][1] - k["gercek"][1]) for k in s["kareler"]]
            )
            print(
                c,
                len(h),
                "kare filtre medyan",
                round(float(np.median(h)), 1),
                "p95",
                round(float(np.percentile(h, 95)), 1),
                f"{time.time() - bas:.0f}s",
                flush=True,
            )
        elif a.asama == "onar":
            print(
                c, "eski", ozet_yaz(s["eski"]), "| guncel", ozet_yaz(s["guncel"]) if "guncel" in s else "-", flush=True
            )
            for k, v in s["politikalar"].items():
                print(
                    "   ",
                    k,
                    v["yazilan"],
                    "/",
                    v["kare"],
                    v["medyan_konum_hatasi"],
                    v["hatali_25_orani"],
                    ozet_yaz(v["ikinci"]),
                )
        else:
            print(c, "eski", ozet_yaz(s["eski"]), f"{time.time() - bas:.0f}s", flush=True)
            for k in s["kosullar"]:
                print(
                    "   ",
                    k["tur"],
                    k["kayma_m"],
                    k["oran"],
                    "|",
                    ozet_yaz(k["yalniz_sinir"]["ikinci"]),
                    "|",
                    k["uc_kapi"]["zehirli_yazilan"],
                    "/",
                    k["uc_kapi"]["zehirli"],
                    ozet_yaz(k["uc_kapi"]["ikinci"]),
                )


if __name__ == "__main__":
    main()
