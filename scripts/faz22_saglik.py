"""Ucustan once harita sagligi: model gelistirmede secilip kilitlenir, yeni yerlerde bir kez olculur (ADR 0025).

python scripts/faz22_saglik.py sec            -> configs/saglik.json (ozellikler: faz22_kesif.py ozellik)
python scripts/faz22_saglik.py ozellik        -> olcum yerlerinin ozellikleri
python scripts/faz22_saglik.py ozet           -> results/faz22_saglik.json
"""

import argparse
import json

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from faz3_ozet import aralik
from faz22_kesif import ARA, BENZERSIZLIK, sakla
from guven_ortak import KOK, oku
from yitik.aday import DinoTanimlayici, parca_kes
from yitik.saglik import benzersizlik, doku
from yitik.yerlesim import SkorHesabi, YerlesimDizini

AYAR, SONUC, OLCUM = KOK / "configs/saglik.json", KOK / "results/faz22_saglik.json", ARA / "saglik_olcum.json"
ZAYIF = 0.5  # modele gore karelerin yarisindan azi bulunacaksa "zayif"
DOKU = ("std", "ort", "kenar", "ince", "kalin", "ince_kalin", "kose", "kose_orani", "yesil", "koyu", "duz", "tekrar",
        "dikgen", "renk")  # fmt: skip
SETLER = {"kose": ("kose",), "doku": DOKU, "benzersizlik": BENZERSIZLIK, "ikisi": (*DOKU, *BENZERSIZLIK)}


def tablo(satirlar: list[dict], adlar) -> tuple[np.ndarray, ...]:
    """Eksik olculer (haritanin kenari) sifir yerine gelistirme ortalamasiyla doldurulmak uzere nan kalir."""
    x = np.array([[q[a] for a in adlar] for q in satirlar], float)
    g = np.array([q["grup"] for q in satirlar])
    say = {u: (g == u).sum() for u in set(g.tolist())}
    return x, np.array([q["iyi"] for q in satirlar]), g, np.array([1 / say[u] for u in g])


def egit(x, y, w):
    """Lojistik model; eksik olculer egitim ortalamasiyla dolar. Her yer esit agirlikta."""
    ort = np.nanmean(x, 0)
    m = make_pipeline(StandardScaler(), LogisticRegression(alpha=10, max_iter=1000))
    m.fit(np.where(np.isfinite(x), x, ort), y, logisticregression__sample_weight=w)
    o, k = m[0], m[1]
    kat = k.coef_[0] / o.scale_
    return {"ortalama": ort.tolist(), "katsayi": kat.tolist(), "sabit": float(k.intercept_[0] - kat @ o.mean_)}


def olasilik(m: dict, x: np.ndarray) -> np.ndarray:
    x = np.where(np.isfinite(x), x, m["ortalama"])
    return 1 / (1 + np.exp(-(x @ np.array(m["katsayi"]) + m["sabit"])))


def sec() -> None:
    """Olcu kumesini yeri disarida birakan dogrulamayla secer; model butun gelistirmeyle yeniden egitilir."""
    s = [q for p in sorted(ARA.glob("saglik_[0-9].json")) for q in json.loads(p.read_text(encoding="utf8"))]
    s, auc = [q for q in s if q["rol"] == "eski"], {}
    for ad, adlar in SETLER.items():
        x, y, g, w = tablo(s, adlar)
        p = np.zeros(len(y))
        for u in set(g.tolist()):
            p[g == u] = olasilik(egit(x[g != u], y[g != u], w[g != u]), x[g == u])
        zayif = p < ZAYIF
        auc[ad] = {"auc": round(float(roc_auc_score(y, p, sample_weight=w)), 4),
                   "zayif_orani": round(float(np.average(zayif, weights=w)), 3),
                   "basari_zayif": round(float(np.average(y[zayif], weights=w[zayif])), 3),
                   "basari_iyi": round(float(np.average(y[~zayif], weights=w[~zayif])), 3)}  # fmt: skip
        print(ad, auc[ad])
    secilen = max(auc, key=lambda a: auc[a]["auc"])
    x, y, g, w = tablo(s, SETLER[secilen])
    c = {"olculer": SETLER[secilen], "secilen": secilen, "zayif_altinda": ZAYIF, **egit(x, y, w),
         "gelistirme": auc, "kare": len(y), "yer": len(set(g.tolist()))}  # fmt: skip
    AYAR.write_text(json.dumps(c, indent=1) + "\n", encoding="utf8")


def haritalar():
    """Olcum yerleri: (kayit, eski haritayi okuyan is); ADR 0017 pencereleri ve ADR 0019 bolgeleri."""
    import afet_yas
    from yitik import izgara

    ayar = json.loads(afet_yas.AYAR.read_text(encoding="utf8"))
    asil, pencere = {y["ad"]: y["asil"] for y in ayar["yas"]}, {p["ad"]: p for p in afet_yas.pencereler(ayar)}
    for b in oku("tek_kare", "temiz", "aliked-lightglue_afetyas"):
        p = pencere[b["bolge"]]
        epsg, _, dis = afet_yas.kutular(p, ayar["yarim_kenar_m"])
        gun = p["haritalar"][asil.get(p["ad"], "once")]
        yield b, lambda p=p, gun=gun, epsg=epsg, dis=dis: afet_yas.goruntu(p, gun, epsg, dis)
    for b in oku("tek_kare", "temiz", "aliked-lightglue_yenibolge"):
        if b["sonuclar"]:
            yield b, lambda b=b: izgara.oku(KOK / "veri/yeni" / b["bolge"] / "harita_eski.tif")


def yer_olculeri(b: dict, h, d) -> list[dict]:
    hucreler, cikti = YerlesimDizini(h, d).hucreler, []
    hesap = SkorHesabi(hucreler)
    for s in b["sonuclar"]["eski"]:
        o = doku(parca_kes(h, s["gercek"], 130.0, 0.5)[0])
        o |= benzersizlik(hucreler, hesap, s["gercek"]) or dict.fromkeys(BENZERSIZLIK, np.nan)
        kume = "uydu" if b["rol"] == "uydu" else "yeni"
        cikti.append({"grup": b["bolge"], "kume": kume, "iyi": s["hata"] is not None and s["hata"] <= 25} | o)
    return cikti


def ozellik() -> None:
    """Olcum yerlerinin olculeri; basari, bugun yayinda olan sistemin o karedeki sonucudur."""
    d, cikti = DinoTanimlayici(), []
    for b, harita in haritalar():
        cikti += sakla(f"olcum-{b['bolge']}", lambda b=b, harita=harita: yer_olculeri(b, harita(), d))
    OLCUM.write_text(json.dumps(cikti), encoding="utf8")


def ozet() -> None:
    m, s = json.loads(AYAR.read_text(encoding="utf8")), json.loads(OLCUM.read_text(encoding="utf8"))
    x, y, g, w = tablo(s, m["olculer"])
    p = olasilik(m, x)
    zayif, kume = p < m["zayif_altinda"], np.array([q["kume"] for q in s])

    def olc(sec) -> dict:
        y_, p_, w_, g_, z_ = y[sec], p[sec], w[sec], g[sec], zayif[sec]
        rng, yerler, cekim = np.random.default_rng(0), sorted(set(g_.tolist())), []
        for _ in range(1000):
            i = np.concatenate([np.flatnonzero(g_ == u) for u in rng.choice(yerler, len(yerler))])
            if 0 < y_[i].sum() < len(i):
                cekim.append(roc_auc_score(y_[i], p_[i], sample_weight=w_[i]))
        r = {"yer": len(yerler), "kare": len(y_), "auc": float(roc_auc_score(y_, p_, sample_weight=w_)),
             "auc_alt": float(np.percentile(cekim, 2.5)), "auc_ust": float(np.percentile(cekim, 97.5)),
             "zayif_orani": float(np.average(z_, weights=w_))}  # fmt: skip
        for ad, q in (("basari_zayif", z_), ("basari_iyi", ~z_)):
            r[ad] = aralik(y_[q].astype(float), g_[q]) if q.any() else None
        return r

    c = {"hepsi": olc(np.ones(len(y), bool))} | {k: olc(kume == k) for k in ("uydu", "yeni")}
    c["yerler"] = {u: {"olasilik": round(float(p[g == u].mean()), 3), "basari": round(float(y[g == u].mean()), 3)}
                   for u in sorted(set(g.tolist()))}  # fmt: skip
    h = c["hepsi"]
    fark = h["basari_iyi"]["deger"] - h["basari_zayif"]["deger"] if h["basari_zayif"] and h["basari_iyi"] else 0.0
    c |= {"fark": fark, "olcut": {"ayirma": h["auc"] >= 0.70, "yararli": fark >= 0.15}}
    SONUC.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(json.dumps({k: v for k, v in c.items() if k != "yerler"}, indent=1))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("is_", choices=("sec", "ozellik", "ozet"))
    {"sec": sec, "ozellik": ozellik, "ozet": ozet}[a.parse_args().is_]()
