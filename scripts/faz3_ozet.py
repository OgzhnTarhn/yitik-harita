"""Faz 3 ozetleri: eslestirici karsilastirmasi, eski/guncel harita farki ve ADR 0001 kapisi -> results/faz3_*.json"""

import json
from pathlib import Path

import numpy as np

from yitik import istatistik

KOK = Path(__file__).resolve().parents[1]
SINIRLAR = (10, 25, 50)


def yukle(tur: str, ortam: str, eslestirici: str) -> list[dict]:
    klasor = KOK / "veri/sonuc" / tur / ortam / eslestirici
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted(klasor.glob("*.json"))]


def duz(kayitlar: list[dict], rol: str, bolge_rolu: str | None = None, ortak: set | None = None) -> dict:
    """Bir harita rolundeki butun kareleri yan yana dizer; cevapsiz kare nan hatayla durur."""
    h, g, b, s = [], [], [], []
    for k in kayitlar:
        if rol not in k["sonuclar"] or (bolge_rolu and k["rol"] != bolge_rolu) or (ortak and k["bolge"] not in ortak):
            continue
        for x in k["sonuclar"][rol]:
            h.append(np.nan if x["hata"] is None else x["hata"])
            g.append(k["grup"])
            b.append(k["bolge"])
            s.append(x["sure_s"])
    return {"hata": np.array(h), "grup": np.array(g), "bolge": np.array(b), "sure": np.array(s)}


def aralik(degerler, gruplar, eslenik=None) -> dict:
    t, a, u = istatistik.grup_bootstrap(degerler, gruplar, eslenik=eslenik)
    return {"deger": round(t, 4), "alt": round(a, 4), "ust": round(u, 4)}


def ozet(d: dict) -> dict:
    h, g = d["hata"], d["grup"]
    cevap = np.isfinite(h)
    s = {
        "kare": len(h),
        "bolge": len(set(d["bolge"])),
        "grup": len(set(g)),
        "cevap_orani": aralik(cevap.astype(float), g),
        "medyan_hata_m": round(float(np.median(h[cevap])), 2) if cevap.any() else None,
        "medyan_grup_m": round(float(np.mean([np.median(h[cevap & (g == k)]) for k in set(g[cevap])])), 2)
        if cevap.any()
        else None,
        "grup_medyan_hata_m": {k: round(float(np.median(h[cevap & (g == k)])), 2) for k in sorted(set(g[cevap]))},
        "sure_p50_s": round(float(np.percentile(d["sure"], 50)), 3),
        "sure_p95_s": round(float(np.percentile(d["sure"], 95)), 3),
    }
    for al in SINIRLAR:
        s[f"basari_{al}"] = aralik((cevap & (np.nan_to_num(h, nan=1e9) <= al)).astype(float), g)
    s["grup_basari_25"] = {k: round(float(np.mean(np.nan_to_num(h[g == k], nan=1e9) <= 25)), 3) for k in sorted(set(g))}
    return s


def main():
    ortamlar = sorted(p.name for p in (KOK / "veri/sonuc/tek_kare").iterdir() if p.is_dir())
    cikti = {"eslestiriciler": {}, "olgusal_karsit": {}}
    for ortam in ortamlar:
        for p in sorted((KOK / "veri/sonuc/tek_kare" / ortam).iterdir()):
            kayit = yukle("tek_kare", ortam, p.name)
            if not kayit or p.name.endswith("_olculemeyen"):  # onlar faz3_degisim'in ikincil cozumlemesi
                continue
            satir = {}
            for bolge_rolu in sorted({k["rol"] for k in kayit}):
                for rol in ("eski", "cok_eski", "guncel"):
                    d = duz(kayit, rol, bolge_rolu)
                    if len(d["hata"]):
                        satir[f"{bolge_rolu}/{rol}"] = ozet(d)
            cikti["eslestiriciler"][f"{ortam}/{p.name}"] = satir
            # Ayni kareler, ayni bolgeler: yalniz harita degisiyor
            ortak = {k["bolge"] for k in kayit if {"eski", "guncel"} <= set(k["sonuclar"])}
            if ortak:
                e, g = duz(kayit, "eski", None, ortak), duz(kayit, "guncel", None, ortak)
                bas = [(np.nan_to_num(d["hata"], nan=1e9) <= 25).astype(float) for d in (e, g)]
                cikti["olgusal_karsit"][f"{ortam}/{p.name}"] = {
                    "bolge": len(ortak),
                    "grup": len(set(e["grup"])),
                    "eski": ozet(e),
                    "guncel": ozet(g),
                    "basari_25_farki_guncel_eksi_eski": aralik(bas[1], e["grup"], bas[0]),
                }
    temiz = {k: v for k, v in cikti["eslestiriciler"].items() if k.startswith("temiz/")}
    aday = {k: v["kontrol/eski"] for k, v in temiz.items() if "kontrol/eski" in v}
    # Yarim kalmis bir kosu kapiya giremez: butun kontrol bolgelerini olcen eslestiriciler karsilastirilir
    tam = max((v["bolge"] for v in aday.values()), default=0)
    aday = {k: v for k, v in aday.items() if v["bolge"] == tam}
    if aday:
        en_iyi = max(aday, key=lambda k: aday[k]["basari_25"]["deger"])
        v = aday[en_iyi]
        cikti["kapi"] = {
            "en_iyi": en_iyi,
            "medyan_hata_m": v["medyan_hata_m"],
            "medyan_grup_m": v["medyan_grup_m"],  # ADR 0001'in birimi: once grup ici, sonra gruplarin ortalamasi
            "basari_25": v["basari_25"],
            "gecti": bool(max(v["medyan_hata_m"], v["medyan_grup_m"]) <= 15 and v["basari_25"]["deger"] >= 0.70),
        }
    (KOK / "results/faz3_tek_kare.json").write_text(json.dumps(cikti, indent=1, ensure_ascii=False), encoding="utf8")
    for k, v in cikti["eslestiriciler"].items():
        for r, o in v.items():
            print(
                f"{k:34s} {r:18s} g={o['grup']} n={o['kare']} b25={o['basari_25']['deger']:.3f} "
                f"[{o['basari_25']['alt']:.2f},{o['basari_25']['ust']:.2f}] b10={o['basari_10']['deger']:.2f} "
                f"cevap={o['cevap_orani']['deger']:.2f} med={o['medyan_hata_m']} p95s={o['sure_p95_s']}"
            )
    for k, v in cikti["olgusal_karsit"].items():
        print(
            "KARSIT",
            k,
            v["grup"],
            v["eski"]["basari_25"]["deger"],
            "->",
            v["guncel"]["basari_25"]["deger"],
            v["basari_25_farki_guncel_eksi_eski"],
        )
    print(cikti.get("kapi"))


if __name__ == "__main__":
    main()
