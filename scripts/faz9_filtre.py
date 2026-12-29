"""Yeni ucus filtresi, daha once uretilmemis yorungelerde -> results/faz9_filtre_<tur>.json (olcutler: ADR 0012).

Kullanim: python scripts/faz9_filtre.py --tur 1|2
"""

import argparse
import json

import numpy as np

from faz3_ozet import aralik
from guven_ortak import KOK
from yitik.filtre import FiltreAyari
from yol_haritasi_teshis import ROLLER, TOHUM, kararlar, ucus_filtrele

ONCEKI = FiltreAyari(yumusatma=1.0, rastgele_oran=0.0)
TURLAR = {  # ucus kayitlarinin eki ve sinanan ayar
    1: ("_yeni", FiltreAyari(yumusatma=1.0, rastgele_oran=0.02, kurtarma_kaniti=0.0)),
    2: ("_yeni2", FiltreAyari(yumusatma=0.5, rastgele_oran=0.02, kurtarma_kaniti=2.0)),
}
OLCULER = ("basari", "emin", "emin_ama_yanlis")
YANLIS_SINIRI, DUSUS_SINIRI, EMIN_SINIRI = 0.01, 0.04, 0.70


def kapi(roller: dict) -> dict[str, bool]:
    """ADR 0012'nin ilk uc olcutu; her biri iki rolde ayri ayri tutmali."""
    k = {
        "yanlis": all(r["kurtarma"]["emin_ama_yanlis"]["deger"] <= YANLIS_SINIRI for r in roller.values()),
        "dusus": all(r["basari_farki"]["deger"] >= -DUSUS_SINIRI for r in roller.values()),
        "emin": all(r["kurtarma"]["emin"]["deger"] >= EMIN_SINIRI for r in roller.values()),
    }
    return k | {
        "gecti": all(k.values()),
        "onceki_de_yanlis_sinirinda": all(
            r["onceki"]["emin_ama_yanlis"]["deger"] <= YANLIS_SINIRI for r in roller.values()
        ),
    }


def en_uzun_dizi(isaretler) -> int:
    """Art arda en cok kac karede emin ama yanlis kaldi."""
    en, simdi = 0, 0
    for x in isaretler:
        simdi = simdi + 1 if x else 0
        en = max(en, simdi)
    return en


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tur", type=int, choices=TURLAR, required=True)
    tur = p.parse_args().tur
    ek, yeni = TURLAR[tur]
    ayarlar = {"onceki": ONCEKI, "kurtarma": yeni}
    ucuslar = kararlar(ek)
    satir = {a: [] for a in ayarlar}
    kunye, yanlis, dizi = [], {a: {} for a in ayarlar}, dict.fromkeys(ayarlar, 0)
    for x in ucuslar:
        for t in range(TOHUM):
            for ad, ayar in ayarlar.items():
                s = ucus_filtrele(x, ayar, t)
                satir[ad] += s
                dizi[ad] = max(dizi[ad], en_uzun_dizi(q[2] for q in s))
                if n := sum(q[2] for q in s):
                    anahtar = f"{x['rol']}/{x['bolge']}/{x['u']}"
                    yanlis[ad][anahtar] = yanlis[ad].get(anahtar, 0) + n
            kunye += [(x["rol"], x["grup"])] * len(s)
    rol, grup = (np.array(v) for v in zip(*kunye, strict=True))
    d = {ad: np.array(v, dtype=float) for ad, v in satir.items()}
    roller = {}
    for r in ROLLER:
        m = rol == r
        roller[r] = {"grup": len(set(grup[m])), "ucus": sum(x["rol"] == r for x in ucuslar)}
        roller[r] |= {a: {o: aralik(d[a][m, i], grup[m]) for i, o in enumerate(OLCULER)} for a in ayarlar}
        roller[r]["basari_farki"] = aralik(d["kurtarma"][m, 0], grup[m], d["onceki"][m, 0])
    cikti = {
        "tohum": TOHUM,
        "roller": roller,
        "yanlis_kareler": yanlis,
        "en_uzun_yanlis_kare": dizi,
        "kapi": kapi(roller),
    }
    (KOK / f"results/faz9_filtre_{tur}.json").write_text(
        json.dumps(cikti, indent=1, ensure_ascii=False) + "\n", encoding="utf8"
    )
    print(json.dumps(cikti, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
