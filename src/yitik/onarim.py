"""Degismez taban harita uzerinde yama tabanli onarim katmani ve yardimci araclari."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import cv2
import numpy as np

from yitik.izgara import Raster
from yitik.kamera import Kamera, Poz, yer_homografisi, yere_izdusur

_GECERLI_DURUMLAR = {"etkin", "karantina", "geri_alindi"}
_ARAMA_M = 3.0
_GECIS_M = 1.5


@dataclass(frozen=True)
class Yama:
    """Onarim katmanina eklenen tek bir kamera yamasinin ust verisini tutar."""

    kaynak: str
    tarih: str
    pl_m: float
    konum: tuple[float, float]
    kare_no: int
    durum: str
    piksel: int


def renk_uydur(yama_rgb: np.ndarray, hedef_rgb: np.ndarray, maske: np.ndarray) -> np.ndarray:
    """Maskeli piksellerde kanal basina ortalama/sapma transferi uygular; kazanci [0.5, 2] ile sinirlar."""
    m = np.asarray(maske, dtype=bool)
    yama = np.asarray(yama_rgb, dtype=np.float32)
    hedef = np.asarray(hedef_rgb, dtype=np.float32)
    if not np.any(m):
        return np.clip(np.rint(yama), 0, 255).astype(np.uint8)

    cikti = yama.copy()
    for c in range(3):
        my = float(yama[m, c].mean())
        mh = float(hedef[m, c].mean())
        sy = float(yama[m, c].std())
        sh = float(hedef[m, c].std())
        kazanc = 1.0 if sy < 1e-6 else float(np.clip(sh / sy, 0.5, 2.0))
        cikti[..., c] = (yama[..., c] - my) * kazanc + mh
    return np.clip(np.rint(cikti), 0, 255).astype(np.uint8)


def kareyi_yere_ser(
    kare: np.ndarray,
    kamera: Kamera,
    poz: Poz,
    gsd: float,
    kenar_payi: float = 0.06,
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Kareyi kuzey yukari UTM izgarasina serer; koseyi gsd tam katina hizalar ve kenarlari kirpar."""
    goruntu = np.asarray(kare, dtype=np.uint8)
    if goruntu.ndim == 2:
        goruntu = np.repeat(goruntu[..., None], 3, axis=2)
    w, h = kamera.genislik, kamera.yukseklik
    pay = max(0.0, float(kenar_payi))
    if pay >= 0.5:
        x_bos = float(math.floor(poz.e / gsd) * gsd)
        y_bos = float(math.ceil(poz.n / gsd) * gsd)
        return np.zeros((0, 0, 3), dtype=np.uint8), np.zeros((0, 0), dtype=bool), x_bos, y_bos

    u0 = -0.5 + pay * w
    u1 = w - 0.5 - pay * w
    v0 = -0.5 + pay * h
    v1 = h - 0.5 - pay * h
    koseler_uv = np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]], dtype=np.float64)
    koseler_en = yere_izdusur(kamera, poz, koseler_uv)

    ix0 = math.floor(float(np.min(koseler_en[:, 0])) / gsd)
    ix1 = math.ceil(float(np.max(koseler_en[:, 0])) / gsd)
    iy0 = math.floor(float(np.min(koseler_en[:, 1])) / gsd)
    iy1 = math.ceil(float(np.max(koseler_en[:, 1])) / gsd)
    x0 = float(ix0 * gsd)
    y0 = float(iy1 * gsd)
    genislik = max(0, ix1 - ix0)
    yukseklik = max(0, iy1 - iy0)
    if genislik == 0 or yukseklik == 0:
        return np.zeros((0, 0, 3), dtype=np.uint8), np.zeros((0, 0), dtype=bool), x0, y0

    piksel_yer = np.array(
        [
            [gsd, 0.0, x0 - poz.e + 0.5 * gsd],
            [0.0, -gsd, y0 - poz.n - 0.5 * gsd],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    h_yer_goruntu = yer_homografisi(kamera, poz) @ piksel_yer

    rgb = cv2.warpPerspective(
        goruntu,
        h_yer_goruntu,
        (genislik, yukseklik),
        flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_REPLICATE,
    )

    u_bas = int(math.ceil(pay * w))
    u_bit = int(math.floor((1.0 - pay) * w))
    v_bas = int(math.ceil(pay * h))
    v_bit = int(math.floor((1.0 - pay) * h))
    ic_maske = np.zeros((h, w), dtype=np.uint8)
    if u_bas < u_bit and v_bas < v_bit:
        ic_maske[v_bas:v_bit, u_bas:u_bit] = 255
    maske_u8 = cv2.warpPerspective(
        ic_maske,
        h_yer_goruntu,
        (genislik, yukseklik),
        flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    maske = maske_u8 > 0
    rgb[~maske] = 0
    return rgb.astype(np.uint8, copy=False), maske, x0, y0


def _egim_buyuklugu(rgb: np.ndarray) -> np.ndarray:
    """Goruntunun gri Sobel egim buyuklugunu float32 olarak hesaplar."""
    dizi = np.asarray(rgb, dtype=np.float32)
    gri = dizi[..., :3].mean(axis=2) if dizi.ndim == 3 else dizi
    gri = np.ascontiguousarray(gri)
    gx = cv2.Sobel(gri, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gri, cv2.CV_32F, 0, 1, ksize=3)
    return np.hypot(gx, gy).astype(np.float32)


def _maskeli_zncc_en_iyi(
    tpl: np.ndarray,
    harita: np.ndarray,
    hm: np.ndarray,
    r0: int,
    r1: int,
    c0: int,
    c1: int,
    sr0: int,
    sr1: int,
    sc0: int,
    sc1: int,
) -> float:
    """Maskeli bir hucre icin arama penceresi icindeki en yuksek ZNCC degerini hesaplar."""
    t_val = tpl[hm].astype(np.float64)
    t_ort = t_val - t_val.mean()
    t_norm = float(np.linalg.norm(t_ort))
    if t_norm < 1e-4:
        h_val = harita[r0:r1, c0:c1][hm]
        return 1.0 if float(h_val.std()) < 1e-4 else 0.0

    en_iyi = -1.0
    for dr in range(sr0 - r0, sr1 - r1 + 1):
        for dc in range(sc0 - c0, sc1 - c1 + 1):
            h_val = harita[r0 + dr : r1 + dr, c0 + dc : c1 + dc][hm].astype(np.float64)
            h_ort = h_val - h_val.mean()
            h_norm = float(np.linalg.norm(h_ort))
            if h_norm < 1e-4:
                continue
            zncc = float(np.dot(t_ort, h_ort) / (t_norm * h_norm))
            if zncc > en_iyi:
                en_iyi = zncc
    return max(0.0, en_iyi)


def degisim_haritasi(
    yama_rgb: np.ndarray,
    harita_rgb: np.ndarray,
    maske: np.ndarray,
    gsd: float,
    hucre_m: float = 12,
) -> tuple[np.ndarray, np.ndarray]:
    """Parlaklik ve kontrasta dayanikli hucre bazli yapisal degisim skoru [0, 1] ve hucre maskesi uretir."""
    m = np.asarray(maske, dtype=bool)
    h, w = m.shape
    hp = max(1, int(round(hucre_m / gsd)))
    ny = int(math.ceil(h / hp))
    nx = int(math.ceil(w / hp))
    skor = np.zeros((ny, nx), dtype=np.float32)
    hucre_maske = np.zeros((ny, nx), dtype=bool)
    if h == 0 or w == 0 or not np.any(m):
        return skor, hucre_maske

    gy_yama = _egim_buyuklugu(yama_rgb)
    gy_harita = _egim_buyuklugu(harita_rgb)
    ic_m = cv2.erode(m.astype(np.uint8), np.ones((3, 3), dtype=np.uint8), borderType=cv2.BORDER_REPLICATE) > 0
    arama_px = max(0, int(round(_ARAMA_M / gsd)))

    for iy in range(ny):
        r0 = iy * hp
        r1 = min(h, r0 + hp)
        for ix in range(nx):
            c0 = ix * hp
            c1 = min(w, c0 + hp)
            hm = ic_m[r0:r1, c0:c1]
            if (r1 - r0) < 4 or (c1 - c0) < 4 or float(hm.mean()) < 0.5 or int(hm.sum()) < 16:
                continue
            hucre_maske[iy, ix] = True
            sr0 = max(0, r0 - arama_px)
            sr1 = min(h, r1 + arama_px)
            sc0 = max(0, c0 - arama_px)
            sc1 = min(w, c1 + arama_px)
            tpl = gy_yama[r0:r1, c0:c1]

            if bool(hm.all()):
                if float(tpl.std()) < 1e-4:
                    h_merkez = gy_harita[r0:r1, c0:c1]
                    en_iyi = 1.0 if float(h_merkez.std()) < 1e-4 else 0.0
                else:
                    bolge = gy_harita[sr0:sr1, sc0:sc1]
                    res = cv2.matchTemplate(bolge, tpl, cv2.TM_CCOEFF_NORMED)
                    gecerli = res[np.isfinite(res)]
                    en_iyi = float(gecerli.max()) if gecerli.size > 0 else 0.0
            else:
                en_iyi = _maskeli_zncc_en_iyi(tpl, gy_harita, hm, r0, r1, c0, c1, sr0, sr1, sc0, sc1)

            skor[iy, ix] = float(np.clip(1.0 - en_iyi, 0.0, 1.0))

    return skor, hucre_maske


class OnarimKatmani:
    """Degismez taban raster uzerinde yamalari yoneten ve harmanlayarak birlestiren onarim katmani."""

    def __init__(self, taban: Raster) -> None:
        """Taban rasteri degistirmeden bos bir onarim katmani olusturur."""
        self._taban = taban
        h, w = taban.rgb.shape[:2]
        self._rgb = np.zeros((h, w, 3), dtype=np.uint8)
        self._yama_indeks = np.full((h, w), -1, dtype=np.int32)
        self._kayitlar: list[Yama] = []

    @property
    def kayitlar(self) -> list[Yama]:
        """Katmana eklenmis tum yama kayitlarinin kopyasini dondurur."""
        return list(self._kayitlar)

    def ekle(
        self,
        kare: np.ndarray,
        kamera: Kamera,
        poz: Poz,
        kaynak: str,
        tarih: str,
        pl_m: float,
        kare_no: int,
        durum: str = "etkin",
        yalniz_degisen: float | None = None,
    ) -> Yama:
        """Kareyi yere serip renk uydurur ve oncelik kuralina gore onarim katmanina yazar."""
        if durum not in _GECERLI_DURUMLAR:
            raise ValueError(f"Gecersiz yama durumu: {durum}")

        gsd = self._taban.gsd
        yama_rgb, yama_maske, yx0, yy0 = kareyi_yere_ser(kare, kamera, poz, gsd)
        yh, yw = yama_maske.shape
        th, tw = self._taban.rgb.shape[:2]

        dc = int(round((yx0 - self._taban.x0) / gsd))
        dr = int(round((self._taban.y0 - yy0) / gsd))
        tr0 = max(0, dr)
        tr1 = min(th, dr + yh)
        tc0 = max(0, dc)
        tc1 = min(tw, dc + yw)

        if tr0 >= tr1 or tc0 >= tc1:
            yama = Yama(
                kaynak=kaynak,
                tarih=tarih,
                pl_m=float(pl_m),
                konum=(float(poz.e), float(poz.n)),
                kare_no=int(kare_no),
                durum=durum,
                piksel=0,
            )
            self._kayitlar.append(yama)
            return yama

        yr0 = tr0 - dr
        yr1 = tr1 - dr
        yc0 = tc0 - dc
        yc1 = tc1 - dc

        y_rgb = yama_rgb[yr0:yr1, yc0:yc1]
        y_mask = yama_maske[yr0:yr1, yc0:yc1].copy()
        t_rgb = self._taban.rgb[tr0:tr1, tc0:tc1]
        t_mask = self._taban.maske[tr0:tr1, tc0:tc1]

        uydurulmus = renk_uydur(y_rgb, t_rgb, y_mask & t_mask)

        if yalniz_degisen is not None:
            skor, hmask = degisim_haritasi(y_rgb, t_rgb, y_mask & t_mask, gsd)
            degisen_hucre = hmask & (skor >= float(yalniz_degisen))
            hp = max(1, int(round(12.0 / gsd)))
            degisen_piksel = np.zeros_like(y_mask)
            sh, sw = y_mask.shape
            for iy in range(degisen_hucre.shape[0]):
                if not np.any(degisen_hucre[iy]):
                    continue
                r0 = iy * hp
                r1 = min(sh, r0 + hp)
                for ix in range(degisen_hucre.shape[1]):
                    if degisen_hucre[iy, ix]:
                        c0 = ix * hp
                        c1 = min(sw, c0 + hp)
                        degisen_piksel[r0:r1, c0:c1] = True
            y_mask &= degisen_piksel

        mevcut_slice = self._yama_indeks[tr0:tr1, tc0:tc1]
        bos = mevcut_slice < 0
        uzerine = np.zeros_like(bos)
        if self._kayitlar:
            pl_f = float(pl_m)
            kazanir = np.array(
                [
                    (k.durum == "geri_alindi") or (pl_f < k.pl_m) or (pl_f == k.pl_m and tarih > k.tarih)
                    for k in self._kayitlar
                ],
                dtype=bool,
            )
            if np.any(~bos):
                uzerine[~bos] = kazanir[mevcut_slice[~bos]]

        yazilacak = y_mask & (bos | uzerine)
        yeni_indeks = len(self._kayitlar)
        yazilan_piksel = int(np.count_nonzero(yazilacak))
        if yazilan_piksel > 0:
            self._rgb[tr0:tr1, tc0:tc1][yazilacak] = uydurulmus[yazilacak]
            self._yama_indeks[tr0:tr1, tc0:tc1][yazilacak] = yeni_indeks

        yama = Yama(
            kaynak=kaynak,
            tarih=tarih,
            pl_m=float(pl_m),
            konum=(float(poz.e), float(poz.n)),
            kare_no=int(kare_no),
            durum=durum,
            piksel=yazilan_piksel,
        )
        self._kayitlar.append(yama)
        return yama

    def etkinlestir(self, kaynak: str) -> None:
        """Verilen kaynaga ait tum yamalarin durumunu etkin yapar."""
        self._kayitlar = [replace(y, durum="etkin") if y.kaynak == kaynak else y for y in self._kayitlar]

    def geri_al(self, kaynak: str) -> None:
        """Verilen kaynaga ait tum yamalarin durumunu geri_alindi yapar."""
        self._kayitlar = [replace(y, durum="geri_alindi") if y.kaynak == kaynak else y for y in self._kayitlar]

    def onarilan_maske(self) -> np.ndarray:
        """Etkin yamalarin kapsadigi piksellerin bool maskesini dondurur."""
        maske = np.zeros(self._yama_indeks.shape, dtype=bool)
        if not self._kayitlar:
            return maske
        etkin_dizi = np.array([y.durum == "etkin" for y in self._kayitlar], dtype=bool)
        dolu = self._yama_indeks >= 0
        if np.any(dolu):
            maske[dolu] = etkin_dizi[self._yama_indeks[dolu]]
        return maske

    def kapsama_orani(self) -> float:
        """Etkin onarilan piksellerin toplam raster alanina oranini dondurur."""
        if self._yama_indeks.size == 0:
            return 0.0
        return float(np.mean(self.onarilan_maske()))

    def drone_goruntusu(self) -> tuple[np.ndarray, np.ndarray]:
        """Etkin yamalarin yalniz drone pikselleri ve kapladigi alan; taban harita karismaz."""
        return self._rgb, self.onarilan_maske()

    def birlesik(self) -> Raster:
        """Taban haritayi etkin yama pikselleriyle 1.5 m kenar gecisi kullanarak birlestirir."""
        aktif = self.onarilan_maske()
        if not np.any(aktif):
            return Raster(
                rgb=self._taban.rgb.copy(),
                maske=self._taban.maske.copy(),
                x0=self._taban.x0,
                y0=self._taban.y0,
                gsd=self._taban.gsd,
                epsg=self._taban.epsg,
            )

        uzaklik_px = cv2.distanceTransform(aktif.astype(np.uint8), cv2.DIST_L2, 5)
        uzaklik_m = uzaklik_px * float(self._taban.gsd)
        agirlik = np.clip(uzaklik_m / _GECIS_M, 0.0, 1.0).astype(np.float32)
        agirlik = np.where(aktif & (~self._taban.maske), 1.0, agirlik)

        w3 = agirlik[..., None]
        karisim = np.rint(self._rgb.astype(np.float32) * w3 + self._taban.rgb.astype(np.float32) * (1.0 - w3))
        sonuc_rgb = np.where(aktif[..., None], np.clip(karisim, 0, 255).astype(np.uint8), self._taban.rgb)
        sonuc_maske = self._taban.maske | aktif
        return Raster(
            rgb=sonuc_rgb,
            maske=sonuc_maske,
            x0=self._taban.x0,
            y0=self._taban.y0,
            gsd=self._taban.gsd,
            epsg=self._taban.epsg,
        )

    def kaydet(self, klasor: str | Path) -> Path:
        """Onarim katmanini npz ve json dosyalari olarak verilen klasore kaydeder."""
        hedef = Path(klasor)
        hedef.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(hedef / "katman.npz", rgb=self._rgb, yama_indeks=self._yama_indeks)
        meta = {"kayitlar": [asdict(y) for y in self._kayitlar]}
        (hedef / "kayitlar.json").write_text(json.dumps(meta, ensure_ascii=True, indent=2), encoding="utf-8")
        return hedef

    @classmethod
    def yukle(cls, klasor: str | Path, taban: Raster) -> OnarimKatmani:
        """Kaydedilmis npz ve json dosyalarindan onarim katmanini yeniden olusturur."""
        kaynak = Path(klasor)
        with np.load(kaynak / "katman.npz") as veri:
            rgb = veri["rgb"].astype(np.uint8, copy=True)
            yama_indeks = veri["yama_indeks"].astype(np.int32, copy=True)

        if rgb.shape != taban.rgb.shape or yama_indeks.shape != taban.rgb.shape[:2]:
            raise ValueError("Kayitli onarim katmani boyutlari taban raster ile uyusmuyor.")

        meta = json.loads((kaynak / "kayitlar.json").read_text(encoding="utf-8"))
        kayitlar = [
            Yama(
                kaynak=str(k["kaynak"]),
                tarih=str(k["tarih"]),
                pl_m=float(k["pl_m"]),
                konum=(float(k["konum"][0]), float(k["konum"][1])),
                kare_no=int(k["kare_no"]),
                durum=str(k["durum"]),
                piksel=int(k["piksel"]),
            )
            for k in meta["kayitlar"]
        ]

        katman = cls(taban)
        katman._rgb = rgb
        katman._yama_indeks = yama_indeks
        katman._kayitlar = kayitlar
        return katman
