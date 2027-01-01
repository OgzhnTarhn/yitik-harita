"""Hic kullanilmamis bolgeleri tek komutla ekler ve sonucu yazar -> results/faz23_yeni_bolge.json (ADR 0019)

Kullanim: sec | indir | kos [--yalniz AD ...] | veri | ac | ozet     Veri veri/yeni/<ad>
"""

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

import afet_yas

KOK = Path(__file__).resolve().parents[1]
VERI, AYAR = KOK / "veri/yeni", KOK / "configs/yeni_bolgeler.json"
SONUC = KOK / "results/faz23_yeni_bolge.json"
PENCERE_M, UZAKLIK_M = 1600.0, 3000.0
KAPI_ACILAN, KAPI_DK = 4, 10.0
ADLAR = {
    "6706aa2b445f5200014795cb": "us-kentucky",
    "683a58c15ab2e34b53d832d9": "us-atlanta",
    "69318d34116d8738ba602953": "jm-dream",
    "69bbe26257bbd74f1e814a02": "ht-canan",
    "6a0abb170bff77371e5bde3e": "ph-marikina",
    "6a1ede935c44cc297d95a9a8": "jm-aa31",
    "6ae9fcc688ca8f95682d46bb": "np-suryabinayak-1",
    "6aee23f466f7753dff6a519c": "np-suryabinayak-10",
}
DISARIDA = {"69bbe47357bbd74f1e8159f0": "goruntu degil, yukseklik modeli"}


def oku(yol: Path):
    return json.loads(yol.read_text(encoding="utf8"))


def sec() -> None:
    """Katalog bilgisinden secer; goruntulere bakmaz."""
    mozaikler = {r["_id"]: r for y in sorted((KOK / "veri").glob("oam_uav_*.json")) for r in oku(y)["results"]}
    kullanilan = [
        ((k[0] + k[2]) / 2, (k[1] + k[3]) / 2)
        for k in (b["kutu"] for b in oku(KOK / "configs/gelistirme_bolgeleri.json"))
    ]
    kullanilan += [p["merkez"][::-1] for p in afet_yas.pencereler(oku(afet_yas.AYAR))]
    kullanilan, katalog = np.array(kullanilan), defaultdict(list)
    for epsg, b, s in afet_yas.katalog():
        katalog[epsg].append((b, s))
    kutular = {epsg: np.array([b for b, _ in v]) for epsg, v in katalog.items()}
    liste = []
    for no, r in sorted(mozaikler.items()):
        b = r["bbox"]
        x, y, gsd = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, r.get("gsd") or 9
        k = 111320 * math.cos(math.radians(y))
        en, boy = (b[2] - b[0]) * k, (b[3] - b[1]) * 111320
        if (25 < x < 45 and 35 < y < 43) or "CC-BY 4.0" not in str(r["properties"].get("license")):
            continue  # Turkiye sakli testtir
        if not 0 < gsd <= 0.3 or min(en, boy) < 300 or max(en, boy) > 6000:
            continue
        if np.hypot((kullanilan[:, 0] - x) * k, (kullanilan[:, 1] - y) * 111320).min() < UZAKLIK_M:
            continue
        gun, aday = r["acquisition_end"][:10], []
        for epsg, kb in kutular.items():
            if abs(x - ((epsg % 100) * 6 - 183)) > 4 or (epsg // 100 == 326) != (y > 0):
                continue
            e, n = Transformer.from_crs(4326, epsg, always_xy=True).transform(x, y)
            for i in np.flatnonzero((kb[:, 0] < e) & (e < kb[:, 2]) & (kb[:, 1] < n) & (n < kb[:, 3])):
                s = katalog[epsg][i][1]
                if s["datetime"][:10] < gun and float(s["tile:clouds_percent"] or 0) <= 20:
                    aday.append((s["datetime"][:10], s["catalog_id"], epsg))
        if not aday or no in DISARIDA:
            continue
        tarih, katalog_no, epsg = max(aday)
        yari = PENCERE_M / 2
        kutu = [
            max(b[0], x - yari / k),
            max(b[1], y - yari / 111320),
            min(b[2], x + yari / k),
            min(b[3], y + yari / 111320),
        ]
        pay = 600.0
        t = Transformer.from_crs(4326, epsg, always_xy=True)
        (e0, n0), (e1, n1) = t.transform(kutu[0], kutu[1]), t.transform(kutu[2], kutu[3])
        karolar = [
            s["visual"]
            for kb, s in katalog[epsg]
            if s["catalog_id"] == katalog_no and s["datetime"][:10] == tarih
            and min(e1 + pay, kb[2]) - max(e0 - pay, kb[0]) > 20 and min(n1 + pay, kb[3]) - max(n0 - pay, kb[1]) > 20
        ]  # fmt: skip
        liste.append({
            "ad": ADLAR[no], "oam_id": no, "baslik": r["title"], "saglayici": r["provider"], "lisans": "CC-BY 4.0",
            "drone_url": r["uuid"], "drone_tarihi": gun, "gsd_m": round(gsd, 3), "kutu": [round(v, 6) for v in kutu],
            "harita_tarihi": tarih, "harita_urls": sorted(karolar),
        })  # fmt: skip
    AYAR.write_text(json.dumps(liste, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    for b in liste:
        print(b["ad"], b["drone_tarihi"], b["harita_tarihi"], len(b["harita_urls"]), "karo")


def indir() -> None:
    from cog_pencere import pencere_indir

    isler = []
    for b in oku(AYAR):
        x0, y0, x1, y1 = b["kutu"]
        py = 600 / 111320
        px = py / math.cos(math.radians(y0))
        isler.append((b["drone_url"], VERI / b["ad"] / "mozaik.tif", 0.105, b["kutu"]))
        for i, u in enumerate(b["harita_urls"]):
            isler.append((u, VERI / b["ad"] / "harita" / f"{i}.tif", 0.36, [x0 - px, y0 - py, x1 + px, y1 + py]))

    def bir(i):
        try:
            return f"TAMAM {i[1].relative_to(VERI)} {pencere_indir(*i, is_parcacigi=4).stat().st_size / 1e6:.0f} MB"
        except Exception as e:  # tek dosya butun indirmeyi durdurmasin
            return f"HATA {i[1].relative_to(VERI)} {e!r}"[:300]

    with ThreadPoolExecutor(3) as h:
        for s in h.map(bir, isler):
            print(s, flush=True)


def kos(yalniz: list[str] | None) -> None:
    """Her bolgede komutu kullanicinin yazacagi gibi calistirir; bitmis bolgeyi yeniden olcmez."""
    for b in oku(AYAR):
        k = VERI / b["ad"]
        if (k / "sonuc.json").exists() or (yalniz and b["ad"] not in yalniz):
            continue
        bas = time.time()
        r = subprocess.run(
            [sys.executable, "scripts/bolge_ekle.py", str(k / "harita"), str(k / "mozaik.tif"), str(k / "paket"),
             "--ad", b["baslik"], "--harita-tarihi", b["harita_tarihi"], "--mozaik-tarihi", b["drone_tarihi"],
             "--atif", f"Drone: {b['saglayici']}, OpenAerialMap, CC BY 4.0",
             "--atif", "Harita: Maxar Open Data, CC BY-NC 4.0"],
            cwd=KOK, capture_output=True, text=True, encoding="utf8",
        )  # fmt: skip
        s = {"ad": b["ad"], "kod": r.returncode, "sure_s": round(time.time() - bas), "cikti": r.stdout.splitlines()}
        s["hata"] = r.stderr.strip().splitlines()[-1:] if r.returncode else []
        (k / "sonuc.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf8")
        print(b["ad"], r.returncode, s["sure_s"], "sn", *(s["hata"] or s["cikti"][-2:]), sep=" | ", flush=True)


def ac(yalniz: list[str] | None) -> None:
    """Acilan her paketi demo sunucusunda acar: sayfa, harita, onarim listesi ve onaylanan onarimin haritasi."""
    import demo_sunucu
    import motor_harita
    from yitik import izgara

    for b in oku(AYAR):
        k, paket, bas = VERI / b["ad"], VERI / b["ad"] / "paket", time.time()
        if (yalniz and b["ad"] not in yalniz) or oku(k / "sonuc.json")["kod"]:
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as gecici:
            ortak = Path(gecici)
            shutil.copytree(paket / "motor/eski", ortak / "eski")
            motor_harita.goruntu_yaz(izgara.oku(paket / "taban.tif"), ortak / "eski")
            sunucu = demo_sunucu.sunucu_kur(
                paket,
                KOK / "arayuz/out",
                "http://127.0.0.1:9",
                ortak,
                KOK / "veri/onnx",
                port=0,
                motor_saglik=lambda: False,
            )
            threading.Thread(target=sunucu.serve_forever, daemon=True).start()
            kok = f"http://127.0.0.1:{sunucu.server_address[1]}"

            def iste(yol: str, govde: dict | None = None, kok: str = kok) -> bytes:
                veri = None if govde is None else json.dumps(govde).encode()
                i = urllib.request.Request(kok + yol, veri, {"Content-Type": "application/json"})
                with urllib.request.urlopen(i, timeout=120) as y:
                    return y.read()

            p = json.loads(iste("/veri/paket.json"))
            for o in json.loads(iste("/api/onarimlar")):
                iste(f"/api/onarimlar/{o['id']}", {"durum": "onaylandi"})
            onayli = sum(o["durum"] == "onaylandi" for o in json.loads(iste("/api/onarimlar")))
            harita = sunucu.onarimlar.hazirla()
            boy = [len(iste(yol)) for yol in ["/", *(h["goruntu"] for h in p["haritalar"].values())]]
            tamam = min(boy) > 1000 and onayli == len(p["onarimlar"]) and (harita / "harita.png").exists()
            s = {"acildi": tamam, "onaylanan": onayli, "sure_s": round(time.time() - bas)}
            (k / "ac.json").write_text(json.dumps(s), encoding="utf8")
            print(b["ad"], s, flush=True)
            sunucu.ucus.kapat()
            sunucu.shutdown()
            sunucu.server_close()


def veri(yalniz: list[str] | None) -> None:
    """Acilan bolgeleri oteki deneylerin bekledigi bicimde yazar; sonraki fazlarin gorulmemis yerleri."""
    import bolge_ekle
    from yitik import izgara

    for b in oku(AYAR):
        k, bas = VERI / b["ad"], time.time()
        if (yalniz and b["ad"] not in yalniz) or (k / "hazirlik.json").exists() or oku(k / "sonuc.json")["kod"]:
            continue
        drone, harita, kayma = bolge_ekle.hazirla(k / "harita", k / "mozaik.tif")
        izgara.yaz(k / "drone.tif", drone)
        izgara.yaz(k / "harita_eski.tif", harita)
        h = {"bolge": b["ad"], "grup": b["ad"], "rol": "yeni", "haritalar": {"eski": kayma}}
        (k / "hazirlik.json").write_text(json.dumps(h, default=float), encoding="utf8")
        print(b["ad"], drone.rgb.shape, round(time.time() - bas), "sn", flush=True)


def ozet() -> None:
    liste = []
    for b in oku(AYAR):
        s = oku(VERI / b["ad"] / "sonuc.json")
        durdu = s["kod"] == 2 and s["hata"] and s["hata"][0].startswith("Durdu:")
        d = {
            "ad": b["ad"],
            "harita_tarihi": b["harita_tarihi"],
            "drone_tarihi": b["drone_tarihi"],
            "sure_s": s["sure_s"],
        }
        d |= {"acildi": s["kod"] == 0, "durdu": bool(durdu), "neden": s["hata"][0] if s["hata"] else None}
        if d["acildi"]:
            d["degisen_alan"] = len(oku(VERI / b["ad"] / "paket/paket.json")["onarimlar"])
            d["kare"], d["guvenilir"] = map(int, re.findall(r"(\d+) karenin (\d+) tanesi", " ".join(s["cikti"]))[0])
            d["sunucuda_acildi"] = oku(VERI / b["ad"] / "ac.json")["acildi"]
        liste.append(d)
    acilan, sure = sum(d["acildi"] for d in liste), max(d["sure_s"] for d in liste) / 60
    sonuc = {
        "bolge": len(liste), "acilan": acilan, "anlasilir_durma": sum(d["durdu"] for d in liste),
        "python_hatasi": sum(not d["acildi"] and not d["durdu"] for d in liste), "en_uzun_dk": round(sure, 1),
        "bolgeler": liste,
    }  # fmt: skip
    sonuc["gecti"] = acilan >= KAPI_ACILAN and sonuc["python_hatasi"] == 0 and sure <= KAPI_DK
    sonuc["sunucuda_acilan"] = sum(d.get("sunucuda_acildi", False) for d in liste)
    SONUC.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(sonuc, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("komut", choices=("sec", "indir", "kos", "veri", "ac", "ozet"))
    a.add_argument("--yalniz", nargs="*")
    a = a.parse_args()
    if a.komut in ("kos", "veri", "ac"):
        {"kos": kos, "veri": veri, "ac": ac}[a.komut](a.yalniz)
    else:
        {"sec": sec, "indir": indir, "ozet": ozet}[a.komut]()
