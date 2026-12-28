"""Hatanin nedeni: ucusta bilinen sayilardan girdi vektoru ve kayitli lojistik modelin olasiliklari (ADR 0005)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

SINIFLAR = ("harita_degismis", "dokusuz", "goruntu_bozuk", "yanlis_eslesme")
AYRILMAYAN, BIRLESIK = ("harita_degismis", "yanlis_eslesme"), "harita_uyusmuyor"
GORUNUM = ("parlaklik", "kontrast", "netlik", "duz_oran")
ESLESME = ("log_ic", "ic_orani", "log_eslesme", "yayilim", "aday_skoru", "aday_farki", "log_ikinci_ic", "yaw_fark",
           "h_fark", "log_uzaklik")  # fmt: skip
GIRDI = (*ESLESME, *(f"kare_{g}" for g in GORUNUM), *(f"harita_{g}" for g in GORUNUM), "konum_yok")


def girdi(adaylar: list[dict], olcum: dict, kare: dict, harita: dict | None) -> np.ndarray:
    """Adaylar, olculen yonelim (yaw, h, on_e, on_n) ve gorunum sayilarindan GIRDI sirasinda vektor kurar.

    Konum bulunamadiysa eslesme geometrisi sifirdir; en cok eslesen adayin eslesme sayisi yine de girer.
    """
    x = dict.fromkeys(GIRDI, 0.0)
    x["log_eslesme"] = math.log1p(max((a["eslesme"] for a in adaylar), default=0))
    x.update({f"kare_{g}": float(kare[g]) for g in GORUNUM})
    if harita is not None:
        x.update({f"harita_{g}": float(harita[g]) for g in GORUNUM})
    skor = [a["skor"] for a in adaylar]
    x["aday_skoru"] = float(max(skor, default=0.0))
    konumlu = [a for a in adaylar if a["konum"] is not None]
    x["konum_yok"] = float(not konumlu)
    if konumlu:
        en = max(konumlu, key=lambda a: (a["konum"]["ic"], -a["konum"]["rms"]))
        k = en["konum"]
        uzak = [
            a["konum"]["ic"] for a in konumlu if math.hypot(a["konum"]["e"] - k["e"], a["konum"]["n"] - k["n"]) > 25
        ]
        diger = [a["skor"] for a in adaylar if a is not en]
        x.update(
            log_ic=math.log1p(k["ic"]), ic_orani=k["ic_orani"], log_eslesme=math.log1p(en["eslesme"]),
            yayilim=k["yayilim"], aday_skoru=en["skor"], aday_farki=en["skor"] - max(diger) if diger else 0.0,
            log_ikinci_ic=math.log1p(max(uzak, default=0)),
            yaw_fark=abs(math.remainder(k["yaw"] - olcum["yaw"], 2 * math.pi)),
            h_fark=abs(k["h"] - olcum["h"]) / max(abs(olcum["h"]), 1e-6),
            log_uzaklik=math.log1p(math.hypot(k["e"] - olcum["on_e"], k["n"] - olcum["on_n"])),
        )  # fmt: skip
    return np.array([x[a] for a in GIRDI], dtype=np.float64)


class NedenModeli:
    """Kayitli cok sinifli lojistik regresyon."""

    def __init__(self, sozluk: dict) -> None:
        if tuple(sozluk["girdi"]) != GIRDI:
            raise ValueError("Neden modelinin girdi listesi kodla uyusmuyor; faz4_neden.py yeniden calistirilmali")
        self.siniflar = list(sozluk["siniflar"])
        self.kullanilir = bool(sozluk["kullanilir"])
        self.birlestir = bool(sozluk.get("birlestir", False))
        self._ort, self._olcek = np.array(sozluk["ort"]), np.array(sozluk["olcek"])
        self._katsayi, self._sabit = np.array(sozluk["katsayi"]), np.array(sozluk["sabit"])

    @classmethod
    def oku(cls, yol: str | Path) -> NedenModeli:
        return cls(json.loads(Path(yol).read_text(encoding="utf8")))

    def olasilik(self, x: np.ndarray) -> dict[str, float]:
        """Siniflarin olasiliklari; toplami 1. Ayrilamayan iki neden tek sinifta toplanir (ADR 0005 eki)."""
        z = self._katsayi @ ((x - self._ort) / self._olcek) + self._sabit
        if len(self.siniflar) == 2:  # iki sinifta tek katsayi satiri saklanir
            z = np.array([0.0, z[0]])
        p = np.exp(z - z.max())
        s = dict(zip(self.siniflar, (p / p.sum()).tolist(), strict=True))
        if self.birlestir:
            s = {BIRLESIK: sum(s.pop(a, 0.0) for a in AYRILMAYAN)} | s
        return s
