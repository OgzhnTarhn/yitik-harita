"""Referans belirsizligini uydurmada kullanilmayan bloklarda yeniden olcer (ADR 0006) -> results/faz2_capraz.json"""

import json
import math
from pathlib import Path

from yitik import referans

KOK = Path(__file__).resolve().parents[1]


def satir(halkalar: list[dict], u: float) -> dict:
    capraz = math.hypot(*(referans.capraz_belirsizlik(h) for h in halkalar))
    return {"u_ref_m": round(u, 2), "capraz_m": round(capraz, 2)}


def main():
    haritalar, ciftler = {}, {}
    for p in sorted((KOK / "veri/gelistirme").glob("*/hazirlik.json")):
        h = json.loads(p.read_text(encoding="utf8"))
        for ad, o in h["haritalar"].items():
            if referans.kullanilabilir(o):
                haritalar[f"{h['bolge']}/{ad}"] = satir([o], o["u_ref_m"])
    for p in sorted((KOK / "veri/sonuc/onarim").glob("*/referans.json")):
        r = json.loads(p.read_text(encoding="utf8"))
        ciftler[r["cift"]] = {"yol": r["yol"]} | satir(r["halkalar"], r["u_ref_m"])
    h, c = (sorted(v["capraz_m"] for v in d.values()) for d in (haritalar, ciftler))
    ozet = {
        "harita": len(h),
        "medyan_m": h[len(h) // 2],
        "en_buyuk_m": h[-1],
        "sinir_m": round(referans.U_REF_SINIRI_M, 2),
        "siniri_asan": sum(x > referans.U_REF_SINIRI_M for x in (*h, *c)),
        "cift_en_buyuk_m": c[-1],
    }
    cikti = {"ozet": ozet, "haritalar": haritalar, "ciftler": ciftler}
    (KOK / "results/faz2_capraz.json").write_text(
        json.dumps(cikti, indent=1, ensure_ascii=False) + "\n", encoding="utf8"
    )
    print(ozet)


if __name__ == "__main__":
    main()
