"""Faz 4: hatanin nedenini karsi-olgusal etiketlerle ogrenir ve grup disarida birakarak olcer (ADR 0005).

Cikti: results/faz4_neden.json; arayuzun kullandigi model veri/sonuc/guven/neden.json
"""

import json
from collections import Counter

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from guven_ortak import AL_M, KOK, oku
from yitik.neden import AYRILMAYAN, BIRLESIK, GIRDI, SINIFLAR, girdi

AZ, TEKRAR = 20, 2000


def basarili(s: dict) -> bool:
    return s["hata"] is not None and s["hata"] <= AL_M


def vektor(k: dict, s: dict) -> np.ndarray:
    olcum = {
        "yaw": k["olc_yaw"],
        "h": k["olc_h"],
        "on_e": s["gercek"][0] + k["on_de"],
        "on_n": s["gercek"][1] + k["on_dn"],
    }
    return girdi(s["adaylar"], olcum, k["gorunum"], s["harita_gorunum"])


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
        x.append((vektor(k, e), ad))
    if bozuk is not None:
        eski = {r["no"]: r for r in s["eski"]}
        for k, b in zip(bozuk["kareler"], bozuk["sonuclar"]["eski"], strict=True):
            if k["no"] in eski and basarili(eski[k["no"]]) and not basarili(b):
                x.append((vektor(k, b), "goruntu_bozuk"))
    return x, {"kare": len(s["eski"]), "ters": ters}


def agirlik(y: np.ndarray, grup: np.ndarray) -> np.ndarray:
    """Grup-sinif hucreleri esit agirlikta."""
    c = Counter(zip(y.tolist(), grup.tolist(), strict=True))
    n = Counter(k[0] for k in c)
    return np.array([1 / (c[a, b] * n[a]) for a, b in zip(y.tolist(), grup.tolist(), strict=True)]) * len(y) / len(n)


def uydur(x, y, grup):
    o = StandardScaler().fit(x)
    return o, LogisticRegression(C=0.3, max_iter=3000).fit(o.transform(x), y, sample_weight=agirlik(y, grup))


def kural(x_egitim, y_egitim, x, siniflar):
    """Iki esikli el kurali; esikler egitim gruplarindan (bozuk/dokusuz olmayanlarin %10 ve %90 kantili)."""
    net, duz = GIRDI.index("kare_netlik"), GIRDI.index("kare_duz_oran")
    en, ed = (
        np.quantile(x_egitim[y_egitim != "goruntu_bozuk", net], 0.1),
        np.quantile(x_egitim[y_egitim != "dokusuz", duz], 0.9),
    )
    # ornegi az oldugu icin elenen sinif tahmin edilmez; yoksa taban haksiz yere duser
    bozuk = (x[:, net] < en) & ("goruntu_bozuk" in siniflar)
    dokusuz = (x[:, duz] > ed) & ("dokusuz" in siniflar)
    return np.where(bozuk, "goruntu_bozuk", np.where(dokusuz, "dokusuz", "harita_degismis"))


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


def ayrim_auc(y, puan, grup):
    """Yalniz iki dogal nedenin karelerinde AUC ve grup bootstrap araligi; puan P(degismis) payidir."""
    m = np.isin(y, AYRILMAYAN)
    e, p, g = y[m] == AYRILMAYAN[0], puan[m], grup[m]
    rng, ad = np.random.default_rng(0), np.unique(g)
    yer, ornek = {k: np.flatnonzero(g == k) for k in ad}, []
    for _ in range(TEKRAR):
        i = np.concatenate([yer[k] for k in rng.choice(ad, len(ad))])
        if 0 < e[i].sum() < len(i):
            ornek.append(roc_auc_score(e[i], p[i]))
    alt, ust = np.quantile(ornek, [0.025, 0.975])
    return {"deger": round(float(roc_auc_score(e, p)), 4), "alt": round(float(alt), 4), "ust": round(float(ust), 4)}


def birlestir_etiket(y: np.ndarray) -> np.ndarray:
    """Ayrilamayan nedenleri tek birlesik sinifa toplar."""
    return np.where(np.isin(y, AYRILMAYAN), BIRLESIK, y)


def birlesik_tahmin(olasilik: np.ndarray, siniflar) -> np.ndarray:
    """Ayrilamayan siniflarin olasiliklarini toplayip en buyuk olasilikli sinifi secer."""
    sutun = {BIRLESIK: np.zeros(len(olasilik))}
    for j, s in enumerate(siniflar):
        if s in AYRILMAYAN:
            sutun[BIRLESIK] = sutun[BIRLESIK] + olasilik[:, j]
        else:
            sutun[s] = olasilik[:, j]
    adlar = list(sutun)
    mat = np.column_stack([sutun[a] for a in adlar])
    return np.array(adlar, dtype=object)[mat.argmax(axis=1)]


def olcum_ozeti(y, tahmin, elle, sik, grup, siniflar) -> tuple[dict, bool]:
    """Makro F1, grup bootstrap araliklari ve iki tabani gecme kosulu."""
    puan = {
        ad: float(f1_score(y, t.astype(str), labels=siniflar, average="macro", zero_division=0))
        for ad, t in (("model", tahmin), ("elle_kural", elle), ("en_sik", sik))
    }
    fark = {}
    for ad, t in (("elle_kural", elle), ("en_sik", sik)):
        ar, f = f1_araligi(y, tahmin.astype(str), t.astype(str), grup, siniflar)
        fark[ad] = np.round(f, 4).tolist()
    gecti = all(puan["model"] > puan[ad] and f[0] > 0 for ad, f in fark.items())
    ozet = {
        "f1": {k: round(v, 4) for k, v in puan.items()},
        "f1_aralik": np.round(ar, 4).tolist(),
        "fark_aralik": fark,
    }
    return ozet, gecti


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
    y_b = birlestir_etiket(y)
    b_siniflar = ([BIRLESIK] if any(s in AYRILMAYAN for s in siniflar) else []) + [
        s for s in siniflar if s not in AYRILMAYAN
    ]
    tahmin, tahmin_b, elle, sik, sik_b = (np.empty(len(y), dtype=object) for _ in range(5))
    pay = np.full(len(y), 0.5)
    for g in np.unique(grup):
        i, d = grup == g, grup != g
        o, model = uydur(x[d], y[d], grup[d])
        xi = o.transform(x[i])
        ol = model.predict_proba(xi)
        tahmin[i] = model.predict(xi)
        tahmin_b[i] = birlesik_tahmin(ol, model.classes_)
        olas = dict(zip(model.classes_, ol.T, strict=True))
        hd, ye = (olas.get(a, np.full(i.sum(), 1e-9)) for a in AYRILMAYAN)
        pay[i] = hd / (hd + ye)
        elle[i] = kural(x[d], y[d], x[i], siniflar)
        sik[i] = Counter(y[d].tolist()).most_common(1)[0][0]
        sik_b[i] = Counter(y_b[d].tolist()).most_common(1)[0][0]
    elle_b = birlestir_etiket(elle)
    # Iki tabanin ikisi de ayri ayri gecilmeli (ADR 0005)
    ozet_3, kullanilir_3 = olcum_ozeti(y, tahmin, elle, sik, grup, siniflar)
    ozet_b, kullanilir_b = olcum_ozeti(y_b, tahmin_b, elle_b, sik_b, grup, b_siniflar)
    degisen, auc = sayi["harita_degismis"], ayrim_auc(y, pay, grup)
    birlesik_mi = not auc["alt"] > 0.5
    kullanilir = kullanilir_3 and (kullanilir_b if birlesik_mi else True)
    sonuc = {
        "bolge": bolge, "grup": len(set(grup)), "kare": toplam, "ornek": dict(sayi), "siniflar": siniflar,
        "etiket_denetimi": {"degismis_orani": round(degisen / toplam, 4), "ters_oran": round(ters / toplam, 4)},
        **ozet_3, "model_kullanilir": kullanilir,
        "degisim_ayrimi_auc": auc, "nedenler_birlesik": birlesik_mi,
        "birlesik": {"siniflar": b_siniflar, **ozet_b},
        "karisiklik": {"satir": "etiket", "sutun": "tahmin",
                       "tablo": confusion_matrix(y, tahmin.astype(str), labels=siniflar).tolist()},
    }  # fmt: skip
    yol = KOK / "results/faz4_neden.json"
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    o, model = uydur(x, y, grup)
    paket = {"siniflar": model.classes_.tolist(), "girdi": GIRDI, "ort": o.mean_.tolist(),
             "olcek": o.scale_.tolist(), "katsayi": model.coef_.tolist(), "sabit": model.intercept_.tolist(),
             "kullanilir": sonuc["model_kullanilir"], "birlestir": sonuc["nedenler_birlesik"]}  # fmt: skip
    yol = KOK / "veri/sonuc/guven/neden.json"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(paket), encoding="utf8")
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
