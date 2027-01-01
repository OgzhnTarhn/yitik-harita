"""ADR 0017'nin kesif kismi: eldeki drone olcumlerinde basari hangi seyle birlikte degisiyor? Iddia icin kullanilmaz.

Cikti: results/faz14_afet_yas.json icindeki "kesif" bolumu
"""

import json
from datetime import date

import cv2
import numpy as np
from scipy.stats import spearmanr

from afet_yas import SONUC, basari, mevsim_farki
from faz3_ozet import yukle
from yitik import izgara

from tek_kare import VERI  # isort: skip

ROLLER = ("eski", "cok_eski", "guncel")


def satirlar(kayitlar: list[dict]) -> list[dict]:
    """Her (bolge, harita) icin basari ve dort aciklayici."""
    liste = []
    for k in kayitlar:
        haz = json.loads((VERI / k["bolge"] / "hazirlik.json").read_text(encoding="utf8"))
        netlik = np.median([t["gorunum"]["netlik"] for t in k["kareler"]])
        for rol in ROLLER:
            if not k["sonuclar"].get(rol):
                continue
            h, x = k["haritalar"][rol], k["sonuclar"][rol]
            harita_netlik = [q["harita_gorunum"]["netlik"] for q in x if q["harita_gorunum"]]
            liste.append(
                {
                    "grup": k["grup"],
                    "rol": rol,
                    "basari": float(basari([q["hata"] for q in x]).mean()),
                    "yas_yil": (date.fromisoformat(haz["drone_tarihi"]) - date.fromisoformat(h["tarih"])).days / 365.25,
                    "degisen_alan": 1 - h["kullanilan"] / max(1, h["blok"]),
                    "mevsim_farki_gun": mevsim_farki(haz["drone_tarihi"], h["tarih"]),
                    "keskinlik_farki": abs(float(netlik - np.median(harita_netlik))) if harita_netlik else np.nan,
                }
            )
    return liste


def iliskiler(liste: list[dict], ad: str) -> dict:
    """Ayni yerin ayni roldeki bolgeleri ortalanir; sira korelasyonu yerler uzerindendir."""
    gruplar = sorted({(s["grup"], s["rol"]) for s in liste})
    ort = {
        a: np.array([np.nanmean([s[a] for s in liste if (s["grup"], s["rol"]) == g]) for g in gruplar])
        for a in ("basari", "yas_yil", "degisen_alan", "mevsim_farki_gun", "keskinlik_farki")
    }
    sonuc = {"kume": ad, "harita": len(gruplar), "yer": len({g for g, _ in gruplar})}
    for a in list(ort)[1:]:
        m = np.isfinite(ort[a])
        rho, p = spearmanr(ort[a][m], ort["basari"][m])
        sonuc[a] = {"rho": round(float(rho), 3), "p": round(float(p), 3)}
    return sonuc


def degisim_dozu(k: dict) -> tuple[np.ndarray, dict]:
    """Her karenin yerinde eski ve guncel uydu haritasinin benzerligi (drone karesi kullanilmaz)."""
    with np.load(VERI / k["bolge"] / "dizin_eski.npz") as e, np.load(VERI / k["bolge"] / "dizin_guncel.npz") as g:
        benzer = []
        for t in k["kareler"]:
            v = []
            for d in (e, g):
                v.append(d["tanimlar"][np.argmin(np.hypot(*(d["merkezler"] - [t["e"], t["n"]]).T))])
            benzer.append(float(v[0] @ v[1]))
    return np.array(benzer), {r: basari([q["hata"] for q in k["sonuclar"][r]]) for r in ("eski", "guncel")}


def jamaika(kayitlar: list[dict]) -> dict:
    sonuc = {}
    for grup in ("jm-bn40", "jm-crawford", "jm-mobay"):
        ks = [degisim_dozu(k) for k in kayitlar if k["grup"] == grup and {"eski", "guncel"} <= set(k["sonuclar"])]
        b = np.concatenate([x for x, _ in ks])
        y = {r: np.concatenate([d[r] for _, d in ks]) for r in ("eski", "guncel")}
        cok = b <= np.median(b)
        sonuc[grup] = {"kare": len(b)} | {
            ad: {r: round(float(v[m].mean()), 4) for r, v in y.items()} for ad, m in (("cok", cok), ("az", ~cok))
        }
    return sonuc


def su_orani(harita: izgara.Raster, e: float, n: float, yari=65.0) -> float:
    """Kare alaninda duz ve kahverengi (su) piksel orani."""
    r = harita.kes(e - yari, n - yari, e + yari, n + yari).rgb
    hsv = cv2.cvtColor(r, cv2.COLOR_RGB2HSV)
    gri = cv2.cvtColor(r, cv2.COLOR_RGB2GRAY).astype(np.float32)
    duz = np.sqrt(np.maximum(cv2.blur(gri**2, (9, 9)) - cv2.blur(gri, (9, 9)) ** 2, 0)) < 7
    kahve = (hsv[..., 0] >= 5) & (hsv[..., 0] <= 22) & (hsv[..., 1] >= 50)
    return float((duz & kahve).mean())


def canoas(kayitlar: list[dict]) -> dict:
    su, y = [], {"eski": [], "guncel": []}
    for k in kayitlar:
        if k["grup"] != "br-canoas" or not {"eski", "guncel"} <= set(k["sonuclar"]):
            continue
        harita = izgara.oku(VERI / k["bolge"] / "harita_guncel.tif")
        su += [su_orani(harita, t["e"], t["n"]) for t in k["kareler"]]
        for r in y:
            y[r] += basari([q["hata"] for q in k["sonuclar"][r]]).tolist()
    su = np.array(su)
    sonuc = {"kare": len(su), "su_sinirlari": [0.05, 0.25]}
    for ad, m in (("kuru", su < 0.05), ("az_su", (su >= 0.05) & (su < 0.25)), ("cok_su", su >= 0.25)):
        sonuc[ad] = {"kare": int(m.sum())} | {
            r: round(float(np.array(v)[m].mean()), 4) if m.any() else None for r, v in y.items()
        }
    return sonuc


def main():
    kayitlar = yukle("tek_kare", "temiz", "aliked-lightglue")
    liste = satirlar(kayitlar)
    kesif = {
        "iliskiler": [
            iliskiler(liste, "butun haritalar"),
            iliskiler([s for s in liste if s["rol"] != "guncel"], "yalniz onceki haritalar"),
        ],
        "jamaika_doz": jamaika(kayitlar),
        "canoas_su": canoas(kayitlar),
    }
    s = json.loads(SONUC.read_text(encoding="utf8")) if SONUC.exists() else {}
    SONUC.write_text(json.dumps(s | {"kesif": kesif}, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(kesif, indent=1))


if __name__ == "__main__":
    main()
