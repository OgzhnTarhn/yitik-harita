"""Faz 5 ozeti: onarimsiz ve onarilmis haritada ikinci ucus, zehirleme -> results/faz5_onarim.json"""

import json

import numpy as np

from faz4_sinir import yuvarla
from guven_ortak import AL_M, KOK
from yitik.istatistik import grup_bootstrap

GIRDI = KOK / "veri/sonuc/onarim"
POLITIKALAR = ("kapisiz", "yalniz_sinir", "sinir_odometri", "uc_kapi", "dogru_konum")


def durum(satirlar: list[dict]) -> dict[str, np.ndarray]:
    hata = np.array([np.inf if s["hata"] is None else s["hata"] for s in satirlar])
    kabul = np.array([s["pl"] is not None and s["pl"] <= AL_M for s in satirlar])
    return {"basari": hata <= AL_M, "kabul": kabul, "yanlis": kabul & (hata > AL_M), "dogru": kabul & (hata <= AL_M)}


def oranlar(satirlar: list[dict]) -> dict[str, float]:
    d = durum(satirlar)
    kosullu = d["yanlis"].sum() / d["kabul"].sum() if d["kabul"].any() else np.nan
    return {ad: float(v.mean()) for ad, v in d.items()} | {"kosullu_yanlis": float(kosullu)}


def fark(eski: list[dict], yeni: list[dict]) -> dict[str, float]:
    """Ayni karelerin iki haritadaki farki; zarar ve yarar ADR 0001 tanimiyla."""
    a, b = durum(eski), durum(yeni)
    return {
        "basari_artisi": float(b["basari"].mean() - a["basari"].mean()),
        "kabul_artisi": float(b["kabul"].mean() - a["kabul"].mean()),
        "yanlis_guven_artisi": float(b["yanlis"].mean() - a["yanlis"].mean()),
        "zarar": float((b["yanlis"] & ~a["yanlis"]).mean()),
        "yarar": float((b["dogru"] & ~a["dogru"]).mean()),
    }


def grupla(kayitlar: list[dict], gruplar: list[str], ikinci) -> list[tuple[list[dict], list[dict]]]:
    """Ayni grubun ciftlerini kare kare birlestirir: once grup ici oran, sonra gruplarin ortalamasi (ADR 0001)."""
    c = {g: ([], []) for g in gruplar}
    for k, g in zip(kayitlar, gruplar, strict=True):
        c[g][0].extend(k["eski"])
        c[g][1].extend(ikinci(k))
    return list(c.values())


def olc(kayitlar: list[dict], ikinci) -> tuple[list[dict], list[str]]:
    """Her grup icin ikinci ucusun oranlari ve eskiye gore farki."""
    grup = [k["grup"] for k in kayitlar]
    ciftler = grupla(kayitlar, grup, ikinci)
    return [oranlar(y) | fark(e, y) for e, y in ciftler], list(dict.fromkeys(grup))


def topla(satirlar: list[dict], gruplar: list[str]) -> dict:
    """Grup ortalamasi ve grup bootstrap araligi."""
    c = {}
    for ad in satirlar[0]:
        o, alt, ust = grup_bootstrap(np.array([s[ad] for s in satirlar]), np.array(gruplar))
        c[ad] = {"deger": o, "alt": alt, "ust": ust}
    return c


def onarim(kayitlar: list[dict]) -> dict:
    grup = [k["grup"] for k in kayitlar]
    s = {"grup_sayisi": len(set(grup)), "ciftler": {}, "eski": topla(*olc(kayitlar, lambda k: k["eski"]))}
    s["eski"] = {a: s["eski"][a] for a in oranlar(kayitlar[0]["eski"])}
    for k in kayitlar:
        s["ciftler"][k["cift"]] = {
            "grup": k["grup"], "rol": k["rol"], "referans": k["referans"], "ikinci_kare": k["ikinci_kare"],
            "cevre": k["cevre"], "eski": oranlar(k["eski"]),
            "guncel_uydu": oranlar(k["guncel"]) if "guncel" in k else None,
            "politikalar": {
                p: {**{a: b for a, b in v.items() if a != "ikinci"},
                    **oranlar(v["ikinci"]), **fark(k["eski"], v["ikinci"])}
                for p, v in k["politikalar"].items()
            },
        }  # fmt: skip
    s["politikalar"] = {p: topla(*olc(kayitlar, lambda k, p=p: k["politikalar"][p]["ikinci"])) for p in POLITIKALAR}
    # Kontrol ciftlerindeki kazanc sensor benzerligidir; degisime ozgu yarar ikisinin farkidir (ADR 0004)
    s["role_gore"] = {}
    for rol in sorted({k["rol"] for k in kayitlar}):
        r = [k for k in kayitlar if k["rol"] == rol]
        s["role_gore"][rol] = {"cift": len(r), "grup_sayisi": len({k["grup"] for k in r})}
        for p in POLITIKALAR:
            # Iki grupla guven araligi anlamsizdir; grup degerleri yazilir
            satir, g = olc(r, lambda k, p=p: k["politikalar"][p]["ikinci"])
            s["role_gore"][rol][p] = {
                a: {"deger": float(np.mean([x[a] for x in satir])),
                    "gruplar": {ad: x[a] for ad, x in zip(g, satir, strict=True)}}
                for a in satir[0]
            }  # fmt: skip
    if {"degismis", "kontrol"} <= set(s["role_gore"]):
        a, b = (s["role_gore"][r]["uc_kapi"]["basari_artisi"]["deger"] for r in ("degismis", "kontrol"))
        s["degisime_ozgu_basari_artisi"] = a - b
    ana = s["politikalar"]["uc_kapi"]
    s["kapi"] = {
        "basari_artisi": ana["basari_artisi"]["deger"], "yanlis_guven_artisi": ana["yanlis_guven_artisi"]["deger"],
        "zarar": ana["zarar"]["deger"],
        "gecti": bool(ana["basari_artisi"]["deger"] > 0 and ana["yanlis_guven_artisi"]["deger"] <= 0.02
                      and ana["zarar"]["deger"] <= 0.05),
        "tutmayan_ciftler": [
            c for c, v in s["ciftler"].items()
            if not (v["politikalar"]["uc_kapi"]["basari_artisi"] > 0
                    and v["politikalar"]["uc_kapi"]["yanlis_guven_artisi"] <= 0.02
                    and v["politikalar"]["uc_kapi"]["zarar"] <= 0.05)
        ],
    }  # fmt: skip
    return s


def zehir(kayitlar: list[dict]) -> list[dict]:
    """Her zehirleme kosulu ve politika icin grup ortalamalari."""
    satirlar, gruplar = [], sorted({k["grup"] for k in kayitlar})
    for i, ilk in enumerate(kayitlar[0]["kosullar"]):
        s = {a: ilk[a] for a in ("tur", "kayma_m", "oran")}
        for p in ("yalniz_sinir", "sinir_odometri", "uc_kapi"):
            # Ayni grubun ciftleri once birlestirilir (ADR 0001)
            v = [
                {a: sum(k["kosullar"][i][p][a] for k in kayitlar if k["grup"] == g)
                 for a in ("zehirli_yazilan", "zehirli", "yazilan", "kare")}
                for g in gruplar
            ]  # fmt: skip
            s[p] = {
                **topla(*olc(kayitlar, lambda k, i=i, p=p: k["kosullar"][i][p]["ikinci"])),
                **topla(
                    [
                        {
                            "zehirli_yazilan_orani": x["zehirli_yazilan"] / x["zehirli"] if x["zehirli"] else 0.0,
                            "yazilan_orani": x["yazilan"] / x["kare"],
                        }
                        for x in v
                    ],
                    gruplar,
                ),
            }
        satirlar.append(s)
    return satirlar


def main():
    def oku(ad):
        return [json.loads(p.read_text(encoding="utf8")) for p in sorted(GIRDI.glob(f"*/{ad}.json"))]

    o, z = oku("onar"), oku("zehir")
    s = {"elenen": {x["cift"]: x["neden"] for x in oku("elendi")}, "onarim": onarim(o), "zehir": zehir(z) if z else []}
    (KOK / "results/faz5_onarim.json").write_text(
        json.dumps(yuvarla(s) | {"zehir": [yuvarla(x) for x in s["zehir"]]}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf8",
    )
    print(json.dumps(yuvarla(s["onarim"]["kapi"]), ensure_ascii=False))
    for p, v in s["onarim"]["politikalar"].items():
        print(p, {a: round(b["deger"], 3) for a, b in v.items()})


if __name__ == "__main__":
    main()
