"""3 km'lik ucuslarda sistemin nerede bozuldugunu olcer -> results/faz18_uzun_ucus.json (olcutler: ADR 0021)

Ayni ucus (kareler, hareket ve pusula hatasi) her kosulda yeniden yurur; yalniz baslangic hatasi ya da haritasiz yolun
uzunlugu degisir. Bir kare ile bir harita parcasinin eslesmesi bir kez hesaplanir.

Kullanim: kos --kume gelistirme|yeni [--dilim 0/2] | ozet
"""

import argparse
import itertools
import json
import math
import time
from collections.abc import Iterator

import numpy as np

import tek_kare
from arayuz_verisi import KOK
from faz3_ozet import aralik
from guven_ortak import GuvenPaketi
from tek_kare import KAMERA, YARICAP_M, kare_yap, konum_sozluk, tohum
from yitik import aday, izgara, referans, yorunge
from yitik.filtre import Olcumler, ParcacikFiltresi
from yitik.konumla import KareKonumlayici, Olcum
from yitik.uyari import BolgeAyari, BolgeDenetimi

ARA, SONUC = KOK / "veri/sonuc/uzun", KOK / "results/faz18_uzun_ucus.json"
UZUNLUK_M, ADIM_M, KAYIP_BAS_M = 3000.0, 20.0, 600.0
# ad: (baslangic hatasi, haritasiz yol)
KOSULLAR = {
    "temel": (5, 0), "bas100": (100, 0), "bas200": (200, 0),
    "bos500": (5, 500), "bos1000": (5, 1000), "bos1500": (5, 1500), "bos2000": (5, 2000), "bas200_bos1000": (200, 1000),
}  # fmt: skip
GORUS_M = 190.0  # parcanin yari kenari (110) + karenin gordugu alanin yari kenari (80)

BASARI_M, KOTU_M, SON_KARE, TUTUNMA_KARE, ISINMA_KARE = 25.0, 50.0, 10, 5, 10
KURAL_ADAYLARI = [BolgeAyari(*k) for k in itertools.product((10, 15, 20), (0.3, 0.5, 0.7), (1, 2, 3, 4))]
IKINCI_TUR = [
    (BolgeAyari(*k), std)
    for *k, std in itertools.product((5, 8, 10, 15, 20), (0.3, 0.5, 0.7), (1, 2, 3), (0, 8, 10, 12, 15, 18, 20, 25))
]
SECIM_YANLIS_ALARM = 0.05


class UzunUcus:
    """Bir yerdeki ucus: kareler bir kez islenir, kosullar bunun ustunde yurur."""

    def __init__(self, ad: str, drone, harita, bilgi: dict, paket: GuvenPaketi, eslestirici, tanimlayici, dizin=None):
        rng = np.random.default_rng(tohum("uzun", ad))
        yol = yorunge.yorunge_uret(drone.maske, drone.x0, drone.y0, drone.gsd, YARICAP_M, UZUNLUK_M, ADIM_M, rng)
        self.n = 0 if yol is None else len(yol)
        if self.n * ADIM_M < UZUNLUK_M:
            return
        self.bilgi, self.paket = bilgi, paket
        self.motor = KareKonumlayici(KAMERA, eslestirici, dizin or aday.HaritaDizini(harita, tanimlayici))
        self.gercek = referans.haritaya_tasi(bilgi, yol)
        fark = np.gradient(yol, axis=0)
        yonler, h0 = np.arctan2(fark[:, 0], fark[:, 1]), rng.uniform(85, 115)
        # Yol hesabi ile goruntu ayni yonu kullanir: pusulanin sabit ve yuruyen hatasi ikisine de girer
        yon = math.radians(float(np.clip(rng.normal(0, 4), -8, 8))) + np.cumsum(np.radians(rng.normal(0, 0.35, self.n)))
        d, c, s = np.diff(self.gercek, axis=0, prepend=self.gercek[:1]), np.cos(yon), np.sin(yon)
        self.artim = (1 + rng.normal(0, 0.02)) * np.stack([c * d[:, 0] + s * d[:, 1], c * d[:, 1] - s * d[:, 0]], 1)
        self.artim += rng.normal(0, 0.3, self.artim.shape)
        h_olcek, self.kareler, self.olcumler = 1 + float(np.clip(rng.normal(0, 0.03), -0.05, 0.05)), [], []
        for i, (e, n) in enumerate(yol):
            egim, h = np.radians(np.clip(rng.normal(0, 3, 2), -5, 5)), h0 + rng.normal(0, 1.5)
            t = {"no": i, "e": float(e), "n": float(n), "h": h, "yaw": float(yonler[i]), "pitch": float(egim[0]),
                 "roll": float(egim[1]), "bulaniklik": rng.uniform(0, 3), "parlaklik": rng.uniform(-20, 20),
                 "kontrast": rng.uniform(0.8, 1.2), "jpeg": int(rng.integers(60, 96))}  # fmt: skip
            o = Olcum(yonler[i] + yon[i] + math.radians(rng.normal(0, 1)), egim[0] + math.radians(rng.normal(0, 0.7)),
                      egim[1] + math.radians(rng.normal(0, 0.7)), h * h_olcek, self.gercek[i])  # fmt: skip
            self.olcumler.append(o)
            self.kareler.append(self.motor.hazirla(kare_yap(t, drone, "temiz")[0], o))
        self.bas_yonu, self.onbellek = rng.uniform(0, 2 * math.pi), {}

    def karar(self, i: int, konum: np.ndarray, kor: bool) -> dict:
        """Karenin, filtrenin bulundugu yerin cevresindeki adaylarla guven karari. kor: dogru yer haritada yok."""
        dizin, g = self.motor.dizin, self.gercek[i]
        disla = np.abs(dizin.merkezler - g).max(1) < GORUS_M if kor else None
        liste = []
        for merkez, skor, _ in dizin.ara(self.kareler[i].tanim, konum, self.motor.yaricap_m, self.motor.k, disla=disla):
            k = (i, round(float(merkez[0]), 1), round(float(merkez[1]), 1))
            if k not in self.onbellek:
                a = self.motor.adayi_coz(self.kareler[i], self.olcumler[i], merkez, skor)
                self.onbellek[k] = {"skor": skor, "eslesme": a.eslesme_sayisi, "konum": konum_sozluk(a.konum)}
            liste.append(self.onbellek[k])
        return self.paket.karar({"adaylar": liste}, self.olcumler[i].yaw, self.olcumler[i].h)

    def kos(self, bas_hata: float, bosluk_m: float) -> dict:
        """Kosulu yurutur; her kare icin filtrenin hatasi, bildirdigi std ve karenin en yuksek olasiligi."""
        yon = np.array([math.sin(self.bas_yonu), math.cos(self.bas_yonu)])
        # Operator baslangic belirsizligini dogru soyler: 1,177 x std, iki eksenli dagilimin ortancasidir
        f = ParcacikFiltresi(self.gercek[0] + bas_hata * yon, max(10.0, bas_hata / 1.177), None, 0)
        ilk, son = round(KAYIP_BAS_M / ADIM_M), round((KAYIP_BAS_M + bosluk_m) / ADIM_M)
        hata, std, p_en, d = [], [], [], f.kestirim()
        for i in range(self.n):
            if i:
                f.ilerle(self.artim[i])
                d = f.kestirim()
            k = self.karar(i, np.array([d.e, d.n]), ilk <= i < son)
            p = np.asarray(k["olasiliklar"])
            if len(p):
                f.guncelle(Olcumler(k["adaylar"], p / max(1.0, p.sum() / 0.98), np.full(len(p), 5.0)))
            d = f.kestirim()
            hata.append(round(math.hypot(d.e - self.gercek[i][0], d.n - self.gercek[i][1]), 2))
            std.append(round(d.std_m, 2))
            p_en.append(round(float(p.max()) if len(p) else 0.0, 3))
        return {"bas_hata": bas_hata, "bosluk_m": bosluk_m, "hata": hata, "std": std, "p": p_en}


def gelistirme() -> Iterator[tuple]:
    """Gelistirme yerleri; guven modeli her yerde o yeri gormemis olandir."""
    from guven_ortak import OLCEK_TURU, oku, paket_egit, tablo

    t, paketler = tablo(oku("tek_kare", "temiz", "aliked-lightglue")), {}
    for yol in sorted(tek_kare.VERI.glob("*/hazirlik.json")):
        haz = json.loads(yol.read_text(encoding="utf8"))
        bilgi = haz.get("haritalar", {}).get("eski")
        if bilgi is None or not referans.kullanilabilir(bilgi):
            continue
        yield (
            yol.parent.name,
            haz["grup"],
            haz["rol"],
            bilgi,
            yol.parent,
            lambda g=haz["grup"]: paketler.setdefault(g, paket_egit(t, g, OLCEK_TURU)),
        )


def yeni() -> Iterator[tuple]:
    """Hicbir ayarda kullanilmamis yerler (ADR 0019); guven modeli demodakinin aynisi."""
    paket = GuvenPaketi.sozlukten(json.loads((KOK / "demo/paket/guven.json").read_text(encoding="utf8")))
    for yol in sorted((KOK / "veri/yeni").glob("*/hazirlik.json")):
        yield (
            yol.parent.name,
            yol.parent.name,
            "yeni",
            json.loads(yol.read_text(encoding="utf8"))["haritalar"]["eski"],
            yol.parent,
            lambda: paket,
        )


def kos(kume: str, dilim: str) -> None:
    from yitik import eslestir

    i, m = map(int, dilim.split("/"))
    e, d = eslestir.eslestirici_yap("aliked-lightglue"), aday.DinoTanimlayici()
    for ad, grup, rol, bilgi, klasor, paket in list({"gelistirme": gelistirme, "yeni": yeni}[kume]())[i::m]:
        hedef, bas = ARA / kume / f"{ad}.json", time.time()
        if hedef.exists():
            continue
        harita = izgara.oku(klasor / "harita_eski.tif")
        u = UzunUcus(ad, izgara.oku(klasor / "drone.tif"), harita, bilgi, paket(), e, d)
        s = {"ad": ad, "grup": grup, "rol": rol, "kare": u.n, "kosullar": {}}
        if u.n * ADIM_M >= UZUNLUK_M:
            s["kosullar"] = {k: u.kos(*v) for k, v in KOSULLAR.items()}
            s["eslesme_sayisi"] = len(u.onbellek)
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(json.dumps(s), encoding="utf8")
        son = {k: round(float(np.median(v["hata"][-10:])), 1) for k, v in s["kosullar"].items()}
        print(ad, u.n, "kare", f"{time.time() - bas:.0f} sn", son, flush=True)


def bosluk(k: dict) -> tuple[int, int]:
    """Haritasiz yolun ilk karesi ve harita geri geldiginde ilk kare."""
    return round(KAYIP_BAS_M / ADIM_M), round((KAYIP_BAS_M + k["bosluk_m"]) / ADIM_M)


def basarili(k: dict) -> bool:
    return float(np.median(k["hata"][-SON_KARE:])) <= BASARI_M


def tutunma_m(k: dict) -> float | None:
    """Harita geri geldikten sonra hata 25 m altina inip bes kare orada kalana kadar gidilen yol."""
    son = bosluk(k)[1]
    iyi = np.asarray(k["hata"][son:]) <= BASARI_M
    for i in range(len(iyi) - TUTUNMA_KARE + 1):
        if iyi[i : i + TUTUNMA_KARE].all():
            return i * ADIM_M
    return None


def uyari_sonucu(k: dict, ayar: BolgeAyari, std_m: float = 0.0) -> dict:
    """tur: yakalama (haritasiz yol var), alarm (yok ve ucus iyi), disarida (yok ama ucus bozuk).

    std_m: ikinci turda uyari icin filtre belirsizliginin de en az bu kadar olmasi istenir.
    """
    d = BolgeDenetimi(ayar)
    u, hata = np.array([d.kare(p) for p in k["p"]]) & (np.asarray(k["std"]) >= std_m), np.asarray(k["hata"])
    if not k["bosluk_m"]:
        iyi = (hata[ISINMA_KARE:] <= KOTU_M).all()
        return {"tur": "alarm" if iyi else "disarida", "uyardi": bool(u.any()), "oran": float(u.mean())}
    ilk, son = bosluk(k)
    if u[:ilk].any() or hata[ilk - 1] > KOTU_M:
        return {"tur": "disarida", "uyardi": bool(u.any())}
    asan = np.flatnonzero(hata[ilk:son] > KOTU_M)
    sinir = ilk + int(asan[0]) if len(asan) else son
    gelen = np.flatnonzero(u[ilk:sinir])
    return {"tur": "yakalama", "uyardi": bool(len(gelen)), "gecikme_m": int(gelen[0]) * ADIM_M if len(gelen) else None}


def uyari_ozeti(ucuslar: list[dict], ayar: BolgeAyari, std_m: float = 0.0) -> dict:
    r = [(u["grup"], uyari_sonucu(k, ayar, std_m)) for u in ucuslar for k in u["kosullar"].values()]
    s = {"disarida": sum(x["tur"] == "disarida" for _, x in r)}
    for tur in ("yakalama", "alarm"):
        x = [(g, v) for g, v in r if v["tur"] == tur]
        oran = aralik(np.array([float(v["uyardi"]) for _, v in x]), np.array([g for g, _ in x])) if x else None
        s[tur] = {"ucus": len(x), "yer": len({g for g, _ in x}), "oran": oran}
    gec = [v["gecikme_m"] for _, v in r if v.get("gecikme_m") is not None]
    return s | {"gecikme_ortanca_m": float(np.median(gec)) if gec else None}


def kural_sec(ucuslar: list[dict], adaylar: list[tuple[BolgeAyari, float]]) -> dict:
    """Yanlis alarmi en cok %5 olanlar arasinda en cok yakalayan, esitlikte en erken uyaran; yoksa secilen bos."""
    olculen = [(a, std, uyari_ozeti(ucuslar, a, std)) for a, std in adaylar]

    def yaz(x):
        a, std, o = x
        return {"kare": a.kare, "esik": a.esik, "en_az": a.en_az, "std_m": std} | o

    def yakalama(x):
        return x[2]["yakalama"]["oran"]["deger"], -(x[2]["gecikme_ortanca_m"] or 1e9)

    uygun = [x for x in olculen if x[2]["alarm"]["oran"]["deger"] <= SECIM_YANLIS_ALARM]
    return {
        "aday": len(olculen),
        "uygun": len(uygun),
        "secilen": yaz(max(uygun, key=yakalama)) if uygun else None,
        "en_az_yanlis_alarm": yaz(min(olculen, key=lambda x: (x[2]["alarm"]["oran"]["deger"], -yakalama(x)[0]))),
    }


def kosul_ozeti(ucuslar: list[dict]) -> dict:
    s = {}
    for ad, (_, bos) in KOSULLAR.items():
        k, g = [u["kosullar"][ad] for u in ucuslar], np.array([u["grup"] for u in ucuslar])
        son = [float(np.median(x["hata"][-SON_KARE:])) for x in k]
        s[ad] = {
            "ucus": len(k),
            "basarili_ucus": sum(map(basarili, k)),
            "basari": aralik(np.array([float(basarili(x)) for x in k]), g),
            "son_hata_ortanca_m": round(float(np.median(son)), 1),
            "std_50_asan_ucus": sum(max(x["std"][ISINMA_KARE:]) > KOTU_M for x in k),
            "emin_ama_yanlis": aralik(
                np.array([np.mean((np.array(x["std"]) <= 25) & (np.array(x["hata"]) > KOTU_M)) for x in k]), g
            ),
        }
        if bos:
            t = [tutunma_m(x) for x in k]
            s[ad] |= {
                "bosluk_sonu_hata_ortanca_m": round(float(np.median([x["hata"][bosluk(x)[1] - 1] for x in k])), 1),
                "tutunan_ucus": sum(x is not None for x in t),
                "tutunma_ortanca_m": float(np.median([x for x in t if x is not None]))
                if any(x is not None for x in t)
                else None,
            }
    return s


def ozet() -> None:
    s = {}
    for kume in ("gelistirme", "yeni"):
        hepsi = [json.loads(y.read_text(encoding="utf8")) for y in sorted((ARA / kume).glob("*.json"))]
        ucuslar = [u for u in hepsi if u["kosullar"]]
        if not ucuslar:
            continue
        s[kume] = {
            "yer": len(ucuslar),
            "grup": len({u["grup"] for u in ucuslar}),
            "sigmayan": [u["ad"] for u in hepsi if not u["kosullar"]],
            "kosullar": kosul_ozeti(ucuslar),
            "yerler": {u["ad"]: {k: basarili(v) for k, v in u["kosullar"].items()} for u in ucuslar},
        }
        if kume == "gelistirme":
            # Ikinci tur (tek duzeltme): filtrenin belirsizligi de kurala katildi
            s["uyari"] = {
                "ilk_tur": kural_sec(ucuslar, [(k, 0.0) for k in KURAL_ADAYLARI]),
                "ikinci_tur": kural_sec(ucuslar, IKINCI_TUR),
            }
            bozulan = [
                k
                for k in ("bos500", "bos1000", "bos1500", "bos2000")
                if s[kume]["kosullar"][k]["basari"]["deger"] < 0.8
            ]
            s["bozuldugu_bosluk_m"] = KOSULLAR[bozulan[0]][1] if bozulan else None
        secilen = s["uyari"]["ilk_tur"]["secilen"] or s["uyari"]["ikinci_tur"]["secilen"]
        if secilen:
            kural = BolgeAyari(secilen["kare"], secilen["esik"], secilen["en_az"])
            s[kume]["uyari"] = uyari_ozeti(ucuslar, kural, secilen["std_m"])
    SONUC.write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    for kume in ("gelistirme", "yeni"):
        if kume in s:
            print(kume, s[kume]["yer"], "yer", {k: v["basari"] for k, v in s[kume]["kosullar"].items()})
            print("  uyari", s[kume].get("uyari", "olculmedi: gelistirmede uygun kural yok"))
    print("bozuldugu bosluk", s["bozuldugu_bosluk_m"], "\nuyari", s["uyari"])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("komut", choices=("kos", "ozet"))
    a.add_argument("--kume", choices=("gelistirme", "yeni"), default="gelistirme")
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    if a.komut == "kos":
        kos(a.kume, a.dilim)
    else:
        ozet()
