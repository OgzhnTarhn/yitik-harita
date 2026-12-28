"""Faz 4: guven puani karsilastirmasi (AURC), uc hata siniri yontemi, gecis denemesi -> results/faz4_sinir.json"""

import argparse
import json

import numpy as np

from guven_ortak import AL_M, ALFA, KOK, Tablo, oku, tablo
from yitik import guven
from yitik.istatistik import aurc, grup_bootstrap

YONTEMLER = {
    "sabit_yaricap": ("sabit", "crc"),
    "kare_conformal": ("ic", "bolunmus"),
    "bolge_risk_ic": ("ic", "crc"),
    "bolge_risk_dogrusal": ("dogrusal", "crc"),
}


def loro_olasilik(t: Tablo) -> np.ndarray:
    p = np.zeros(len(t.ic))
    for g in np.unique(t.grup):
        m = guven.OlasilikModeli().uydur(t.ax[t.agrup != g], t.ay[t.agrup != g], t.agrup[t.agrup != g])
        p[t.grup == g] = m.olasilik(t.x[t.grup == g])
    return np.where(np.isnan(t.hata), 0.0, p)


def aurc_farki(t: Tablo, p: np.ndarray, tekrar=2000) -> dict:
    """Grup basina AURC; fark = ogrenilmis - ic nokta sayisi (eksi olmasi ogrenilmisin lehine)."""
    hatali = ~(np.nan_to_num(t.hata, nan=1e9) <= AL_M)
    g = np.unique(t.grup)
    a = np.array([aurc(p[t.grup == k], hatali[t.grup == k]) for k in g])
    b = np.array([aurc(t.ic[t.grup == k], hatali[t.grup == k]) for k in g])
    f, alt, ust = grup_bootstrap(a, g, tekrar=tekrar, eslenik=b)
    return {
        "ogrenilmis": float(a.mean()),
        "ic_sayisi": float(b.mean()),
        "fark": f,
        "alt": alt,
        "ust": ust,
        "ogrenilmis_secilir": bool(ust < 0),
    }


def yuvarla(o):
    if isinstance(o, dict):
        return {str(k): yuvarla(v) for k, v in o.items()}
    if isinstance(o, float | np.floating):
        return round(float(o), 4) if np.isfinite(o) else None
    return o


def gecis(t: Tablo, olcek_turu: str) -> dict:
    """Yalniz afet yasamamis gruplarla kur, afet bolgelerinde olc (ve tersi)."""
    sonuc = {}
    for ad, kaynak in (("kontrolden_afete", "kontrol"), ("afetten_kontrole", "degismis")):
        k = t.rol == kaynak
        h = (t.rol != kaynak) & ~np.isin(t.grup, np.unique(t.grup[k]))
        puan = {}
        for g in np.unique(t.grup[k]):
            ic, dis = k & (t.grup == g), k & (t.grup != g)
            o = guven.OlcekModeli(olcek_turu).uydur(t.x[dis], t.ic[dis], t.hata[dis], t.grup[dis])
            puan[g] = np.nan_to_num(t.hata[ic] / o.olcek(t.x[ic], t.ic[ic]), nan=0.0)
        lam = guven.crc_esigi(puan, ALFA)
        o = guven.OlcekModeli(olcek_turu).uydur(t.x[k], t.ic[k], t.hata[k], t.grup[k])
        pl = np.where(np.isnan(t.hata[h]), np.inf, lam * o.olcek(t.x[h], t.ic[h]))
        sonuc[ad] = {"esik": lam, "kurulan_grup": len(puan), **guven.sinir_ozeti(pl, t.hata[h], t.grup[h], AL_M)}
    return sonuc


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--eslestirici", default="aliked-lightglue")
    a.add_argument("--harita", default="eski")
    a = a.parse_args()
    t = tablo(oku("tek_kare", "temiz", a.eslestirici), (a.harita,))
    p = loro_olasilik(t)
    cikti = {
        "eslestirici": a.eslestirici,
        "harita": a.harita,
        "alfa": ALFA,
        "kare": len(t.ic),
        "grup": len(set(t.grup)),
        "aurc": aurc_farki(t, p),
        "yontemler": {},
        "gecis": {},
    }
    for ad, (tur, kal) in YONTEMLER.items():
        s = guven.loro_sinir(t.x, t.ic, t.hata, t.grup, tur, kal, ALFA)
        o = {}
        for altkume, m in (
            ("tum", np.ones(len(t.ic), bool)),
            ("kontrol", t.rol == "kontrol"),
            ("degismis", t.rol == "degismis"),
        ):
            for al in (10.0, 25.0, 50.0):
                o[f"{altkume}/{al:.0f}"] = guven.sinir_ozeti(s.pl[m], t.hata[m], t.grup[m], al)
        cikti["yontemler"][ad] = o
    for tur in ("ic", "dogrusal"):
        cikti["gecis"][tur] = gecis(t, tur)
    for o in cikti["yontemler"].values():
        k, c = o["tum/25"], o["kontrol/25"]
        o["kapi"] = bool(k["asim"] <= ALFA and k["en_kotu_asim"] <= 0.40 and c["kullanilabilirlik"] >= 0.50)
    (KOK / "results/faz4_sinir.json").write_text(
        json.dumps(yuvarla(cikti), indent=1, ensure_ascii=False), encoding="utf8"
    )
    print("AURC", yuvarla(cikti["aurc"]))
    for ad, o in cikti["yontemler"].items():
        print(ad, "KAPI", o["kapi"])
        for k in ("tum/25", "kontrol/25", "degismis/25"):
            print(
                "  ",
                k,
                {
                    q: yuvarla(o[k][q])
                    for q in (
                        "asim",
                        "en_kotu_asim",
                        "kullanilabilirlik",
                        "yanlis_guven",
                        "kosullu_yanlis_guven",
                        "kabul_dogru",
                        "medyan_pl",
                    )
                },
            )
    for tur, o in cikti["gecis"].items():
        for ad, v in o.items():
            print(
                "GECIS",
                tur,
                ad,
                {q: yuvarla(v[q]) for q in ("asim", "en_kotu_asim", "kullanilabilirlik", "yanlis_guven")},
            )


if __name__ == "__main__":
    main()
