"""Sakli Turkiye testi: donmus sistem, deprem oncesi haritalarla bir kez olculur -> results/faz8_turkiye.json

python scripts/sakli_turkiye.py hazirla [bolge ...]   yalniz hizalama; konum bulma calistirmaz
python scripts/sakli_turkiye.py olc                   tek kosu: etiketli ve temiz kod ister, sonuc varsa calismaz
"""

import argparse
import json
import subprocess
from collections import defaultdict

import numpy as np

import bolge_hazirla
import tek_kare
from faz3_degisim import kabul_et, ozetle
from faz3_ucus import FILTRELER, YONTEMLER, ucus_kos
from faz3_ucus import ozetle as ucus_ozetle
from faz4_sinir import yuvarla
from guven_ortak import AL_M, KOK, OLCEK_TURU, oku, paket_egit, tablo
from yitik import aday, eslestir, kilit, referans

SONUC = KOK / "results/faz8_turkiye.json"
SAKLI = kilit.SAKLI / "turkiye"
ESLESTIRICI, OLAY = "aliked-lightglue", "2023-02-06"
GRUP = {  # narlica yok: uydu goruntusu mozaigin %76sini kapliyor, gelistirmedeki kural en az %90 ister (ADR 0011)
    "defne-elektrik": "tr-antakya",
    "hatay-ucus1": "tr-antakya",
    "narlica-ortaokul": "tr-antakya",
    "turunclu-armutlu": "tr-antakya",
    "islahiye": "tr-islahiye",
    "kahramanmaras-stadyum": "tr-maras",
    "osmaniye": "tr-osmaniye",
}
EGITIM_GRUBU = 16  # ADR 0008'deki tablo
GUNLUK = "results/sakli_erisim_gunlugu.jsonl"
EN_BUYUK_KENAR_M = 2000.0  # osmaniye 31 km2: bellege sigmasi icin kutusunun ortasindaki kare alinir


def tanimlar() -> dict[str, dict]:
    """Bolge kutulari ve tarihleri, olcumden once yazilmis kapsama dosyalarindan ve OAM ust verisinden gelir."""
    oam = {r["_id"]: r for r in json.loads((KOK / "veri/oam_meta.json").read_text(encoding="utf8"))["results"]}
    t = {}
    for ad in GRUP:
        k = json.loads((KOK / f"results/faz0_kapsama/{ad}.json").read_text(encoding="utf8"))
        b = {"ad": k["bolge"], "grup": GRUP[k["bolge"]], "rol": "sakli", "olay_tarihi": OLAY}
        t[k["bolge"]] = b | {"drone_tarihi": k["drone_tarihi"], "kutu": kutu_kirp(oam[k["oam_id"]]["bbox"])}
    return t


def kutu_kirp(kutu: list[float], en_buyuk_m: float = EN_BUYUK_KENAR_M) -> list[float]:
    """Kenari en_buyuk_m'yi asan kutuyu, ortasi ayni kalacak bicimde kucultur."""
    x0, y0, x1, y1 = kutu
    metre = (111_320 * np.cos(np.radians((y0 + y1) / 2)), 110_950)
    yari = [min((b - a) / 2, en_buyuk_m / 2 / m) for a, b, m in ((x0, x1, metre[0]), (y0, y1, metre[1]))]
    ox, oy = (x0 + x1) / 2, (y0 + y1) / 2
    return [float(ox - yari[0]), float(oy - yari[1]), float(ox + yari[0]), float(oy + yari[1])]


def gunler() -> dict[str, list]:
    g = defaultdict(list)
    for p in sorted((kilit.SAKLI / "ham").glob("37_*-visual.tif")):
        g[p.name.split("_")[2]].append(p)
    return g


def hazirla(bolgeler: list[str]) -> None:
    t = tanimlar()
    with kilit.sakli_izin("hizalama"):
        for ad in bolgeler or sorted(t):
            klasor = SAKLI / ad
            if (klasor / "hazirlik.json").exists():
                continue
            klasor.mkdir(parents=True, exist_ok=True)
            s = bolge_hazirla.hazirla(t[ad], klasor, kilit.SAKLI / "ham" / f"{ad}.tif", gunler())
            if "eski" not in s["haritalar"]:
                raise SystemExit(f"{ad}: deprem oncesi harita secilemedi {s['tarih_adaylari']}")
            bolge_hazirla.yaz(klasor, s)


def donmus_surum() -> str:
    """Kod etiketli ve degismemis olmali; etiket adini dondurur."""

    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=KOK, capture_output=True, text=True).stdout.strip()

    if git("status", "--porcelain", "--untracked-files=no", "--", ".", f":(exclude){GUNLUK}"):
        raise SystemExit("Kod degismis: once commit ve etiket.")
    etiket = git("describe", "--exact-match", "--tags")
    if not etiket:
        raise SystemExit("Bu surum etiketli degil.")
    return etiket


def ucuslar(kayitlar: list[dict], paket) -> dict:
    """Eski haritada bes yontemin ucus sonucu; ilk 200 m filtreye yakinsama payidir (Faz 3 ile ayni)."""
    stdler = [f"{ad}_std" for ad in FILTRELER]
    d = {ad: [] for ad in (*YONTEMLER, *stdler, "grup", "bolge", "adim")}
    for b in kayitlar:
        sonuc = b["sonuclar"].get("eski", [])
        for u in sorted({q["ucus"] for q in b["kareler"]}) if sonuc else []:
            i = [j for j, q in enumerate(b["kareler"]) if q["ucus"] == u]
            h = ucus_kos([b["kareler"][j] for j in i], [sonuc[j] for j in i], paket, u)
            for ad in (*YONTEMLER, *stdler):
                d[ad] += h[ad]
            d["grup"] += [b["grup"]] * len(i)
            d["bolge"] += [b["bolge"]] * len(i)
            d["adim"] += range(len(i))
    v = {ad: np.array(x) for ad, x in d.items()}

    def ozet(m: np.ndarray) -> dict:
        return {"kare": int(m.sum())} | {
            y: ucus_ozetle(v[y][m], v["grup"][m], v[f"{y}_std"][m] if y in FILTRELER else None) for y in YONTEMLER
        }

    m = v["adim"] >= 10
    if not m.any():
        return {}
    return {"tum": ozet(m)} | {
        ad: {str(x): ozet(m & (v[s] == x)) for x in sorted(set(v[s][m]))}
        for ad, s in (("gruplar", "grup"), ("bolgeler", "bolge"))
    }


def kareler(kayitlar: list[dict], paket, sinir: float = AL_M) -> dict:
    """Rol basina butun gruplar, grup grup ve bolge bolge tek kare sonucu."""
    c = {}
    for rol in ("eski", "cok_eski"):
        t = tablo(kayitlar, (rol,))
        if not len(t.hata):
            continue
        k = kabul_et(t, {}, paket)

        def ozet(m, t=t, k=k) -> dict:  # az sayida kabulden cikan oran, sayisi yaninda okunur
            ek = {"cevap": int(np.isfinite(t.hata[m]).sum()), "kabul_sayisi": int(k[m].sum())}
            return ozetle(t.hata[m], k[m], t.grup[m], sinir) | ek

        c[rol] = {"tum": ozet(np.ones(len(k), bool))} | {
            ad: {str(v): ozet(s == v) for v in sorted(set(s))} for ad, s in (("gruplar", t.grup), ("bolgeler", t.bolge))
        }
    return c


def olc() -> None:
    if SONUC.exists():
        raise SystemExit("Sakli test bir kez olculur; sonuc zaten var.")
    etiket = donmus_surum()
    egitim = tablo(oku("tek_kare", "temiz", ESLESTIRICI))
    if len(set(egitim.grup)) != EGITIM_GRUBU or any(str(g).startswith("tr-") for g in egitim.grup):
        raise SystemExit("Guven paketinin egitim verisi eksik ya da sakli veri iceriyor.")
    paket = paket_egit(egitim, None, OLCEK_TURU)
    hazir = {p.parent.name: json.loads(p.read_text(encoding="utf8")) for p in sorted(SAKLI.glob("*/hazirlik.json"))}
    if set(hazir) != set(GRUP) or any("eski" not in h["haritalar"] for h in hazir.values()):
        raise SystemExit(f"Hazir olmayan bolge var: {sorted(set(GRUP) - set(hazir))}")
    ara = SAKLI.parent / "sonuc" / etiket
    ara.mkdir(parents=True, exist_ok=True)
    kayit = {"nokta": [], "ucus": [], "olculemeyen": []}
    with kilit.sakli_izin("faz8-tek-kosu"):
        tek_kare.VERI = SAKLI
        e, d = eslestir.eslestirici_yap(ESLESTIRICI), aday.DinoTanimlayici()
        for ad in hazir:
            for tur in kayit:  # yarida kalan kosu, biten bolgeyi yeniden olcmeden surer
                yol = ara / f"{ad}-{tur}.json"
                if not yol.exists():
                    ucus, dis = tur == "ucus", tur == "olculemeyen"
                    roller = ["eski"] if ucus else ["eski", "cok_eski"]
                    s = tek_kare.bolge_kos(
                        ad, e, d, "temiz", roller, tek_kare.KARE_SAYISI, "ucus" if ucus else "nokta", dis
                    )
                    gecici = yol.with_suffix(".yarim")
                    gecici.write_text(json.dumps(s), encoding="utf8")
                    gecici.replace(yol)
                kayit[tur].append(json.loads(yol.read_text(encoding="utf8")))
            print("olculdu", ad, flush=True)
    c = {
        "etiket": etiket,
        "bolgeler": {
            ad: {
                "grup": h["grup"],
                "drone_alani_ha": h["drone_alani_ha"],
                "haritalar": {
                    r: {
                        "tarih": m["tarih"],
                        "uyum": m["kullanilan"] / max(1, m["blok"]),
                        "u_ref_m": m["u_ref_m"],
                        "olculebilir": bool(referans.kullanilabilir(m)),
                    }
                    for r, m in h["haritalar"].items()
                },
            }
            for ad, h in hazir.items()
        },
        "tek_kare": kareler(kayit["nokta"], paket),
        "ucus": ucuslar(kayit["ucus"], paket),
        "olculemeyen": kareler(kayit["olculemeyen"], paket, 50.0),
    }
    SONUC.write_text(json.dumps(yuvarla(c), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(
        json.dumps(
            yuvarla({"tek_kare": {r: v["tum"] for r, v in c["tek_kare"].items()}, "ucus": c["ucus"].get("tum")}),
            indent=1,
        )
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("asama", choices=["hazirla", "olc"])
    p.add_argument("bolge", nargs="*")
    a = p.parse_args()
    if a.asama == "hazirla":
        hazirla(a.bolge)
    else:
        olc()


if __name__ == "__main__":
    main()
