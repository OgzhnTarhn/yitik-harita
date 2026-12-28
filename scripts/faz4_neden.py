"""Faz 4: hatanin nedenini karsi-olgusal etiketlerle ogrenir ve grup disarida birakarak olcer (ADR 0005).

Cikti: results/faz4_neden.json; arayuzun kullandigi model veri/sonuc/guven/neden.json
"""

import json
from collections import Counter

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.preprocessing import StandardScaler

from guven_ortak import AL_M, KOK, oku

SINIFLAR = ("harita_degismis", "dokusuz", "goruntu_bozuk", "yanlis_eslesme")
GORUNUM = ("parlaklik", "kontrast", "netlik", "duz_oran")
OZELLIK = ("ic", "ic_orani", "eslesme", "yayilim", "guven_ort", "aday_skoru", "aday_farki", "ikinci_ic", "yaw_fark",
           "h_fark", "on_uzaklik")  # fmt: skip
LOG = {"ic", "eslesme", "ikinci_ic", "on_uzaklik"}
AZ, TEKRAR = 20, 2000


def basarili(s: dict) -> bool:
    return s["hata"] is not None and s["hata"] <= AL_M


def girdi(kare: dict, s: dict) -> list[float]:
    """Ucusta bilinen sayilar; konum yoksa harita parcasi sayilari sifirdir ve bunu ayri bir isaret soyler."""
    o = s["ozellik"]
    x = [float(np.log1p(o[a])) if a in LOG else float(o[a]) for a in OZELLIK]
    h = s["harita_gorunum"]
    x += [kare["gorunum"][a] for a in GORUNUM] + [h[a] if h else 0.0 for a in GORUNUM] + [float(h is None)]
    return x


def etiketle(temiz: dict, bozuk: dict | None):
    """Bir bolgenin basarisiz karelerini (girdi, etiket) olarak verir; ters: eski basarili, guncel basarisiz sayisi."""
    s = temiz["sonuclar"]
    if any(r not in s for r in ("eski", "guncel", "oz")):
        return [], None
    x, ters = [], 0
    for k, e, g, o in zip(temiz["kareler"], s["eski"], s["guncel"], s["oz"], strict=True):
        ters += basarili(e) and not basarili(g)
        if basarili(e):
            continue
        ad = "dokusuz" if not basarili(o) else "harita_degismis" if basarili(g) else "yanlis_eslesme"
        x.append((girdi(k, e), ad))
    if bozuk is not None:
        eski = {r["no"]: r for r in s["eski"]}
        for k, b in zip(bozuk["kareler"], bozuk["sonuclar"]["eski"], strict=True):
            if k["no"] in eski and basarili(eski[k["no"]]) and not basarili(b):
                x.append((girdi(k, b), "goruntu_bozuk"))
    return x, {"kare": len(s["eski"]), "ters": ters}


def agirlik(y: np.ndarray, grup: np.ndarray) -> np.ndarray:
    """Grup-sinif hucreleri esit agirlikta."""
    c = Counter(zip(y.tolist(), grup.tolist(), strict=True))
    n = Counter(k[0] for k in c)
    return np.array([1 / (c[a, b] * n[a]) for a, b in zip(y.tolist(), grup.tolist(), strict=True)]) * len(y) / len(n)


def uydur(x, y, grup):
    o = StandardScaler().fit(x)
    return o, LogisticRegression(C=0.3, max_iter=3000).fit(o.transform(x), y, sample_weight=agirlik(y, grup))


def kural(x_egitim, y_egitim, x):
    """Iki esikli el kurali; esikler egitim gruplarindan (bozuk/dokusuz olmayanlarin %10 ve %90 kantili)."""
    n = len(OZELLIK)
    net, duz = n + GORUNUM.index("netlik"), n + GORUNUM.index("duz_oran")
    en, ed = (
        np.quantile(x_egitim[y_egitim != "goruntu_bozuk", net], 0.1),
        np.quantile(x_egitim[y_egitim != "dokusuz", duz], 0.9),
    )
    return np.where(x[:, net] < en, "goruntu_bozuk", np.where(x[:, duz] > ed, "dokusuz", "harita_degismis"))


def f1_araligi(y, a, b, grup, siniflar):
    """Grup bootstrap: a'nin F1'i ve a-b farki icin %95 aralik."""
    rng, g = np.random.default_rng(0), np.unique(grup)
    yer = {k: np.flatnonzero(grup == k) for k in g}

    def f(t, i):
        return f1_score(y[i], t[i], labels=siniflar, average="macro", zero_division=0)

    ham, fark = [], []
    for _ in range(TEKRAR):
        i = np.concatenate([yer[k] for k in rng.choice(g, len(g))])
        ham.append(f(a, i))
        fark.append(ham[-1] - f(b, i))
    return np.quantile(ham, [0.025, 0.975]), np.quantile(fark, [0.025, 0.975])


def main():
    bozuk = {b["bolge"]: b for b in oku("tek_kare", "bozuk", "aliked-lightglue")}
    x, y, grup, ters, toplam, bolge = [], [], [], 0, 0, 0
    for t in oku("tek_kare", "temiz", "aliked-lightglue"):
        r, s = etiketle(t, bozuk.get(t["bolge"]))
        if s is None:
            continue
        bolge, ters, toplam = bolge + 1, ters + s["ters"], toplam + s["kare"]
        for xi, yi in r:
            x.append(xi)
            y.append(yi)
            grup.append(t["grup"])
    x, y, grup = np.array(x), np.array(y), np.array(grup)
    sayi = Counter(y.tolist())
    siniflar = [s for s in SINIFLAR if sayi[s] >= AZ]
    m = np.isin(y, siniflar)
    x, y, grup = x[m], y[m], grup[m]
    tahmin, elle, sik = (np.empty(len(y), dtype=object) for _ in range(3))
    for g in np.unique(grup):
        i, d = grup == g, grup != g
        o, model = uydur(x[d], y[d], grup[d])
        tahmin[i] = model.predict(o.transform(x[i]))
        elle[i] = kural(x[d], y[d], x[i])
        sik[i] = Counter(y[d].tolist()).most_common(1)[0][0]
    puan = {ad: float(f1_score(y, t.astype(str), labels=siniflar, average="macro", zero_division=0))
            for ad, t in (("model", tahmin), ("elle_kural", elle), ("en_sik", sik))}  # fmt: skip
    taban = "elle_kural" if puan["elle_kural"] >= puan["en_sik"] else "en_sik"
    ar, fark = f1_araligi(y, tahmin.astype(str), {"elle_kural": elle, "en_sik": sik}[taban].astype(str), grup, siniflar)
    degisen = sayi["harita_degismis"]
    sonuc = {
        "bolge": bolge, "kare": toplam, "ornek": dict(sayi), "siniflar": siniflar,
        "etiket_denetimi": {"degismis_orani": round(degisen / toplam, 4), "ters_oran": round(ters / toplam, 4)},
        "f1": {k: round(v, 4) for k, v in puan.items()}, "f1_aralik": np.round(ar, 4).tolist(), "taban": taban,
        "fark_aralik": np.round(fark, 4).tolist(), "model_kullanilir": bool(fark[0] > 0),
        "karisiklik": {"satir": "etiket", "sutun": "tahmin",
                       "tablo": confusion_matrix(y, tahmin.astype(str), labels=siniflar).tolist()},
    }  # fmt: skip
    yol = KOK / "results/faz4_neden.json"
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    o, model = uydur(x, y, grup)
    paket = {"siniflar": model.classes_.tolist(), "ozellik": OZELLIK, "gorunum": GORUNUM, "ort": o.mean_.tolist(),
             "olcek": o.scale_.tolist(), "katsayi": model.coef_.tolist(), "sabit": model.intercept_.tolist(),
             "kullanilir": sonuc["model_kullanilir"]}  # fmt: skip
    yol = KOK / "veri/sonuc/guven/neden.json"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(paket), encoding="utf8")
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
