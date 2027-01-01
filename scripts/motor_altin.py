"""C++ motoru icin altin veri uretir: Python modullerinin sonuclari tests/veri/motor_altin.json dosyasina yazilir."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

from yitik import aday, guven, kanit, yerlesim
from yitik.filtre import FiltreAyari, Olcumler, ParcacikFiltresi
from yitik.genis_gorus import GenisParca
from yitik.izgara import Raster
from yitik.kamera import Kamera, Poz, goruntuye_izdusur, yer_homografisi, yere_izdusur
from yitik.konum import konum_coz

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "tests" / "veri" / "motor_altin.json"
TOHUM = 20240611
KAMERA = Kamera(640, 480, math.radians(78.0))


def yuvarla(deger: Any) -> Any:
    """Sayilari 9 anlamli basamaga yuvarlar; sonsuz ve nan degerleri None olur."""
    if isinstance(deger, dict):
        return {k: yuvarla(v) for k, v in deger.items()}
    if isinstance(deger, (list, tuple)):
        return [yuvarla(v) for v in deger]
    if isinstance(deger, np.ndarray):
        return yuvarla(deger.tolist())
    if isinstance(deger, (bool, np.bool_)):
        return bool(deger)
    if isinstance(deger, (int, np.integer)):
        return int(deger)
    if isinstance(deger, (float, np.floating)):
        if not math.isfinite(float(deger)):
            return None
        return float(f"{float(deger):.9g}")
    return deger


def _poz_sozluk(p: Poz) -> dict[str, float]:
    return {"e": p.e, "n": p.n, "h": p.h, "yaw": p.yaw, "pitch": p.pitch, "roll": p.roll}


def _poz_oku(s: dict[str, float]) -> Poz:
    return Poz(s["e"], s["n"], s["h"], s["yaw"], s["pitch"], s["roll"])


def _kamera_golden(rng: np.random.Generator) -> list[dict[str, Any]]:
    """Bes pozda birim_yer, yere_izdusur, goruntuye_izdusur ve yer_homografisi."""
    sonuc = []
    for _ in range(5):
        poz = yuvarla(
            _poz_sozluk(
                Poz(
                    e=float(rng.uniform(300000, 700000)),
                    n=float(rng.uniform(4000000, 4600000)),
                    h=float(rng.uniform(60, 400)),
                    yaw=float(rng.uniform(-math.pi, math.pi)),
                    pitch=float(rng.uniform(-0.09, 0.09)),
                    roll=float(rng.uniform(-0.09, 0.09)),
                )
            )
        )
        p = _poz_oku(poz)
        uv = yuvarla(np.column_stack([rng.uniform(0, 639, 6), rng.uniform(0, 479, 6)]))
        uv_dizi = np.array(uv)
        yer = yere_izdusur(KAMERA, p, uv_dizi)
        en = yuvarla(yer + rng.normal(0.0, 5.0, size=yer.shape))
        sonuc.append(
            {
                "poz": poz,
                "uv": uv,
                "birim_yer": yuvarla(KAMERA.birim_yer(uv_dizi, p.pitch, p.roll)),
                "yere": yuvarla(yer),
                "en": en,
                "goruntuye": yuvarla(goruntuye_izdusur(KAMERA, p, np.array(en))),
                "homografi": yuvarla(yer_homografisi(KAMERA, p).ravel()),
            }
        )
    return sonuc


def _sonuc_sozluk(s: Any) -> dict[str, Any] | None:
    if s is None:
        return None
    return {
        "e": s.e,
        "n": s.n,
        "h": s.h,
        "yaw": s.yaw,
        "ic_sayisi": s.ic_sayisi,
        "ic_orani": s.ic_orani,
        "rms_m": s.rms_m,
        "var_en": float(s.kovaryans[0, 0]),
        "yayilim": s.yayilim,
        "ic_indeks": np.flatnonzero(s.ic_maske).tolist(),
    }


def _konum_problemi(rng: np.random.Generator, no: int) -> dict[str, Any]:
    """Bir konum_coz problemi: gercek poz, gurultulu eslesmeler, aykirilar ve yakin kopyalar."""
    poz = Poz(
        e=float(rng.uniform(300000, 700000)),
        n=float(rng.uniform(4000000, 4600000)),
        h=float(rng.uniform(80, 300)),
        yaw=float(rng.uniform(-math.pi, math.pi)),
        pitch=float(np.deg2rad(rng.uniform(-5, 5))),
        roll=float(np.deg2rad(rng.uniform(-5, 5))),
    )
    adet = int(rng.integers(20, 201))
    oran = float(rng.uniform(0.3, 0.9))
    uv = np.column_stack([rng.uniform(0, 639, adet), rng.uniform(0, 479, adet)])
    en = yere_izdusur(KAMERA, poz, uv) + rng.normal(0.0, 0.5, size=(adet, 2))
    aykiri = rng.random(adet) > oran
    en[aykiri] = np.column_stack([poz.e, poz.n]) + rng.uniform(-2.5 * poz.h, 2.5 * poz.h, size=(int(aykiri.sum()), 2))
    if no % 3 == 1:  # yakin kopyalar
        kopya = rng.choice(adet, size=max(3, adet // 8), replace=False)
        uv = np.vstack([uv, uv[kopya] + rng.uniform(-0.02, 0.02, size=(len(kopya), 2))])
        en = np.vstack([en, en[kopya] + rng.uniform(-0.02, 0.02, size=(len(kopya), 2))])
    h_olcum = float(poz.h * rng.uniform(0.9, 1.1)) if no % 2 == 0 else None
    yaw_olcum = float(poz.yaw + np.deg2rad(rng.uniform(-8, 8))) if no % 4 < 2 else None
    return {
        "uv": uv,
        "en": en,
        "pitch": poz.pitch,
        "roll": poz.roll,
        "h_olcum": h_olcum,
        "yaw_olcum": yaw_olcum,
        "gercek": {"e": poz.e, "n": poz.n, "h": poz.h, "yaw": poz.yaw},
    }


def _konum_golden(rng: np.random.Generator) -> list[dict[str, Any]]:
    problemler = [_konum_problemi(rng, no) for no in range(10)]
    # None dugumleri: az eslesme ve tek pikselde cokmus noktalar
    problemler.append(
        {
            "uv": rng.uniform(0, 600, size=(4, 2)),
            "en": rng.uniform(500000, 500100, size=(4, 2)),
            "pitch": 0.0,
            "roll": 0.0,
            "h_olcum": None,
            "yaw_olcum": None,
            "gercek": None,
        }
    )
    problemler.append(
        {
            "uv": np.full((30, 2), 320.0),
            "en": rng.uniform(500000, 500100, size=(30, 2)),
            "pitch": 0.0,
            "roll": 0.0,
            "h_olcum": None,
            "yaw_olcum": None,
            "gercek": None,
        }
    )
    sonuc = []
    for p in problemler:
        p = yuvarla(p)
        s = konum_coz(
            KAMERA,
            np.array(p["uv"]),
            np.array(p["en"]),
            p["pitch"],
            p["roll"],
            h_olcum=p["h_olcum"],
            yaw_olcum=p["yaw_olcum"],
            tohum=0,
        )
        p["sonuc"] = yuvarla(_sonuc_sozluk(s))
        sonuc.append(p)
    if [x["sonuc"] is None for x in sonuc[-2:]] != [True, True]:
        raise RuntimeError("son iki problem None donmeli")
    if any(x["sonuc"] is None for x in sonuc[:-2]):
        raise RuntimeError("ilk on problem cozulmeli")
    return sonuc


def _sentetik_tablo(rng: np.random.Generator) -> Any:
    """Egitim icin sentetik kare ve aday tablolari uretir."""
    import guven_ortak as go

    d = len(guven.ADAY_OZELLIKLERI)
    gruplar = np.array(["a", "b", "c", "d", "e", "f"])

    def ozellik(n: int) -> np.ndarray:
        ic = rng.integers(6, 120, size=n).astype(float)
        x = np.column_stack(
            [
                np.log1p(ic),
                rng.uniform(0.1, 0.9, n),
                np.log1p(ic / rng.uniform(0.2, 0.9, n)),
                rng.uniform(0.3, 2.5, n),
                rng.uniform(0.0, 0.6, n),
                rng.uniform(0, 1, n),
                rng.integers(0, 5, n).astype(float),
                rng.uniform(0, 1, n),
                rng.uniform(0, 1, n),
                rng.uniform(0, 3.1, n),
                rng.uniform(0, 40, n),
            ]
        )
        return x

    n_ax = 450
    ax = ozellik(n_ax)
    agrup = gruplar[rng.integers(0, 6, n_ax)]
    z = 2.5 * (ax[:, 0] - 3.3) + 1.5 * (ax[:, 8] - 0.5) - 0.5 * ax[:, 9]
    ay = rng.random(n_ax) < 1.0 / (1.0 + np.exp(-z))
    ay[:2] = [True, False]

    n_x = 240
    x = ozellik(n_x)
    grup = gruplar[np.arange(n_x) % 6]
    ic = np.expm1(x[:, 0])
    hata = rng.lognormal(mean=np.log(2.0 + 80.0 / np.sqrt(ic)), sigma=0.6)
    hata[rng.random(n_x) < 0.05] = np.nan
    bos = np.zeros(n_x)
    return go.Tablo(
        x=x,
        ic=ic,
        hata=hata,
        grup=grup,
        bolge=grup,
        rol=bos,
        harita=bos,
        no=bos,
        ax=ax,
        ay=ay,
        agrup=agrup,
    ), d


def _kare_uret(rng: np.random.Generator, bos: bool) -> dict[str, Any]:
    adet = int(rng.integers(3, 9))
    taban_e = float(rng.uniform(500000, 501000))
    taban_n = float(rng.uniform(4300000, 4301000))
    adaylar = []
    for i in range(adet):
        konumlu = (not bos) and (i % 4 != 3)
        konum = None
        if konumlu:
            yakin = i % 2 == 0
            konum = {
                "e": taban_e + (rng.uniform(-8, 8) if yakin else rng.uniform(-300, 300)),
                "n": taban_n + (rng.uniform(-8, 8) if yakin else rng.uniform(-300, 300)),
                "h": float(rng.uniform(90, 250)),
                "yaw": float(rng.uniform(-math.pi, math.pi)),
                "ic": int(rng.integers(6, 150)),
                "ic_orani": float(rng.uniform(0.1, 0.9)),
                "rms": float(rng.uniform(0.3, 2.5)),
                "yayilim": float(rng.uniform(0.02, 0.6)),
            }
        adaylar.append({"skor": float(rng.uniform(0, 1)), "eslesme": int(rng.integers(8, 400)), "konum": konum})
    return {
        "olc_yaw": float(rng.uniform(-math.pi, math.pi)),
        "olc_h": float(rng.uniform(90, 250)),
        "adaylar": adaylar,
    }


def _guven_golden(rng: np.random.Generator) -> list[dict[str, Any]]:
    import guven_ortak as go

    tablo, _ = _sentetik_tablo(rng)
    kareler = [yuvarla(_kare_uret(rng, bos=(i == 4))) for i in range(5)]
    paketler = []
    for tur in ("ic", "dogrusal"):
        paket = go.paket_egit(tablo, None, tur)
        if not math.isfinite(paket.esik):
            raise RuntimeError("esik sonlu olmali")
        sozluk = yuvarla(paket.sozluk())
        olasilik = guven.OlasilikModeli.sozlukten(sozluk["olasilik"])
        olcek = guven.OlcekModeli.sozlukten(sozluk["olcek"])
        yuvarlanmis = go.GuvenPaketi(None, olasilik, olcek, float(sozluk["esik"]))
        beklenen = []
        for kare in kareler:
            x, konum, idx = guven.aday_ozellikleri(kare, kare["olc_yaw"], kare["olc_h"])
            k = yuvarlanmis.karar(kare, kare["olc_yaw"], kare["olc_h"])
            en = int(idx[go.en_iyi_aday(x)]) if len(x) else -1
            beklenen.append(
                yuvarla(
                    {
                        "ozellikler": x,
                        "indeks": idx,
                        "konumlar": konum,
                        "p": k["olasiliklar"],
                        "secilen": en,
                        "secilen_p": k["p"],
                        "pl": k["pl"],
                    }
                )
            )
        paketler.append({"tur": tur, "paket": sozluk, "beklenen": beklenen})
    return [{"kareler": kareler, "paketler": paketler}]


def _filtre_golden(rng: np.random.Generator) -> dict[str, Any]:
    """40 adimlik yol: artimlar ve aday olcumler; Python filtresinin son kestirimi."""
    gercek = np.array([500000.0, 4300000.0])
    on = gercek + rng.normal(0.0, 8.0, 2)
    artimlar, olcumler = [], []
    for adim in range(40):
        artim = np.array([6.0 * math.cos(0.05 * adim), 6.0 * math.sin(0.05 * adim)])
        gercek = gercek + artim
        artimlar.append(artim + rng.normal(0.0, 0.3, 2))
        if adim % 5 == 4:
            olcumler.append(None)
            continue
        iyi = gercek + rng.normal(0.0, 2.0, 2)
        k1 = gercek + rng.uniform(-150, 150, 2)
        k2 = gercek + rng.uniform(-150, 150, 2)
        olcumler.append({"konumlar": np.array([iyi, k1, k2]), "olasiliklar": [0.6, 0.1, 0.1], "std_m": [3.0, 8.0, 8.0]})
    veri = yuvarla({"on_konum": on, "on_std_m": 10.0, "artimlar": artimlar, "olcumler": olcumler})
    f = ParcacikFiltresi(np.array(veri["on_konum"]), veri["on_std_m"], FiltreAyari(), tohum=0)
    for artim, olcum in zip(veri["artimlar"], veri["olcumler"], strict=True):
        f.ilerle(np.array(artim))
        if olcum is not None:
            f.guncelle(Olcumler(np.array(olcum["konumlar"]), np.array(olcum["olasiliklar"]), np.array(olcum["std_m"])))
    d = f.kestirim()
    veri["gercek"] = yuvarla(gercek)
    veri["sonuc"] = yuvarla({"e": d.e, "n": d.n, "std_m": d.std_m, "ess": d.ess, "kalan_yol_m": f.kalan_yol(0.7)})
    return veri


def desen(boy: int, en: int) -> np.ndarray:
    """Ornekleme farkini belli eden sert desen; C++ testi ayni formulle uretir."""
    r, c, k = np.mgrid[0:boy, 0:en, 0:3]
    return ((r * 7 + c * 13 + k * 31 + r * c) % 256).astype(np.uint8)


def _goruntu_golden() -> dict[str, Any]:
    """Kareyi kuzeye cevirme ve haritadan parca kesme: motorun goruntuleri Python'unkiyle ayni olmali."""
    poz = {"yaw": 0.7, "pitch": 0.05, "roll": -0.03, "h": 120.0, "gsd": 1.5, "kenar_m": 60.0}
    kuzey, _ = aday.kuzeye_cevir(desen(480, 640), KAMERA, **poz)
    maske = np.ones((90, 110), bool)
    maske[30:40, 50:70] = False
    harita = Raster(desen(90, 110), maske, 1000.0, 2000.0, 0.3, 32636)
    parcalar = []
    for merkez, parca_m, gsd in (((1016.13, 1986.57), 10.0, 0.25), ((1002.0, 1998.0), 12.0, 0.4)):  # ikincisi kenarda
        rgb, x0, y0 = aday.parca_kes(harita, merkez, parca_m, gsd)
        parcalar.append({"merkez": merkez, "parca_m": parca_m, "gsd": gsd, "x0": x0, "y0": y0, "rgb": rgb.ravel()})
    return {"kuzey": poz | {"rgb": kuzey.ravel()}, "parcalar": parcalar}


def _yerlesim_golden(rng: np.random.Generator) -> dict[str, Any]:
    """Skor haritasindan tepeler ve filtre kaniti, dolu hucreler, dort karelik gorus (ADR 0023)."""
    skor = rng.normal(0.3, 0.03, (60, 70)).astype(np.float32)
    skor[20:23, 30:33] += 0.3
    skor[:5, :8] = -np.inf
    yer = {"x0": 1000.0, "y0": 5000.0, "hucre_m": 8.125}
    dogu, kuzey = (yer["x0"] + np.arange(70) * 8.125, yer["y0"] - np.arange(60) * 8.125)
    skor = np.array([float(f"{v:.9g}") if np.isfinite(v) else -np.inf for v in skor.ravel()], np.float32).reshape(
        60, 70
    )
    merkez = (1200.0, 4850.0)
    t = yerlesim.tepeler(skor, dogu, kuzey, merkez, 250.0, 5)
    z, e0, n0 = kanit.cevre(skor, *yer.values(), merkez, 250.0)
    ayar = kanit.KanitAyari(yaricap_m=250.0)
    f = ParcacikFiltresi(np.array(merkez), 60.0, FiltreAyari(), 0)
    for _ in range(6):
        kanit.uygula(f, skor, *yer.values(), ayar)
    d = f.kestirim()

    gecerli = desen(100, 120)
    gecerli[:33, :41] = 0
    g, cikti = GenisParca(0.6, 3), None
    artimlar = [None, [7.3, 12.1], [-3.1, 9.9], [20.2, -4.4]]
    for i, a in enumerate(artimlar):
        cikti = g.ekle(np.roll(gecerli, 5 * i, 0), None if a is None else np.array(a))
    return {
        "skor": yer | {"satir": 60, "sutun": 70, "deger": skor.ravel()}, "merkez": merkez, "yaricap_m": 250.0,
        "tepeler": [{"yer": p, "skor": s} for p, s, _ in t],
        "kanit": {"e0": e0, "n0": n0, "satir": z.shape[0], "sutun": z.shape[1], "deger": kanit.log_kanit(z, ayar)},
        "filtre": {"e": d.e, "n": d.n, "std_m": d.std_m},
        "genis": {"gsd": 0.6, "adet": 3, "artimlar": artimlar, "rgb": cikti.ravel(),
                  "dolu": yerlesim.hucre_maskesi(cikti.any(-1)).astype(int).ravel()},
    }  # fmt: skip


def uret() -> dict[str, Any]:
    """Butun altin veriyi bellekte uretir (sabit tohumlu, deterministik)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    rng = np.random.default_rng(TOHUM)
    return yuvarla(
        {
            "kamera": {"genislik": KAMERA.genislik, "yukseklik": KAMERA.yukseklik, "yatay_fov": KAMERA.yatay_fov},
            "a": _kamera_golden(rng),
            "b": _konum_golden(rng),
            "c": _guven_golden(rng)[0],
            "d": _filtre_golden(rng),
            "e": _goruntu_golden(),
            "f": _yerlesim_golden(rng),
        }
    )


def main() -> None:
    metin = json.dumps(uret(), separators=(",", ":"), allow_nan=False)
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(metin, encoding="utf8")
    print(f"{CIKTI} yazildi ({len(metin) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
