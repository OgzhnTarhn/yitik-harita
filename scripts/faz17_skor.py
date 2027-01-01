"""Ucus karelerinin yerlesim skor haritalarini bir kez hesaplar; filtre denemeleri bunun ustunde kosar.

python scripts/faz17_skor.py benzetim [--ek _yeni] [--ucus 1] [--dilim 0/2] | gercek --kume kesif|olcum [--dilim 0/2]
Cikti: veri/sonuc/skor/<benzetim<ek>|kesif|olcum>/<ucus>__<tur>__<harita>.npz
"""

import argparse
import time

import numpy as np

import faz19_gercek_drone as gercek_veri
from gercek_drone import ucuslar
from goruntu_hareket import olculen_artimlar
from guven_ortak import KOK, oku
from tek_kare import KAMERA, VERI, dizin_al, kare_yap
from yitik import aday, izgara, yerlesim
from yitik.genis_gorus import GenisParca
from yitik.kamera import Kamera

CIKTI = KOK / "veri/sonuc/skor"
TURLAR = ("parca4",)
YIGIN = 32


def skorla(dizin: yerlesim.YerlesimDizini, parcalar: list[np.ndarray]) -> np.ndarray:
    """Her parcanin butun haritadaki skoru: float16 [kare, satir, sutun]; aranamayan yer -inf."""
    h, cikti = dizin.hucreler, []
    hesap = yerlesim.SkorHesabi(h)
    for i in range(0, len(parcalar), YIGIN):
        for q in dizin.tanimlayici.tanimla(parcalar[i : i + YIGIN]):
            cikti.append(hesap(q, np.any(q != 0, -1))[0].astype(np.float16))
    return np.stack(cikti)


def parcala(kareler: list[dict], kare_al, artimlar: list, kamera: Kamera, tur: str) -> list[np.ndarray]:
    """Kareleri kuzeye cevrilmis 130 m'lik arama parcasina donusturur; parca4: son dort kare yan yana."""
    g, liste = None if tur == "tek" else GenisParca(0.6, int(tur.removeprefix("parca"))), []
    for t, artim in zip(kareler, artimlar, strict=True):
        aci = (t[f"olc_{a}"] for a in ("yaw", "pitch", "roll", "h"))
        p = aday.kuzeye_cevir(kare_al(t), kamera, *aci, 0.6, 130.0)[0]
        liste.append(g.ekle(p, artim) if g else p)
    return liste


def yaz(hedef, dizin, skor, bas) -> None:
    h = dizin.hucreler
    hedef.parent.mkdir(parents=True, exist_ok=True)
    np.savez(hedef, skor=skor, yer=np.array([h.x0, h.y0, h.hucre_m]))
    print(hedef.stem, skor.shape, round(time.time() - bas), "sn", flush=True)


def benzetim(ek: str, dilim: str, ucus: int, turlar: list[str], veri=VERI) -> None:
    i, n = map(int, dilim.split("/"))
    d = aday.DinoTanimlayici()
    kayitlar = [b for b in oku("ucus", "temiz", "aliked-lightglue" + ek) if b["kareler"] and "eski" in b["sonuclar"]]
    for b in kayitlar[i::n]:
        ad, isler = b["bolge"], []
        for u in sorted({t["ucus"] for t in b["kareler"]})[:ucus]:
            isler += [(u, t) for t in turlar if not (CIKTI / f"benzetim{ek}/{ad}-{u}__{t}__eski.npz").exists()]
        if not isler:
            continue
        drone = izgara.oku(veri / ad / "drone.tif")
        dizin = dizin_al(veri / ad, "eski", izgara.oku(veri / ad / "harita_eski.tif"), d, "yerlesim")
        artim = olculen_artimlar(ad, b["kareler"], ek)
        for u, tur in isler:
            bas, sira = time.time(), [j for j, t in enumerate(b["kareler"]) if t["ucus"] == u]
            parca = parcala([b["kareler"][j] for j in sira], lambda t, dr=drone: kare_yap(t, dr, "temiz")[0],
                            [artim[j] for j in sira], KAMERA, tur)  # fmt: skip
            yaz(CIKTI / f"benzetim{ek}/{ad}-{u}__{tur}__eski.npz", dizin, skorla(dizin, parca), bas)


def gercek(kume: str, dilim: str, haritalar: list[str]) -> None:
    i, n = map(int, dilim.split("/"))
    d = aday.DinoTanimlayici()
    adlar = [ad for ad in gercek_veri.inen_ucuslar() if (ad in gercek_veri.KESIF) == (kume == "kesif")]
    for ad in adlar[i::n]:
        u = ucuslar()[ad]
        kareler = gercek_veri.olculenler(ad, u)
        artim = gercek_veri.hareket_girdisi(ad, kareler, saglam=True)["olculen"]
        kam = gercek_veri.kamera(gercek_veri.kare_oku(u[0]), kareler[0]["odak_px"])
        parca = {}
        for harita_adi in haritalar:
            eksik = [t for t in TURLAR if not (CIKTI / f"{kume}/{ad}__{t}__{harita_adi}.npz").exists()]
            if not eksik:
                continue
            r = gercek_veri.harita_oku(harita_adi, u)
            dizin = yerlesim.YerlesimDizini(r, d)
            for tur in eksik:
                bas = time.time()
                if tur not in parca:
                    parca[tur] = parcala(kareler, lambda t: gercek_veri.kare_oku({"ad": t["dosya"]}),
                                         artim, kam, tur)  # fmt: skip
                yaz(CIKTI / f"{kume}/{ad}__{tur}__{harita_adi}.npz", dizin, skorla(dizin, parca[tur]), bas)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("is_", choices=("benzetim", "gercek"))
    a.add_argument("--ek", default="")
    a.add_argument("--kume", choices=("kesif", "olcum"), default="kesif")
    a.add_argument("--harita", default="once_2017,once_2015")
    a.add_argument("--ucus", type=int, default=1, help="yer basina ucus sayisi")
    a.add_argument("--tur", default="parca4", help="yalniz benzetim")
    a.add_argument("--dilim", default="0/1")
    a = a.parse_args()
    benzetim(a.ek, a.dilim, a.ucus, a.tur.split(",")) if a.is_ == "benzetim" else gercek(
        a.kume, a.dilim, a.harita.split(",")
    )
