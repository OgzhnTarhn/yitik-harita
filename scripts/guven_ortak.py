"""Kayitli konum bulma sonuclarindan tablo kurar; bir grubu disarida birakarak guven paketi egitir."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from yitik import guven
from yitik.istatistik import crc_esigi

KOK = Path(__file__).resolve().parents[1]
ALFA, AL_M = 0.20, 25.0
OLCEK_TURU = "dogrusal"  # ADR 0008: on yazili olcutu gecen tek yontem


@dataclass
class Tablo:
    """Kare duzeyi (x, ic, hata, ...) ve aday duzeyi (ax, ay, ...) diziler."""

    x: np.ndarray
    ic: np.ndarray
    hata: np.ndarray
    grup: np.ndarray
    bolge: np.ndarray
    rol: np.ndarray
    harita: np.ndarray
    no: np.ndarray
    ax: np.ndarray
    ay: np.ndarray
    agrup: np.ndarray


def en_iyi_aday(x: np.ndarray) -> int:
    """Eslestiricinin kendi secimi: en cok ic noktali aday, esitlikte artigi (rms) kucuk olan."""
    return int(np.lexsort((x[:, guven.ADAY_OZELLIKLERI.index("rms")], -x[:, 0]))[0])


def oku(tur: str, ortam: str, eslestirici: str) -> list[dict]:
    klasor = KOK / "veri/sonuc" / tur / ortam / eslestirici
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted(klasor.glob("*.json"))]


def tablo(kayitlar: list[dict], roller=("eski",)) -> Tablo:
    d = len(guven.ADAY_OZELLIKLERI)
    k = {a: [] for a in ("x", "ic", "hata", "grup", "bolge", "rol", "harita", "no", "ax", "ay", "agrup")}
    for b in kayitlar:
        for harita in roller:
            for t, s in zip(b["kareler"], b["sonuclar"].get(harita, []), strict=False):
                x, konum, _ = guven.aday_ozellikleri(s, t["olc_yaw"], t["olc_h"])
                hata = np.hypot(*(konum - np.array(s["gercek"])).T) if len(x) else np.empty(0)
                i = en_iyi_aday(x) if len(x) else -1
                k["x"].append(x[i] if len(x) else np.zeros(d))
                k["ic"].append(np.expm1(x[i, 0]) if len(x) else 0.0)
                k["hata"].append(hata[i] if len(x) else np.nan)
                for ad, v in (("grup", b["grup"]), ("bolge", b["bolge"]), ("rol", b["rol"]), ("harita", harita)):
                    k[ad].append(v)
                k["no"].append(t["no"])
                k["ax"].extend(x)
                k["ay"].extend(hata <= AL_M)
                k["agrup"].extend([b["grup"]] * len(x))
    dizi = {a: np.array(v) for a, v in k.items()}
    dizi["ax"] = dizi["ax"].reshape(-1, d)
    return Tablo(**dizi)


@dataclass
class GuvenPaketi:
    """Bir kareye guven veren, sinir bicen parcalar. Egitimde kullanilmayan grup `haric` icinde durur."""

    haric: str | None
    olasilik: guven.OlasilikModeli
    olcek: guven.OlcekModeli
    esik: float

    def karar(self, kare: dict, olc_yaw: float, olc_h: float) -> dict:
        """Adaylarin olasiliklarini, secilen konumu ve hata sinirini (PL, metre) verir."""
        x, konum, _ = guven.aday_ozellikleri(kare, olc_yaw, olc_h)
        if not len(x):
            return {"konum": None, "p": 0.0, "pl": np.inf, "adaylar": np.empty((0, 2)), "olasiliklar": np.empty(0)}
        p, i = self.olasilik.olasilik(x), en_iyi_aday(x)
        pl = float(self.esik * self.olcek.olcek(x[i : i + 1], np.expm1(x[i : i + 1, 0]))[0])
        return {"konum": konum[i], "p": float(p[i]), "pl": pl, "adaylar": konum, "olasiliklar": p}

    @classmethod
    def sozlukten(cls, d: dict) -> "GuvenPaketi":
        """sozluk() ciktisini geri okur; egitim verisi olmayan yerde de karar verilebilsin diye."""
        olasilik, olcek = guven.OlasilikModeli(), guven.OlcekModeli(d["olcek"]["tur"])
        for model, kayit in ((olasilik, d["olasilik"]), (olcek, d["olcek"])):
            for ad, deger in kayit.items():
                setattr(model, ad, np.array(deger, dtype=np.float64) if isinstance(deger, list) else deger)
        return cls(d["haric"], olasilik, olcek, np.inf if d["esik"] is None else d["esik"])

    def sozluk(self) -> dict:
        return {
            "haric": self.haric,
            "alfa": ALFA,
            "ozellikler": list(guven.ADAY_OZELLIKLERI),
            "olasilik": self.olasilik.sozluk(),
            "olcek": self.olcek.sozluk(),
            "esik": self.esik if np.isfinite(self.esik) else None,  # sonsuz: sinir verilemez
        }


def paket_egit(t: Tablo, haric: str | None, olcek_turu: str) -> GuvenPaketi:
    """Haric tutulan grup disindaki butun gruplarla modeli egitir ve bolge duzeyinde (CRC) kalibre eder."""
    m, am = t.grup != haric, t.agrup != haric
    olasilik = guven.OlasilikModeli().uydur(t.ax[am], t.ay[am], t.agrup[am])
    x, ic, hata, grup = t.x[m], t.ic[m], t.hata[m], t.grup[m]
    puan = {}
    for g in dict.fromkeys(grup.tolist()):
        ig = grup == g
        o = guven.OlcekModeli(olcek_turu).uydur(x[~ig], ic[~ig], hata[~ig], grup[~ig])
        puan[g] = np.nan_to_num(hata[ig] / o.olcek(x[ig], ic[ig]), nan=0.0)
    olcek = guven.OlcekModeli(olcek_turu).uydur(x, ic, hata, grup)
    return GuvenPaketi(haric, olasilik, olcek, crc_esigi(puan, ALFA))
