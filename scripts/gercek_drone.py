"""Kasirgadan uc gun sonra cekilmis gercek drone kareleri (RescueNet, CC0), kasirgadan onceki haritada -> ADR 0022

python scripts/gercek_drone.py kunye | harita | indir --kume kesif|olcum
"""

import argparse
import io
import json
import math
import re
import struct
import threading
import time
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from PIL import Image
from pyproj import Transformer

from bolge_hazirla import HARITA_GSD
from cog_pencere import pencere_indir
from guven_ortak import KOK
from yitik import izgara, resim

KLASOR = KOK / "veri/rescuenet"
EPSG = 32616
KAYNAK = {"train": 40581458, "val": 40582916, "test": 40583084}  # figshare dosya numaralari
KUTU = (-85.4365, 29.9235, -85.3805, 29.9665)  # Mexico Beach, Florida; karelerin cevresinde en az 600 m
PC = "https://planetarycomputer.microsoft.com/api"  # NAIP: kayit ve gecici okuma jetonu
NOAA = "https://noaa-eri-pds.s3.amazonaws.com/2018_Hurricane_Michael/20181011a_RGB/20181011aC{}n.tif"
NCMP = "https://coastalimagery.blob.core.windows.net/digitalcoast/FL_Panhandle_2015_6222/2015_NCMP_FL_16RFU{}_RGB.tif"
HARITALAR = {
    "once_2017": ["fl_m_2908505_ne_16_1_20171024_20180123", "fl_m_2908505_se_16_1_20171110_20180123",
                  "fl_m_2908505_nw_16_1_20171024_20180123"],
    "once_2015": [NCMP.format(k) for k in ("5012", "5013", "5014", "5015", "5112", "5113", "5114", "5115", "5212",
                                           "5213", "5214")],
    "sonra_2018": [NOAA.format(k) for k in ("0852400w295530", "0852400w295700", "0852400w295830", "0852530w295530",
                                            "0852530w295700", "0852530w295830", "0852700w295530", "0852700w295700",
                                            "0852700w295830")],
}  # fmt: skip
EN_AZ_UCUS, AYRI_S, AYRI_M = 150, 25.0, 70.0  # ucus: ayni aracin ard arda kareleri; arada bundan buyuk bosluk yok
KESIF = ("1013_134316", "1013_164226")  # bati ve orta; ayar yalniz bu iki ucusta secilir
KARE_GENISLIK = 1280  # sistemin kamerasi 640 piksel; iki kati saklanir, asli saklanmaz


class UzakDosya(io.RawIOBase):
    """Uzaktaki dosyayi istenen araliklarla okur; 18 GB'lik zip inmeden icindekiler okunabilir."""

    def __init__(self, url: str):
        self.url, self.adres, self.zaman, self.kilit, self.yer, self.son = url, None, 0.0, threading.Lock(), 0, (0, b"")
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"}), timeout=60) as r:
            self.boy = int(r.headers["Content-Range"].split("/")[1])

    def aralik(self, bas: int, son: int) -> bytes:
        """[bas, son) baytlari; imzali adres birkac saniye gecerli oldugu icin yenilenir."""
        for deneme in range(6):
            try:
                with self.kilit:
                    if time.time() - self.zaman > 8:
                        istek = urllib.request.Request(self.url, headers={"Range": "bytes=0-0"})
                        with urllib.request.urlopen(istek, timeout=60) as r:
                            self.adres, self.zaman = r.url, time.time()
                    adres = self.adres
                istek = urllib.request.Request(adres, headers={"Range": f"bytes={bas}-{son - 1}"})
                with urllib.request.urlopen(istek, timeout=120) as r:
                    return r.read()
            except OSError:
                if deneme == 5:
                    raise
                self.zaman = 0.0
                time.sleep(1 + 2 * deneme)
        raise AssertionError

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.yer

    def seek(self, fark: int, nereden: int = 0) -> int:
        self.yer = (0, self.yer, self.boy)[nereden] + fark
        return self.yer

    def read(self, n: int = -1) -> bytes:
        n = self.boy - self.yer if n < 0 else min(n, self.boy - self.yer)
        if n <= 0:
            return b""
        bas, veri = self.son
        if not (bas <= self.yer and self.yer + n <= bas + len(veri)):
            bas, veri = self.yer, self.aralik(self.yer, min(self.boy, self.yer + max(n, 1 << 20)))
            self.son = (bas, veri)
        cikti = veri[self.yer - bas : self.yer - bas + n]
        self.yer += n
        return cikti


def icerik(ham: bytes, sikisma: int) -> bytes:
    """Zip icindeki dosyanin (belki yarim) verisini acar."""
    ad, ek = struct.unpack("<HH", ham[26:30])
    govde = ham[30 + ad + ek :]
    return zlib.decompressobj(-15).decompress(govde) if sikisma == 8 else govde


def kunye_coz(b: bytes) -> dict:
    """JPEG basligindan konum, yon, yukseklik ve zaman."""
    x = {k.decode(): float(v) for k, v in re.findall(rb'drone-dji:(\w+)="([+-]?[\d.]+)"', b)}
    exif = Image.open(io.BytesIO(b)).getexif()
    g = exif.get_ifd(0x8825)
    enlem, boylam = (float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600 for v in (g[2], g[4]))
    return {
        "enlem": enlem if g[1] == "N" else -enlem,
        "boylam": boylam if g[3] == "E" else -boylam,
        "zaman": exif.get_ifd(0x8769)[36867],
        "model": str(exif[272]).strip("\0"),
        "dosya": str(exif.get(270)),
        "h": x["RelativeAltitude"],
        "yaw": x["GimbalYawDegree"],
        "egim": x["GimbalPitchDegree"],
        "ucus_yaw": x["FlightYawDegree"],
        "odak": x.get("CalibratedFocalLength"),
    }


def kunye() -> None:
    """Butun karelerin yalniz ilk 75 KB'ini indirir -> kunye.json"""
    liste, cevir = [], Transformer.from_crs(4326, EPSG, always_xy=True)
    for kume, no in KAYNAK.items():
        u = UzakDosya(f"https://ndownloader.figshare.com/files/{no}")
        kareler = [i for i in zipfile.ZipFile(u).infolist() if i.filename.lower().endswith(".jpg")]

        def al(i, u=u, kume=kume):
            k = kunye_coz(icerik(u.aralik(i.header_offset, i.header_offset + 75000), i.compress_type))
            e, n = cevir.transform(k["boylam"], k["enlem"])
            return {"ad": i.filename.rsplit("/", 1)[1][:-4], "kume": kume, "e": e, "n": n, **k,
                    "bas": i.header_offset, "boy": i.compress_size, "sikisma": i.compress_type}  # fmt: skip

        with ThreadPoolExecutor(8) as h:
            liste += list(h.map(al, kareler))
        print(kume, len(kareler), flush=True)
    liste.sort(key=lambda k: (k["zaman"], k["ad"]))
    KLASOR.mkdir(parents=True, exist_ok=True)
    (KLASOR / "kunye.json").write_text(json.dumps(liste), encoding="utf8")


def al_json(adres: str) -> dict:
    with urllib.request.urlopen(adres, timeout=60) as r:
        return json.load(r)


def jeton() -> str:
    return al_json(f"{PC}/sas/v1/token/naip")["token"]


def harita(yalniz: str | None) -> None:
    """Uc tarihin haritalarini ayni izgaraya koyar -> <ad>.tif"""
    cevir = Transformer.from_crs(4326, EPSG, always_xy=True)
    x0, y0, x1, y1 = (*cevir.transform(*KUTU[:2]), *cevir.transform(*KUTU[2:]))
    for ad, adresler in HARITALAR.items():
        if yalniz not in (None, ad) or (KLASOR / f"{ad}.tif").exists():
            continue
        parcalar = []
        for i, a in enumerate(adresler):
            if ad == "once_2017":
                a = f"{al_json(f'{PC}/stac/v1/collections/naip/items/{a}')['assets']['image']['href']}?{jeton()}"
            try:
                parcalar.append(pencere_indir(a, KLASOR / f"ham/{ad}_{i}.tif", HARITA_GSD, KUTU))
            except ValueError:
                continue  # pafta kutunun disinda
        r = izgara.oku_ortak(parcalar, EPSG, (x0, y0, x1, y1), HARITA_GSD)
        izgara.yaz(KLASOR / f"{ad}.tif", r)
        print(ad, r.rgb.shape, "dolu", round(float(r.maske.mean()), 3), flush=True)


def oku_kunye() -> list[dict]:
    return json.loads((KLASOR / "kunye.json").read_text(encoding="utf8"))


def ucuslar() -> dict[str, list[dict]]:
    """En az 150 karelik kesintisiz ucuslar; iki arac ayni anda uctugu icin kareler yere ve zamana gore ayrilir."""
    izler: list[list[dict]] = []
    for k in oku_kunye():
        k["t"] = time.mktime(time.strptime(k["zaman"], "%Y:%m:%d %H:%M:%S"))
        aday = []
        for i, u in enumerate(izler):
            uzak = math.hypot(k["e"] - u[-1]["e"], k["n"] - u[-1]["n"])
            if u[-1]["model"] == k["model"] and k["t"] - u[-1]["t"] <= AYRI_S and uzak <= AYRI_M:
                aday.append((uzak, i))
        if aday:
            izler[min(aday)[1]].append(k)
        else:
            izler.append([k])
    return {u[0]["zaman"][5:].replace(":", "").replace(" ", "_"): u for u in izler if len(u) >= EN_AZ_UCUS}


def indir(kareler: list[dict]) -> None:
    """Istenen kareleri indirir, sistemin iki kati boyuta kucultup saklar; var olani yeniden indirmez."""
    (KLASOR / "kare").mkdir(parents=True, exist_ok=True)
    for kume, no in KAYNAK.items():
        eksik = [k for k in kareler if k["kume"] == kume and not (KLASOR / f"kare/{k['ad']}.jpg").exists()]
        if not eksik:
            continue
        u = UzakDosya(f"https://ndownloader.figshare.com/files/{no}")

        def al(k, u=u):
            b = icerik(u.aralik(k["bas"], k["bas"] + k["boy"] + 2000), k["sikisma"])
            g = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
            g = cv2.resize(
                g, (KARE_GENISLIK, round(g.shape[0] * KARE_GENISLIK / g.shape[1])), interpolation=cv2.INTER_AREA
            )
            resim.yaz(KLASOR / f"kare/{k['ad']}.jpg", g)

        with ThreadPoolExecutor(6) as h:
            list(h.map(al, eksik))
        print(kume, len(eksik), "kare,", round(sum(k["boy"] for k in eksik) / 1e9, 2), "GB", flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("kunye", "harita", "indir"))
    a.add_argument("--kume", choices=("kesif", "olcum"), default="kesif")
    a.add_argument("--yalniz", choices=tuple(HARITALAR))
    a = a.parse_args()
    if a.is_ == "kunye":
        kunye()
    elif a.is_ == "harita":
        harita(a.yalniz)
    else:
        indir([k for ad, u in ucuslar().items() if (ad in KESIF) == (a.kume == "kesif") for k in u])
