"""Kapali donguyu butun onarim ciftlerinde kosar ve ozetler -> results/faz6_kapali.json

Kullanim: python scripts/kapali_kos.py hazirla|kos|ozet [--cift ad ...] [--ek _faz9 --imaj ad --harita eski onarilmis]
Ek verilirse kosular ayri klasore, ozet results/faz6_kapali<ek>.json dosyasina yazilir.
Her cift icin sunucu bir kez acilir; guven paketi o ciftin grubu gorulmeden kurulur. Biten kosu atlanir.
"""

import argparse
import json
import subprocess
import sys
import time

import numpy as np
import requests

import motor_harita
from cift_referansi import CIFTLER
from faz4_sinir import yuvarla
from guven_ortak import AL_M, KOK, OLCEK_TURU, oku, paket_egit, tablo
from kapali_dongu import VERI
from yitik import aday, izgara
from yitik.istatistik import grup_bootstrap
from yitik.onarim import OnarimKatmani

ONARIM, KAPALI = KOK / "veri/sonuc/onarim", KOK / "veri/sonuc/kapali"
HARITALAR = ("eski", "onarilmis", "odometri")
IMAJ, KAP, PORT = "yitik-motor-gpu", "yitik-kapali", 8090


def hazir_ciftler() -> list[str]:
    return [c for c in CIFTLER if (ONARIM / c / "onar.json").exists()]


def hazirla(ciftler: list[str]) -> None:
    """Eski ve onarilmis haritayi, tanimlayicilariyla birlikte motorun bicimine cevirir."""
    d = t = None
    for c in ciftler:
        kok = KAPALI / "harita" / c
        if (kok / "guven.json").exists():
            continue
        d = d or aday.DinoTanimlayici()
        t = t or tablo(oku("tek_kare", "temiz", "aliked-lightglue"))
        bolge = VERI / CIFTLER[c][0]
        taban = izgara.oku(bolge / "harita_eski.tif")
        motor_harita.donustur(bolge / "harita_eski.tif", bolge / "dizin_eski.npz", kok / "eski")
        birlesik = OnarimKatmani.yukle(ONARIM / c / "katman", taban).birlesik()
        izgara.yaz(kok / "onarilmis.tif", birlesik)
        aday.HaritaDizini(birlesik, d).kaydet(kok / "onarilmis.npz")
        motor_harita.donustur(kok / "onarilmis.tif", kok / "onarilmis.npz", kok / "onarilmis")
        grup = json.loads((ONARIM / c / "onar.json").read_text(encoding="utf8"))["grup"]
        paket = paket_egit(t, grup, OLCEK_TURU).sozluk()
        (kok / "guven.json").write_text(json.dumps(paket, indent=2) + "\n", encoding="utf8")
        print("hazir", c, flush=True)


def sunucu_ac(cift: str, imaj: str = IMAJ) -> None:
    subprocess.run(
        ["docker", "run", "--rm", "-d", "--gpus", "all", "--name", KAP, "-p", f"127.0.0.1:{PORT}:8090",
         "-v", f"{(KAPALI / 'harita' / cift).as_posix()}:/h:ro", "-v", f"{(KOK / 'veri/onnx').as_posix()}:/m:ro",
         imaj, "--harita", "/h/eski", "--modeller", "/m", "--guven", "/h/guven.json",
         "--adres", "0.0.0.0", "--port", "8090"],
        check=True, capture_output=True,
    )  # fmt: skip
    for _ in range(90):
        try:
            if requests.get(f"http://127.0.0.1:{PORT}/saglik", timeout=2).ok:
                return
        except requests.RequestException:
            if not subprocess.run(["docker", "ps", "-q", "-f", f"name={KAP}"], capture_output=True).stdout:
                break
            time.sleep(1)
    raise SystemExit(f"{cift}: sunucu acilmadi")


def biten(cift: str, harita: str, ek: str = "") -> int:
    yol = KOK / f"veri/sonuc/kapali{ek}" / cift / f"{harita}.json"
    return len(json.loads(yol.read_text(encoding="utf8"))["ucuslar"]) if yol.exists() else 0


def kos(ciftler: list[str], adet: int, deneme: int = 6, haritalar=HARITALAR, ek: str = "", imaj: str = IMAJ) -> None:
    """Motor duserse sunucu yeniden acilir; yarim kalan ucus ayni tohumla bastan kosulur, bitenler kalir."""
    for c in ciftler:
        for d in range(deneme):
            kalan = [h for h in haritalar if biten(c, h, ek) < adet]
            if not kalan:
                break
            if d:
                print(f"{c}: motor dustu, {d}. yeniden acilis", flush=True)
            sunucu_ac(c, imaj)
            try:
                for h in kalan:
                    komut = [sys.executable, "scripts/kapali_dongu.py", c, h, "--ucus", str(adet), "--ek", ek]
                    if subprocess.run(komut, cwd=KOK).returncode:
                        break
            finally:
                gunluk = subprocess.run(["docker", "logs", "--tail", "20", KAP], capture_output=True)
                (KAPALI / f"motor-{c}-{d}{ek}.log").write_bytes(gunluk.stdout + gunluk.stderr)
                subprocess.run(["docker", "rm", "-f", KAP], capture_output=True)


def ucus_ozeti(u: dict) -> dict[str, float]:
    """Varis: arac son noktaya vardigini sanmali VE gercekten en cok 25 m uzakta olmali."""
    sandi = u["durum"] == "vardi"
    uzak = u["varis_hatasi_m"] > AL_M
    return {"vardi": float(sandi and not uzak), "yanlis_vardi": float(sandi and uzak),
            "durdu": float(u["durum"] == "belirsizlikte_durdu"),
            "yol_uzakligi_m": float(np.median([a["yol_uzakligi"] for a in u["adimlar"]] or [np.nan]))}  # fmt: skip


def ozet(haritalar=HARITALAR, ek: str = "") -> dict:
    s, satirlar = {"ciftler": {}, "haritalar": {}}, []
    for c in hazir_ciftler():
        olan = [h for h in haritalar if biten(c, h, ek)]  # yarim kalan cift de sayilir, basarisiz ucus gizlenmez
        if not olan:
            continue
        grup = json.loads((ONARIM / c / "onar.json").read_text(encoding="utf8"))["grup"]
        s["ciftler"][c] = {}
        for h in olan:
            kayit = json.loads((KOK / f"veri/sonuc/kapali{ek}" / c / f"{h}.json").read_text(encoding="utf8"))
            u = [ucus_ozeti(x) for x in kayit["ucuslar"]]
            satirlar += [{"grup": grup, "harita": h, **x} for x in u]
            s["ciftler"][c][h] = {"ucus": len(u)} | {a: float(np.mean([x[a] for x in u])) for a in u[0]}
    for h in haritalar:
        r = [x for x in satirlar if x["harita"] == h]
        g = np.array([x["grup"] for x in r])
        s["haritalar"][h] = {"ucus": len(r), "grup": len(set(g))}
        for a in ("vardi", "yanlis_vardi", "durdu", "yol_uzakligi_m"):
            o, alt, ust = grup_bootstrap(np.array([x[a] for x in r]), g)
            s["haritalar"][h][a] = {"deger": o, "alt": alt, "ust": ust}
    (KOK / f"results/faz6_kapali{ek}.json").write_text(
        json.dumps(yuvarla(s), ensure_ascii=False, indent=1) + "\n", encoding="utf8"
    )
    for h, v in s["haritalar"].items():
        print(h, {a: round(b["deger"], 2) if isinstance(b, dict) else b for a, b in v.items()})
    return s


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("asama", choices=["hazirla", "kos", "ozet"])
    p.add_argument("--cift", nargs="*")
    p.add_argument("--ucus", type=int, default=5)
    p.add_argument("--harita", nargs="*", choices=HARITALAR, default=HARITALAR)
    p.add_argument("--ek", default="")
    p.add_argument("--imaj", default=IMAJ)
    a = p.parse_args()
    ciftler = a.cift or hazir_ciftler()
    if a.asama == "hazirla":
        hazirla(ciftler)
    elif a.asama == "kos":
        kos(ciftler, a.ucus, haritalar=a.harita, ek=a.ek, imaj=a.imaj)
    else:
        ozet(a.harita, a.ek)


if __name__ == "__main__":
    main()
