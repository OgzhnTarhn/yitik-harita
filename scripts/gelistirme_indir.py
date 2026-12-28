"""Gelistirme bolgelerinin drone mozaigini (0,1 m) ve butun Maxar tarihlerini (dogal cozunurluk) indirir.

Bolge listesi configs/gelistirme_bolgeleri.json; Turkiye bolgeleri bu listede olamaz. Yarida kalirsa surer.
"""

import csv
import glob
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).parent))
from cog_pencere import pencere_indir  # noqa: E402

KOK = Path(__file__).resolve().parents[1]
HEDEF = KOK / "veri/gelistirme"
PAY_M = 500.0


def genis_kutu(b, pay=PAY_M):
    dy = pay / 111320
    dx = dy / math.cos(math.radians((b[1] + b[3]) / 2))
    return [b[0] - dx, b[1] - dy, b[2] + dx, b[3] + dy]


def katalog():
    kayit = []
    for yol in glob.glob(str(KOK / "veri/maxar-katalog/datasets/*.tsv")):
        olay = Path(yol).stem
        if "turkey" in olay.lower():
            continue
        with open(yol, encoding="utf8") as f:
            for s in csv.DictReader(f, delimiter="\t"):
                epsg = int(float((s.get("proj:epsg") or s.get("proj:code")).split(":")[-1]))
                b = list(map(float, s["proj:bbox"].split(",")))
                kayit.append((olay, epsg, b, s))
    return kayit


def isler(bolgeler, kat):
    liste = []
    zonlar = {epsg for _, epsg, _, _ in kat}
    for r in bolgeler:
        k = genis_kutu(r["kutu"])
        liste.append(
            (r["drone_url"], HEDEF / r["ad"] / "ham" / "drone.tif", 0.105, r["kutu"] if r.get("drone_kirp") else None)
        )
        utm = {}
        for epsg in zonlar:
            if abs((k[0] + k[2]) / 2 - ((epsg % 100) * 6 - 183)) < 4 and (epsg // 100 == 326) == (k[1] > 0):
                t = Transformer.from_crs(4326, epsg, always_xy=True)
                utm[epsg] = (*t.transform(k[0], k[1]), *t.transform(k[2], k[3]))
        for _, epsg, b, s in kat:
            if epsg not in utm:
                continue
            x0, y0, x1, y1 = utm[epsg]
            if min(x1, b[2]) - max(x0, b[0]) < 20 or min(y1, b[3]) - max(y0, b[1]) < 20:
                continue
            if s["datetime"][:10] > r["drone_tarihi"] or float(s["tile:clouds_percent"] or 0) > 40:
                continue
            ad = f"harita_{s['datetime'][:10]}_{s['catalog_id']}_{s['quadkey']}.tif"
            liste.append((s["visual"], HEDEF / r["ad"] / "ham" / ad, 0.36, k))
    return liste


def calistir(i):
    url, yol, gsd, kutu = i
    try:
        var = yol.exists()
        pencere_indir(url, yol, gsd, kutu, is_parcacigi=6)
        return f"{'VAR' if var else 'TAMAM'} {yol.parent.parent.name}/{yol.name} {yol.stat().st_size / 1e6:.1f}MB"
    except Exception as e:  # tek dosya butun indirmeyi durdurmasin
        return f"HATA {yol.parent.parent.name}/{yol.name} {e!r}"[:300]


if __name__ == "__main__":
    bolgeler = json.loads((KOK / "configs/gelistirme_bolgeleri.json").read_text(encoding="utf8"))
    if len(sys.argv) > 1 and sys.argv[1] != "--liste":
        bolgeler = [b for b in bolgeler if b["ad"] in sys.argv[1:]]
    L = isler(bolgeler, katalog())
    if "--liste" in sys.argv:
        for x in L:
            print(x[1].parent.parent.name, x[1].name)
        sys.exit()
    with ThreadPoolExecutor(4) as h:
        for s in h.map(calistir, L):
            print(s, flush=True)
