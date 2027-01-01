"""Yalniz haritaya bakip "burada konum bulunur mu" sorusunu gelistirme verisinde dener (kabul olcumu degil).

Kullanim: ozellik --dilim i/n | ozet
"""

import argparse
import json

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import tek_kare
from guven_ortak import oku
from yitik import izgara
from yitik.aday import DinoTanimlayici, parca_kes
from yitik.saglik import benzersizlik, doku
from yitik.yerlesim import SkorHesabi

BENZERSIZLIK = ("rakip", "rakip_z", "cevre", "cevre_std", "kendi_z", "keskinlik")
ARA = tek_kare.KOK / "veri/sonuc/teshis"


def sakla(ad, hesapla):
    """Bir yerin olculeri hemen yazilir; olcum yarida kesilirse biten yerler yeniden hesaplanmaz."""
    yol = ARA / f"saglik_yer/{ad}.json"
    if not yol.exists():
        yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = yol.with_suffix(".yarim")
        gecici.write_text(json.dumps(hesapla(), default=float), encoding="utf8")
        gecici.replace(yol)
        print(ad, flush=True)
    return json.loads(yol.read_text(encoding="utf8"))


def yer_olculeri(b, d):
    h = izgara.oku(tek_kare.VERI / b["bolge"] / "harita_eski.tif")
    dizin = tek_kare.dizin_al(tek_kare.VERI / b["bolge"], "eski", h, d, "yerlesim").hucreler
    hesap, cikti = SkorHesabi(dizin), []
    for s in b["sonuclar"]["eski"]:
        o = doku(parca_kes(h, s["gercek"], 130.0, 0.5)[0])
        o |= benzersizlik(dizin, hesap, s["gercek"]) or dict.fromkeys(BENZERSIZLIK, np.nan)
        iyi = s["hata"] is not None and s["hata"] <= 25
        cikti.append({"grup": b["grup"], "bolge": b["bolge"], "rol": "eski", "tur": b["rol"], "iyi": iyi}
                     | {k: float(v) for k, v in o.items()})  # fmt: skip
    return cikti


def ozellik(dilim):
    i, n = map(int, dilim.split("/"))
    d, cikti = DinoTanimlayici(), []
    for b in sorted(oku("tek_kare", "temiz", "aliked-lightglue"), key=lambda b: b["bolge"])[i::n]:
        if "eski" in b["sonuclar"]:
            cikti += sakla(f"gelistirme-{b['bolge']}", lambda b=b: yer_olculeri(b, d))
    (ARA / f"saglik_{i}.json").write_text(json.dumps(cikti), encoding="utf8")


def ozet():
    s = [x for p in sorted(ARA.glob("saglik_*.json")) for x in json.loads(p.read_text(encoding="utf8"))]
    adlar = [k for k in s[0] if k not in ("grup", "bolge", "rol", "tur", "iyi")]
    for sec in (("eski",), ("eski", "guncel", "cok_eski")):
        k = [q for q in s if q["rol"] in sec]
        X, y = np.array([[q[a] for a in adlar] for q in k]), np.array([q["iyi"] for q in k])
        g = np.array([q["grup"] for q in k])
        say = {u: (g == u).sum() for u in set(g)}
        w = np.array([1 / say[u] for u in g])
        print(sec, len(y), "kare", len(say), "yer, basari", round(float(np.average(y, weights=w)), 3))
        for ad, kur in {
            "lojistik": lambda: make_pipeline(StandardScaler(), LogisticRegression(alpha=10, max_iter=1000)),
            "agac": lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=80, learning_rate=0.05,
                                                            min_samples_leaf=40),
        }.items():  # fmt: skip
            p = np.zeros(len(y))
            for u in say:
                m = g != u
                model = kur()
                agir = {"logisticregression__sample_weight": w[m]} if ad == "lojistik" else {"sample_weight": w[m]}
                model.fit(X[m], y[m], **agir)
                p[g == u] = model.predict_proba(X[g == u])[:, 1]
            ic = [roc_auc_score(y[g == u], p[g == u]) for u in say if 5 <= y[g == u].sum() <= say[u] - 5]
            yer = np.array([[p[g == u].mean(), y[g == u].mean()] for u in say])
            auc, r = roc_auc_score(y, p, sample_weight=w), np.corrcoef(yer.T)[0, 1]
            print(f"  {ad} AUC hepsi {auc:.3f}, yer icinde {np.mean(ic):.3f} ({len(ic)} yer), yerler arasi r {r:.2f}")
        for i, a in enumerate(adlar):
            ic = [roc_auc_score(y[g == u], X[g == u, i]) for u in say if 5 <= y[g == u].sum() <= say[u] - 5]
            print(f"    {a:11} {roc_auc_score(y, X[:, i], sample_weight=w):.3f} {np.mean(ic):.3f}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("komut", choices=("ozellik", "ozet"))
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    ozellik(a.dilim) if a.komut == "ozellik" else ozet()
