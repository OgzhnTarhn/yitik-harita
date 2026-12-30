"""Faz 6: C++ motorunu Docker icinde kosup Python boru hattiyla karsilastirir -> results/faz6_motor.json"""

import argparse
import json
import math
import re
import subprocess
import sys

import cv2
import numpy as np

import motor_harita
from faz4_sinir import yuvarla
from guven_ortak import AL_M, KOK, OLCEK_TURU, oku, paket_egit, tablo
from tek_kare import KAMERA, VERI, kare_yap
from yitik import izgara, resim

VARSAYILAN_BOLGELER = ("ke-chokka", "gm-ebo", "jm-crawford-a", "us-asheville-cap")
MOTOR_KLASOR = KOK / "veri/sonuc/motor"
TEKKARE_KLASOR = KOK / "veri/sonuc/tek_kare/temiz/aliked-lightglue"
ISINMA = 3


def _sonlu(v: float | None) -> bool:
    return v is not None and math.isfinite(v)


def _satir(konum: tuple[float, float] | None, pl: float | None, sure_ms: float, gercek: tuple[float, float]) -> dict:
    return {"konum": konum, "pl": pl if _sonlu(pl) else None, "sure_ms": float(sure_ms), "gercek": gercek}


def karsilastir(python: list[dict], motor: list[dict], isinma: int = ISINMA) -> dict:
    """Ayni karelerdeki Python ve C++ kararlarini saf olarak karsilastirir."""
    if len(python) != len(motor):
        raise ValueError(f"Kare sayilari esit degil: {len(python)} != {len(motor)}")
    n, farklar, pl_farklar = len(python), [], []
    biri_cevapli = kabul_ayni = basari_py = basari_mo = 0
    for p, m in zip(python, motor, strict=True):
        pk, mk = p["konum"], m["konum"]
        if pk is not None and mk is not None:
            farklar.append(math.hypot(mk[0] - pk[0], mk[1] - pk[1]))
        elif (pk is None) != (mk is None):
            biri_cevapli += 1
        if _sonlu(p["pl"]) and _sonlu(m["pl"]):
            pl_farklar.append(abs(float(m["pl"]) - float(p["pl"])))
        kabul_ayni += int((_sonlu(p["pl"]) and p["pl"] <= AL_M) == (_sonlu(m["pl"]) and m["pl"] <= AL_M))
        basari_py += int(pk is not None and math.hypot(pk[0] - p["gercek"][0], pk[1] - p["gercek"][1]) <= AL_M)
        basari_mo += int(mk is not None and math.hypot(mk[0] - m["gercek"][0], mk[1] - m["gercek"][1]) <= AL_M)
    sureler = [float(m["sure_ms"]) for m in motor[isinma:] if m.get("sure_ms") is not None]
    f = np.array(farklar, dtype=float)
    return {
        "kare": n, "ikisi_de_cevapli": len(farklar), "biri_cevapli": biri_cevapli,
        "medyan_fark_m": float(np.median(f)) if len(f) else None,
        "p95_fark_m": float(np.percentile(f, 95)) if len(f) else None,
        "fark_2m_ustu_orani": float(np.mean(f > 2.0)) if len(f) else None,
        "pl_medyan_fark_m": float(np.median(pl_farklar)) if pl_farklar else None,
        "kabul_ayni_orani": kabul_ayni / n if n else None,
        "basari_python": basari_py / n if n else None, "basari_motor": basari_mo / n if n else None,
        "sure_p50_ms": float(np.median(sureler)) if sureler else None,
        "sure_p95_ms": float(np.percentile(sureler, 95)) if sureler else None,
    }  # fmt: skip


def kapi_hesapla(oz: dict, bellek_mb: float) -> dict[str, bool]:
    """Faz 6 gecis kapisini donanim olcumlerinden hesaplar."""
    k = {
        "medyan_fark": oz["medyan_fark_m"] is not None and oz["medyan_fark_m"] <= 0.5,
        "fark_2m_ustu": oz["fark_2m_ustu_orani"] is not None and oz["fark_2m_ustu_orani"] <= 0.05,
        "sure_p95": oz["sure_p95_ms"] is not None and oz["sure_p95_ms"] <= 500.0,
        "bellek": float(bellek_mb) <= 2048.0,
    }
    return k | {"gecti": all(k.values())}


def hazirla(bolgeler: list[str], kare_sayisi: int) -> None:
    """Kare PNG'lerini, kareler.json, harita klasorunu ve guven.json'u uretir."""
    t, paketler = tablo(oku("tek_kare", "temiz", "aliked-lightglue")), {}
    kamera = {"genislik": KAMERA.genislik, "yukseklik": KAMERA.yukseklik, "yatay_fov": KAMERA.yatay_fov}
    for bolge in bolgeler:
        kayit = json.loads((TEKKARE_KLASOR / f"{bolge}.json").read_text(encoding="utf8"))
        hedef = MOTOR_KLASOR / bolge
        hedef.mkdir(parents=True, exist_ok=True)
        drone, kareler = izgara.oku(VERI / bolge / "drone.tif"), []
        for k, s in zip(kayit["kareler"][:kare_sayisi], kayit["sonuclar"]["eski"][:kare_sayisi], strict=True):
            goruntu, _ = kare_yap(k, drone, "temiz")
            dosya = f"kare_{k['no']:03d}.png"
            resim.yaz(hedef / dosya, cv2.cvtColor(goruntu, cv2.COLOR_RGB2BGR))
            g = s["gercek"]
            kareler.append({
                "dosya": dosya, "yaw": float(k["olc_yaw"]), "pitch": float(k["olc_pitch"]),
                "roll": float(k["olc_roll"]), "h": float(k["olc_h"]),
                "on_e": float(g[0] + k["on_de"]), "on_n": float(g[1] + k["on_dn"]),
            })  # fmt: skip
        del drone
        girdi = json.dumps({"kamera": kamera, "kareler": kareler}, indent=2) + "\n"
        (hedef / "kareler.json").write_text(girdi, encoding="utf8")
        motor_harita.donustur(VERI / bolge / "harita_eski.tif", VERI / bolge / "dizin_eski.npz", hedef / "harita")
        grup = kayit["grup"]
        if grup not in paketler:
            paketler[grup] = paket_egit(t, grup, OLCEK_TURU).sozluk()
        (hedef / "guven.json").write_text(json.dumps(paketler[grup], indent=2) + "\n", encoding="utf8")
        print(f"hazirla: {bolge} ({len(kareler)} kare)", flush=True)


def docker_kos(bolge: str, kabuk: str, ekran_karti: bool, ad: str) -> str:
    """Komutu motorun gelistirme imajinda kosar; /cikti bolgenin klasorudur, derleme bir birimde saklanir."""
    imaj = "yitik-motor-dev-gpu" if ekran_karti else "yitik-motor-dev"
    klasor = MOTOR_KLASOR / bolge
    klasor.mkdir(parents=True, exist_ok=True)
    komut = ["docker", "run", "--rm", "--name", ad] + (["--gpus", "all"] if ekran_karti else []) + [
        "-v", f"{(KOK / 'veri').as_posix()}:/veri:ro", "-v", f"{(KOK / 'motor').as_posix()}:/motor:ro",
        "-v", f"{klasor.as_posix()}:/cikti", "-v", f"{imaj}-olcum:/tmp/b", imaj, "sh", "-c", kabuk,
    ]  # fmt: skip
    p = subprocess.run(komut, text=True, capture_output=True, encoding="utf8", errors="replace")
    if p.returncode != 0:
        kuyruk = "\n".join(p.stderr.splitlines()[-40:])
        print(f"Hata ({bolge}, kod={p.returncode}):\n{kuyruk}", file=sys.stderr)
        sys.exit(p.returncode)
    return p.stderr


def motor_komutu(cikti: str, ekran_karti: bool) -> str:
    return (
        "/tmp/b/yitik_motor --harita /cikti/harita --modeller /veri/onnx --guven /cikti/guven.json"
        f" --kareler /cikti/kareler.json --cikti /cikti/{cikti} --is 4{' --ekran-karti' if ekran_karti else ''}"
    )


def depo(bolgeler: list[str]) -> None:
    """Harita ozelliklerini ekran kartinda ucustan once yazar. Motor derlenmis olmali (once bir kez "kos")."""
    for bolge in bolgeler:
        bas = "date +%s.%N >&2"
        gunluk = docker_kos(
            bolge, f"{bas} && {motor_komutu('bos.json', True)} --ozellik-yaz && {bas}", True, f"yitik-depo-{bolge}"
        )
        an = [float(s) for s in gunluk.splitlines() if re.fullmatch(r"\d+\.\d+", s)]
        klasor = MOTOR_KLASOR / bolge
        h = {
            "sure_s": an[-1] - an[0],
            "boyut_mb": (klasor / "harita/ozellikler.bin").stat().st_size / 2**20,
            "parca": (klasor / "harita/merkezler.bin").stat().st_size // 16,
        }
        (klasor / "hazirlik.json").write_text(json.dumps(h), encoding="utf8")
        print("depo:", bolge, h, flush=True)


def kos(bolgeler: list[str], ekran_karti: bool, cikti_eki: str = "", hazir: bool = False) -> None:
    """Her bolge icin Docker icinde Release derleyip yitik_motor'u calistirir.

    hazir: "depo" ile yazilmis harita ozellikleri kullanilir; kullanilmadiysa hata verir.
    """
    donanim = "ekran-karti" if ekran_karti else "islemci"
    derle = "cmake -S /motor -B /tmp/b -G Ninja -DCMAKE_BUILD_TYPE=Release && cmake --build /tmp/b --target yitik_motor"
    for bolge in bolgeler:
        ad = f"cikti_{donanim}{cikti_eki}.json"
        docker_kos(bolge, f"{derle} && {motor_komutu(ad, ekran_karti)}", ekran_karti, "yitik-olcum")
        yol = MOTOR_KLASOR / bolge / ad
        cikti = json.loads(yol.read_text(encoding="utf8"))
        if cikti["hazir_ozellik"] != hazir:
            raise RuntimeError(f"{bolge}: ozellik deposu kullanimi {cikti['hazir_ozellik']}, beklenen {hazir}")
        if hazir:
            cikti["hazirlik"] = json.loads((MOTOR_KLASOR / bolge / "hazirlik.json").read_text(encoding="utf8"))
            yol.write_text(json.dumps(cikti, indent=1), encoding="utf8")
        print(f"kos: {bolge} ({donanim}{cikti_eki}) tamam", flush=True)


def ozet(bolgeler: list[str]) -> dict:
    """Var olan motor ciktilarini Python kararlariyla karsilastirip results/faz6_motor.json yazar."""
    t, paketler, kayitlar, sonuc = None, {}, {}, {}
    for donanim in ("islemci", "ekran-karti"):
        mevcut = [b for b in bolgeler if (MOTOR_KLASOR / b / f"cikti_{donanim}.json").exists()]
        if not mevcut:
            continue
        t = t or tablo(oku("tek_kare", "temiz", "aliked-lightglue"))
        bolge_ozet, tum_py, tum_mo, bellekler = {}, [], [], []
        for bolge in mevcut:
            if bolge not in kayitlar:
                kayitlar[bolge] = json.loads((TEKKARE_KLASOR / f"{bolge}.json").read_text(encoding="utf8"))
            kayit = kayitlar[bolge]
            if kayit["grup"] not in paketler:
                paketler[kayit["grup"]] = paket_egit(t, kayit["grup"], OLCEK_TURU)
            paket = paketler[kayit["grup"]]
            mc = json.loads((MOTOR_KLASOR / bolge / f"cikti_{donanim}.json").read_text(encoding="utf8"))
            n, py_liste, mo_liste = len(mc["kareler"]), [], []
            for k, s, m in zip(kayit["kareler"][:n], kayit["sonuclar"]["eski"][:n], mc["kareler"], strict=True):
                karar, gercek = paket.karar(s, k["olc_yaw"], k["olc_h"]), (float(s["gercek"][0]), float(s["gercek"][1]))
                pk, mk = karar["konum"], m["konum"]
                py_k = None if pk is None else (float(pk[0]), float(pk[1]))
                mo_k = None if mk is None else (float(mk["e"]), float(mk["n"]))
                py_liste.append(_satir(py_k, karar["pl"], float(s["sure_s"]) * 1000.0, gercek))
                mo_liste.append(_satir(mo_k, m["pl_m"], m["sure_ms"], gercek))
            bellekler.append(float(mc["bellek_mb"]))
            bolge_ozet[bolge] = karsilastir(py_liste, mo_liste) | {"bellek_mb": bellekler[-1]}
            tum_py.extend(py_liste)
            tum_mo.extend(mo | ({"sure_ms": None} if i < ISINMA else {}) for i, mo in enumerate(mo_liste))
        genel, tepe = karsilastir(tum_py, tum_mo, isinma=0), max(bellekler)
        sonuc[donanim] = genel | {"bellek_mb": tepe, "bolgeler": bolge_ozet, "kapi": kapi_hesapla(genel, tepe)}
    hedef = KOK / "results/faz6_motor.json"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(json.dumps(yuvarla(sonuc), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    for donanim, veri in sonuc.items():
        print(donanim, json.dumps(yuvarla(veri["kapi"]), ensure_ascii=False))
    return sonuc


def main() -> None:
    p = argparse.ArgumentParser(description="Faz 6: C++ motoru olcum ve Python karsilastirmasi.")
    alt = p.add_subparsers(dest="komut", required=True)
    for ad in ("hazirla", "depo", "kos", "ozet"):
        sp = alt.add_parser(ad)
        sp.add_argument("--bolge", nargs="+", default=list(VARSAYILAN_BOLGELER))
        if ad == "hazirla":
            sp.add_argument("--kare", type=int, default=40)
        elif ad == "kos":
            sp.add_argument("--ekran-karti", action="store_true")
            sp.add_argument("--ek", default="", help="cikti dosyasinin eki; eski olcumun ustune yazmamak icin")
            sp.add_argument("--hazir", action="store_true", help="depo ile yazilan harita ozelliklerini kullan")
    a = p.parse_args()
    if a.komut == "hazirla":
        hazirla(a.bolge, a.kare)
    elif a.komut == "depo":
        depo(a.bolge)
    elif a.komut == "kos":
        kos(a.bolge, a.ekran_karti, a.ek, a.hazir)
    else:
        ozet(a.bolge)


if __name__ == "__main__":
    main()
