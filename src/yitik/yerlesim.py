"""Yerlesimli arama: karenin DINOv2 hucrelerini haritanin hucreleri ustunde kaydirip en benzer yerleri bulur.

Ozet vektorden farki: neyin nerede oldugu kullanilir ve karenin bos koseleri hesaba katilmaz.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

from yitik.aday import DinoTanimlayici, parca_kes, parca_merkezleri
from yitik.izgara import Raster

HUCRE = 16  # bir karenin bir kenarindaki hucre sayisi (224 piksel / 14)
IZGARA_M, YASLAMA_M = 50.0, 40.0  # harita noktalarinin ucustan once hesaplandigi izgara; bundan uzaksa yaslanmaz
KATMAN = 10  # DINOv2'nin sondan ikinci katmani; gelistirme verisinde secildi (ADR 0023)


def l2(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


def hucre_maskesi(maske: np.ndarray, n: int = HUCRE, en_az: float = 0.9) -> np.ndarray:
    """Hucrelerin ne kadari goruntuyle dolu: bool [n, n]."""
    h, w = maske.shape
    r, c = (np.arange(n + 1) * h / n).round().astype(int), (np.arange(n + 1) * w / n).round().astype(int)
    t = np.zeros((h + 1, w + 1), np.int64)
    t[1:, 1:] = maske.astype(np.int64).cumsum(0).cumsum(1)
    dolu = t[r[1:]][:, c[1:]] - t[r[:-1]][:, c[1:]] - t[r[1:]][:, c[:-1]] + t[r[:-1]][:, c[:-1]]
    return dolu >= en_az * np.outer(np.diff(r), np.diff(c))


def sekiz_bit(tanim: np.ndarray) -> tuple[np.ndarray, float]:
    """Hucre tanimlarini dortte bir yer tutan int8'e cevirir -> (dizi, olcek); deger = dizi x olcek."""
    olcek = max(float(np.abs(tanim).max()), 1e-9) / 127
    return np.round(tanim / olcek).astype(np.int8), olcek


def hucrele(d: DinoTanimlayici, goruntuler: list[np.ndarray], katmanlar: tuple[int, ...] = (11,)) -> np.ndarray:
    """RGB goruntuler -> [katman, n, 16, 16, 384] hucre tanimlari (11 son katmandir)."""
    import cv2

    torch, parcalar = d._torch, []
    for i in range(0, len(goruntuler), d._yigin):
        x = np.stack([cv2.resize(g, (224, 224), interpolation=cv2.INTER_AREA) for g in goruntuler[i : i + d._yigin]])
        x = torch.from_numpy(((x.astype(np.float32) / 255 - d._ort) / d._std).transpose(0, 3, 1, 2)).to(d._aygit)
        with torch.inference_mode(), torch.autocast(d._aygit.type, torch.float16, enabled=d._aygit.type == "cuda"):
            oz = d._model.get_intermediate_layers(x, n=list(katmanlar), norm=True)
        parcalar.append(np.stack([o.float().cpu().numpy() for o in oz]))
    return np.concatenate(parcalar, 1).reshape(len(katmanlar), len(goruntuler), HUCRE, HUCRE, -1)


@dataclass
class HucreHaritasi:
    """Haritanin hucre tanimlari; satir kuzeyden guneye, sutun batidan doguya."""

    tanim: np.ndarray  # [R, C, d]
    maske: np.ndarray  # [R, C]
    x0: float
    y0: float
    hucre_m: float


def harita_hucreleri(
    r: Raster, d: DinoTanimlayici, parca_m: float = 130.0, gsd: float = 0.6, katmanlar: tuple[int, ...] = (11,)
) -> list[HucreHaritasi]:
    """Yari yariya ust uste binen parcalarin orta hucrelerini yan yana dizer; katman basina bir harita."""
    xmin, ymin, xmax, ymax = r.sinir
    hucre, orta = parca_m / HUCRE, HUCRE // 2
    R, C = (max(1, int(np.ceil(u / (orta * hucre)))) for u in (ymax - ymin, xmax - xmin))
    merkezler = [(xmin + (j + 0.5) * orta * hucre, ymax - (i + 0.5) * orta * hucre) for i in range(R) for j in range(C)]
    maske_r = Raster(np.repeat(r.maske[..., None].astype(np.uint8) * 255, 3, 2), r.maske, r.x0, r.y0, r.gsd, r.epsg)
    kes = slice(orta // 2, orta // 2 + orta)
    tanim = np.empty((len(katmanlar), R * orta, C * orta, 384), np.float32)
    maske = np.zeros((R * orta, C * orta), bool)
    for bas in range(0, len(merkezler), d._yigin):
        grup = merkezler[bas : bas + d._yigin]
        t = hucrele(d, [parca_kes(r, m, parca_m, gsd)[0] for m in grup], katmanlar)
        for s, m in enumerate(grup):
            i, j = divmod(bas + s, C)
            yer = np.s_[i * orta : (i + 1) * orta, j * orta : (j + 1) * orta]
            tanim[(slice(None), *yer)] = t[:, s, kes, kes]
            maske[yer] = hucre_maskesi(parca_kes(maske_r, m, parca_m, gsd)[0][..., 0] > 127)[kes, kes]
    return [HucreHaritasi(t, maske, xmin, ymax, hucre) for t in tanim]


class SkorHesabi:
    """Haritayi bir kez (varsa ekran kartina) yukler; her kare icin butun yerlerin skorunu verir.

    Tanimlar birim uzunlukta olmali; yeterince ortusmeyen yerler -inf alir.
    """

    def __init__(self, h: HucreHaritasi) -> None:
        import torch

        self._torch, self._h = torch, h
        self._aygit = "cuda" if torch.cuda.is_available() else "cpu"
        tanim = (h.tanim * h.maske[..., None]).astype(np.float32)
        self._t = torch.from_numpy(tanim.transpose(2, 0, 1)[None]).to(self._aygit)
        self._m = torch.from_numpy(h.maske[None, None].astype(np.float32)).to(self._aygit)

    def __call__(self, sorgu: np.ndarray, sorgu_maske: np.ndarray, en_az_ortusme: float = 0.6):
        """Karenin merkezi her hucre kosesine konunca ortalama benzerlik -> (skor [P, Q], dogu [Q], kuzey [P])."""
        torch, h, pay = self._torch, self._h, sorgu.shape[0] // 2
        q = (sorgu * sorgu_maske[..., None]).astype(np.float32).transpose(2, 0, 1)[None]
        q = torch.from_numpy(q).to(self._aygit)
        qm = torch.from_numpy(sorgu_maske[None, None].astype(np.float32)).to(self._aygit)
        conv = torch.nn.functional.conv2d
        toplam, sayi = conv(self._t, q, padding=pay)[0, 0], conv(self._m, qm, padding=pay)[0, 0]
        skor = torch.where(sayi >= en_az_ortusme * qm.sum(), toplam / sayi.clamp(min=1), -torch.inf).cpu().numpy()
        P, Q = skor.shape
        return skor, h.x0 + np.arange(Q) * h.hucre_m, h.y0 - np.arange(P) * h.hucre_m


def skor_haritasi(h: HucreHaritasi, sorgu: np.ndarray, sorgu_maske: np.ndarray, en_az_ortusme: float = 0.6):
    """Tek kare icin SkorHesabi."""
    return SkorHesabi(h)(sorgu, sorgu_maske, en_az_ortusme)


def tepeler(skor, dogu, kuzey, merkez, yaricap_m: float, k: int, aralik_m: float = 60.0):
    """Yaricap icindeki en yuksek k tepe: (konum, skor, sira); tepeler arasi en az aralik_m."""
    E, N = np.meshgrid(dogu, kuzey)
    s = np.where(np.hypot(E - merkez[0], N - merkez[1]) <= yaricap_m, skor, -np.inf)
    cikti = []
    while len(cikti) < k and np.isfinite(en := s.max()):
        i, j = np.unravel_index(s.argmax(), s.shape)
        cikti.append((np.array([dogu[j], kuzey[i]]), float(en), len(cikti)))
        s[np.hypot(E - dogu[j], N - kuzey[i]) < aralik_m] = -np.inf
    return cikti


class HucreTanimlayici:
    """KareKonumlayici'nin bekledigi bicimde sorgu tanimi: [n, 16, 16, 384], bos hucreler sifir."""

    def __init__(self, dino: DinoTanimlayici, katman: int = KATMAN) -> None:
        self.dino, self.katman = dino, katman

    def tanimla(self, goruntuler: list[np.ndarray]) -> np.ndarray:
        t = l2(hucrele(self.dino, goruntuler, (self.katman,))[0])
        maske = np.stack([hucre_maskesi(g.any(-1)) for g in goruntuler])
        return (t * maske[..., None]).astype(np.float32)


class YerlesimDizini:
    """HaritaDizini yerine gecer: adaylari ozet vektorle degil, hucre hucre benzerlikle bulur."""

    def __init__(self, raster: Raster, dino: DinoTanimlayici, parca_m: float = 130.0, gsd: float = 0.6, _hucreler=None):
        self.raster, self.parca_m, self.gsd = raster, float(parca_m), float(gsd)
        self.tanimlayici = HucreTanimlayici(dino)
        if _hucreler is None:
            _hucreler = harita_hucreleri(raster, dino, parca_m, gsd, (KATMAN,))[0]
            _hucreler.tanim = (l2(_hucreler.tanim) * _hucreler.maske[..., None]).astype(np.float16)
        self.hucreler = _hucreler

    @cached_property
    def izgara(self) -> np.ndarray:
        """Harita noktalari ucustan once bu merkezlerde hesaplanir."""
        return parca_merkezleri(self.raster, IZGARA_M, self.parca_m)

    def yasla(self, adaylar: list[tuple]) -> list[tuple]:
        """Adayi en yakin hazir merkeze tasir: 220 m'lik harita parcasi 160 m'lik kareyi yine icine alir."""
        cikti, gorulen = [], set()
        for yer, skor, _ in adaylar:
            if len(self.izgara):
                uzak = np.hypot(*(self.izgara - yer).T)
                if uzak.min() <= YASLAMA_M:
                    yer = self.izgara[uzak.argmin()]
            if tuple(yer) not in gorulen:
                gorulen.add(tuple(yer))
                cikti.append((np.array(yer), skor, len(cikti)))
        return cikti

    @cached_property
    def merkezler(self) -> np.ndarray:
        """Aranabilen butun yerler (hucre koseleri), satir satir; `ara`nin disla maskesi bu siradadir."""
        h = self.hucreler
        R, C = h.maske.shape
        E, N = np.meshgrid(h.x0 + np.arange(C + 1) * h.hucre_m, h.y0 - np.arange(R + 1) * h.hucre_m)
        return np.stack([E, N], -1).reshape(-1, 2)

    def ara(self, tanim, merkez_en, yaricap_m: float, k: int, en_az_aralik_m: float = 60.0, disla=None):
        """Yaricap icindeki en benzer k yer (merkez, skor, sira); yalniz aranan bolge hesaplanir."""
        h, m = self.hucreler, np.asarray(merkez_en, float).reshape(2)
        R, C = h.maske.shape
        pay = HUCRE // 2
        r0, r1 = ((h.y0 - m[1] + np.array([-yaricap_m, yaricap_m])) / h.hucre_m + [-pay, pay + 1]).astype(int)
        c0, c1 = ((m[0] - h.x0 + np.array([-yaricap_m, yaricap_m])) / h.hucre_m + [-pay, pay + 1]).astype(int)
        r0, r1, c0, c1 = max(r0, 0), min(r1, R), max(c0, 0), min(c1, C)
        maske = np.any(tanim != 0, axis=-1)
        if k <= 0 or r1 <= r0 or c1 <= c0 or not maske.any():
            return []
        x0, y0 = h.x0 + c0 * h.hucre_m, h.y0 - r0 * h.hucre_m
        dilim = np.s_[r0:r1, c0:c1]
        alt = HucreHaritasi(h.tanim[dilim].astype(np.float32), h.maske[dilim], x0, y0, h.hucre_m)
        skor, dogu, kuzey = skor_haritasi(alt, tanim, maske)
        if disla is not None:
            skor[np.asarray(disla).reshape(R + 1, C + 1)[r0 : r1 + 1, c0 : c1 + 1]] = -np.inf
        return self.yasla(tepeler(skor, dogu, kuzey, m, yaricap_m, k, en_az_aralik_m))

    def kaydet(self, yol: str | Path) -> None:
        h = self.hucreler
        np.savez(yol, tanim=h.tanim, maske=h.maske, yer=np.array([h.x0, h.y0, h.hucre_m, self.parca_m, self.gsd]))

    @classmethod
    def yukle(cls, yol: str | Path, raster: Raster, dino: DinoTanimlayici) -> YerlesimDizini:
        with np.load(yol) as z:
            x0, y0, hucre_m, parca_m, gsd = z["yer"].tolist()
            return cls(raster, dino, parca_m, gsd, HucreHaritasi(z["tanim"], z["maske"], x0, y0, hucre_m))
