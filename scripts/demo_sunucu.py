"""Canli demo sunucusu: arayuz, paket verileri, onarim kararlari ve canli ucus akisi."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import mimetypes
import os
import queue
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests

_BETIK_DIZINI = Path(__file__).resolve().parent
if str(_BETIK_DIZINI) not in sys.path:
    sys.path.insert(0, str(_BETIK_DIZINI))

# ONNX Runtime'in resmi surumleri kullanim bilgisini Microsoft'a gonderir; kutuphane yuklenmeden kapatilir
os.environ["ORT_DISABLE_TELEMETRY"] = "1"

import onnxruntime as ort  # noqa: E402

import kapali_dongu  # noqa: E402
from yitik import disa_aktar, izgara, neden, resim  # noqa: E402
from yitik.aday import parca_kes  # noqa: E402
from yitik.gorunum import gorunum  # noqa: E402
from yitik.izgara import Raster  # noqa: E402
from yitik.neden import NedenModeli  # noqa: E402
from yitik.onarim import OnarimKatmani  # noqa: E402

_GECERLI_ONARIM_DURUMLARI = frozenset({"onaylandi", "reddedildi", "geri_alindi", "bekliyor"})
_IZINLI_VERI_DOSYALARI = frozenset({"paket.json", "sonuclar.json"})
_IZINLI_VERI_KLASORLERI = frozenset({"harita", "kayit", "kare"})
_AZAMI_GOVDE = 64 * 1024
_AZAMI_KARE = 200
_AZAMI_KUYRUK = 500
_PING_S = 10.0

_ICERIK_TIPLERI = {
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
    ".map": "application/json; charset=utf-8",
}


def _l2_normla(vektorler: np.ndarray) -> np.ndarray:
    """Satir vektorlerini sifir bolme guvenligiyle L2 normalize eder."""
    dizi = np.asarray(vektorler, dtype=np.float32)
    normlar = np.linalg.norm(dizi, axis=-1, keepdims=True)
    return np.where(normlar > 1e-12, dizi / np.maximum(normlar, 1e-12), 0.0).astype(np.float32, copy=False)


def _sonlu_float(deger: Any) -> float | None:
    """Sonlu sayiyi float olarak doner; None veya sonlu olmayan degerde None verir."""
    if deger is None or isinstance(deger, bool):
        return None
    try:
        sayi = float(deger)
    except (TypeError, ValueError):
        return None
    return sayi if math.isfinite(sayi) else None


def _json_metin(nesne: Any) -> str:
    """NaN ve sonsuz degerlere izin vermeden sikisik JSON metni uretir."""
    return json.dumps(nesne, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _icerik_tipi(yol: Path) -> str:
    """Dosya uzantisina gore HTTP Content-Type basligini belirler."""
    ek = yol.suffix.lower()
    if ek in _ICERIK_TIPLERI:
        return _ICERIK_TIPLERI[ek]
    tahmin, _ = mimetypes.guess_type(str(yol))
    return tahmin or "application/octet-stream"


def _atomik_yaz(hedef: Path, icerik: bytes) -> None:
    """Dosyayi ayni klasorde gecici dosyaya yazip atomik olarak degistirir."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici_ad = tempfile.mkstemp(prefix=f".{hedef.name}.", dir=hedef.parent)
    gecici = Path(gecici_ad)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(icerik)
            f.flush()
            os.fsync(f.fileno())
        os.replace(gecici, hedef)
    except BaseException:
        gecici.unlink(missing_ok=True)
        raise


def _klasor_degistir(gecici: Path, hedef: Path) -> None:
    """Gecici klasoru hedef klasorle Windows ve POSIX uyumlu sekilde degistirir."""
    yedek: Path | None = None
    if hedef.exists():
        yedek = hedef.parent / f".{hedef.name}_eski_{uuid.uuid4().hex}"
        os.replace(hedef, yedek)
    try:
        os.replace(gecici, hedef)
    except BaseException:
        if yedek is not None and yedek.exists() and not hedef.exists():
            os.replace(yedek, hedef)
        shutil.rmtree(gecici, ignore_errors=True)
        raise
    if yedek is not None:
        shutil.rmtree(yedek, ignore_errors=True)


def _guvenli_yol(kok: Path, goreli_yol: str) -> Path | None:
    """URL yolunu kok klasor icinde guvenli bicimde cozumler; disari cikarsa None doner."""
    if "\x00" in goreli_yol or "\\" in goreli_yol:
        return None
    parcalar = [p for p in goreli_yol.split("/") if p]
    if any(p in (".", "..") or ":" in p for p in parcalar):
        return None
    kok_cozulmus = kok.resolve()
    hedef = (kok_cozulmus.joinpath(*parcalar) if parcalar else kok_cozulmus).resolve()
    if not hedef.is_relative_to(kok_cozulmus):
        return None
    return hedef


class DinoOnnx:
    """DINOv2 ONNX tanimlayicisi; ilk cagirda 4 is parcacigiyla yuklenir."""

    def __init__(self, model_yolu: str | Path, yigin_boyutu: int = 8) -> None:
        self._yol = Path(model_yolu)
        self._yigin = max(1, int(yigin_boyutu))
        self._oturum: ort.InferenceSession | None = None
        self._girdi_adi: str = "goruntu"
        self._kilit = threading.Lock()
        self._ort = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 1, 3)
        self._std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 1, 3)

    def _oturum_al(self) -> ort.InferenceSession:
        if self._oturum is None:
            with self._kilit:
                if self._oturum is None:
                    ayar = ort.SessionOptions()
                    ayar.intra_op_num_threads = 4
                    ayar.inter_op_num_threads = 1
                    self._oturum = ort.InferenceSession(
                        str(self._yol),
                        sess_options=ayar,
                        providers=["CPUExecutionProvider"],
                    )
                    self._girdi_adi = self._oturum.get_inputs()[0].name
        return self._oturum

    def tanimla(self, goruntuler: Sequence[np.ndarray]) -> np.ndarray:
        """RGB uint8 parca listesi icin (n, 768) float32 L2 normlu tanimlayici uretir."""
        if not goruntuler:
            return np.empty((0, 768), dtype=np.float32)
        oturum = self._oturum_al()
        parcalar: list[np.ndarray] = []
        for bas in range(0, len(goruntuler), self._yigin):
            grup = goruntuler[bas : bas + self._yigin]
            hazir = []
            for g in grup:
                kucuk = cv2.resize(g, (224, 224), interpolation=cv2.INTER_AREA)
                norm = (kucuk.astype(np.float32) / 255.0 - self._ort) / self._std
                hazir.append(np.transpose(norm, (2, 0, 1)))
            girdi = np.ascontiguousarray(np.stack(hazir, axis=0), dtype=np.float32)
            cikti = oturum.run(None, {self._girdi_adi: girdi})[0]
            parcalar.append(_l2_normla(np.asarray(cikti, dtype=np.float32)))
        return np.concatenate(parcalar, axis=0)

    def __call__(self, goruntuler: Sequence[np.ndarray]) -> np.ndarray:
        return self.tanimla(goruntuler)


class OnarimHatasi(Exception):
    """HTTP durum kodu tasiyan onarim islem hatasi."""

    def __init__(self, kod: int, mesaj: str) -> None:
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj


class Onarimlar:
    """Onarim kararlarini kalici olarak yonetir ve onayli bolgeler icin motor haritasini kurar."""

    def __init__(
        self,
        paket: str | Path,
        motor_harita: str | Path,
        tanimla: Callable[[Sequence[np.ndarray]], np.ndarray],
    ) -> None:
        self._paket = Path(paket)
        self._motor_harita = Path(motor_harita)
        self._motor_harita.mkdir(parents=True, exist_ok=True)
        self._tanimla = tanimla
        self._kilit = threading.Lock()
        self._hazirla_kilit = threading.Lock()
        self._durum_yolu = self._motor_harita / "durum.json"
        paket_ham = (self._paket / "paket.json").read_bytes()
        # Ortak alanda baska bolgenin resmi kalmis olabilir; ad pakete ozel
        self._onarilmis_jpg = self._motor_harita / f"onarilmis-{hashlib.sha256(paket_ham).hexdigest()[:12]}.jpg"
        self._hazir_kume: frozenset[int] | None = None
        self.guncel_harita: Raster | None = None  # son kurulan onarilmis harita

        paket_veri = json.loads(paket_ham)
        self._liste: list[dict[str, Any]] = copy.deepcopy(paket_veri.get("onarimlar", []))
        self._durumu_yukle()

        # PAKET salt okunur oldugu icin raster ve eski dizin ilk hazirla() cagrisinda onbellege alinir
        self._taban: Raster | None = None
        self._birlesik: Raster | None = None
        self._drone_rgb: np.ndarray | None = None
        self._drone_maske: np.ndarray | None = None
        self._etiket: np.ndarray | None = None
        self._eski_ustveri: dict[str, Any] | None = None
        self._merkezler: np.ndarray | None = None
        self._eski_tanimlar: np.ndarray | None = None
        self._eski_jpg_boyut: tuple[int, int] | None = None

    def _durumu_yukle(self) -> None:
        if not self._durum_yolu.is_file():
            return
        kayitli = json.loads(self._durum_yolu.read_text(encoding="utf-8"))
        harita = {o["id"]: o for o in kayitli if isinstance(o, dict) and "id" in o}
        for o in self._liste:
            k = harita.get(o["id"])
            ayni_yer = k is not None and k.get("kose") == o.get("kose")  # kimlikler her pakette o1'den baslar
            if ayni_yer and k.get("durum") in _GECERLI_ONARIM_DURUMLARI:
                o["durum"] = k["durum"]
                o["zaman"] = k.get("zaman")

    def _durumu_kaydet_kilitsiz(self) -> None:
        veri = json.dumps(self._liste, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
        _atomik_yaz(self._durum_yolu, veri)

    def listele(self) -> list[dict[str, Any]]:
        """Tum onarim kayitlarinin kopyasini doner."""
        with self._kilit:
            return copy.deepcopy(self._liste)

    def onayli_var_mi(self) -> bool:
        """En az bir onarimin onayli olup olmadigini doner."""
        with self._kilit:
            return any(o["durum"] == "onaylandi" for o in self._liste)

    def onayli_kodlar(self) -> frozenset[int]:
        """Onayli onarimlarin bolgeler.npz icindeki 1 tabanli etiket kodlarini doner."""
        with self._kilit:
            return frozenset(i + 1 for i, o in enumerate(self._liste) if o["durum"] == "onaylandi")

    def onarilmis_goruntu_yolu(self) -> Path:
        """Onayli bolge varsa onarilmis haritanin resmini, yoksa PAKET/harita/eski.jpg yolunu doner."""
        onarilmis_jpg = self._onarilmis_jpg
        if self.onayli_var_mi() and onarilmis_jpg.is_file():
            return onarilmis_jpg
        return self._paket / "harita" / "eski.jpg"

    def karar_ver(self, onarim_id: str, durum: Any, ucus_onarilmis_aktif: bool = False) -> list[dict[str, Any]]:
        """Tek bir onarimin durumunu dogrular, gunceller ve atomik olarak kaydeder."""
        if ucus_onarilmis_aktif:
            raise OnarimHatasi(409, "Onarılmış haritada uçuş sürerken onarım kararı değiştirilemez.")
        if not isinstance(durum, str) or durum not in _GECERLI_ONARIM_DURUMLARI:
            raise OnarimHatasi(400, "Geçersiz onarım durumu.")

        with self._kilit:
            hedef = next((o for o in self._liste if o["id"] == onarim_id), None)
            if hedef is None:
                raise OnarimHatasi(404, "Onarım bulunamadı.")
            if durum == "geri_alindi" and hedef["durum"] != "onaylandi":
                raise OnarimHatasi(409, "Yalnızca onaylanmış bir onarım geri alınabilir.")
            hedef["durum"] = durum
            hedef["zaman"] = datetime.now(UTC).isoformat().replace("+00:00", "Z")
            self._durumu_kaydet_kilitsiz()
            return copy.deepcopy(self._liste)

    def _kaynaklari_yukle(self) -> None:
        if self._taban is not None:
            return
        self._taban = izgara.oku(self._paket / "taban.tif")
        katman = OnarimKatmani.yukle(self._paket / "katman", self._taban)
        self._birlesik = katman.birlesik()
        self._drone_rgb, self._drone_maske = katman.drone_goruntusu()
        with np.load(self._paket / "bolgeler.npz") as veri:
            self._etiket = np.asarray(veri["etiket"], dtype=np.int16)

        eski_klasor = self._paket / "motor" / "eski"
        self._eski_ustveri = json.loads((eski_klasor / "harita.json").read_text(encoding="utf-8"))
        self._merkezler = np.fromfile(eski_klasor / "merkezler.bin", dtype="<f8").reshape(-1, 2)
        self._eski_tanimlar = np.fromfile(eski_klasor / "tanimlar.bin", dtype="<f4").reshape(-1, 768)

        eski_jpg = resim.oku(self._paket / "harita" / "eski.jpg")
        self._eski_jpg_boyut = (eski_jpg.shape[1], eski_jpg.shape[0])

    def alanlar(self) -> dict[str, Any]:
        """Butun degisen alanlar ve kararlari (GeoJSON)."""
        with self._hazirla_kilit:
            self._kaynaklari_yukle()
        assert self._etiket is not None and self._taban is not None
        return disa_aktar.alanlar_geojson(self.listele(), self._etiket, self._taban)

    def onayli_drone(self) -> Raster:
        """Onaylanan alanlarin yalniz drone pikselleri; uydu goruntusu karismaz."""
        kodlar = self.onayli_kodlar()
        if not kodlar:
            raise OnarimHatasi(409, "Önce en az bir onarımı onaylayın.")
        with self._hazirla_kilit:
            self._kaynaklari_yukle()
        assert self._etiket is not None and self._taban is not None
        assert self._drone_rgb is not None and self._drone_maske is not None
        secili = np.isin(self._etiket, list(kodlar)) & self._drone_maske
        return disa_aktar.drone_kirp(self._drone_rgb, secili, self._taban)

    def onayli_drone_bilgisi(self) -> dict[str, Any]:
        """onayli_drone goruntusunun yanindaki kunye."""
        paket = json.loads((self._paket / "paket.json").read_text(encoding="utf-8"))
        tarih = max((o["ucusTarihi"] for o in self.listele() if o["durum"] == "onaylandi"), default="")
        drone_atif = next((a for a in paket.get("atif", []) if "drone" in a.lower()), "")
        return disa_aktar.goruntu_bilgisi(self.onayli_drone(), paket["bolge"], tarih, drone_atif)

    def hazirla(self) -> Path:
        """Mevcut onayli bolgeler icin DIR/onarilmis/ klasorunu ve onarilmis haritanin resmini kurar."""
        with self._hazirla_kilit:
            kodlar = self.onayli_kodlar()
            hedef_klasor = self._motor_harita / "onarilmis"
            onarilmis_jpg = self._onarilmis_jpg
            if self._hazir_kume == kodlar and (hedef_klasor / "harita.png").is_file() and onarilmis_jpg.is_file():
                return hedef_klasor

            self._kaynaklari_yukle()
            assert self._taban is not None
            assert self._birlesik is not None
            assert self._etiket is not None
            assert self._eski_ustveri is not None
            assert self._merkezler is not None
            assert self._eski_tanimlar is not None
            assert self._eski_jpg_boyut is not None

            taban = self._taban
            birlesik = self._birlesik
            if kodlar:
                secili = np.isin(self._etiket, list(kodlar))
                rgb = np.where(secili[..., None], birlesik.rgb, taban.rgb)
                maske = np.where(secili, birlesik.maske, taban.maske)
            else:
                rgb = taban.rgb.copy()
                maske = taban.maske.copy()

            yeni_raster = Raster(
                rgb=rgb,
                maske=maske,
                x0=taban.x0,
                y0=taban.y0,
                gsd=taban.gsd,
                epsg=taban.epsg,
            )

            degisti = np.any(rgb != taban.rgb, axis=2) | (maske != taban.maske)
            parca_m = float(self._eski_ustveri["parca_m"])
            dizin_gsd = float(self._eski_ustveri["dizin_gsd"])
            tanimlar = self._eski_tanimlar.copy()

            if np.any(degisti) and len(self._merkezler) > 0:
                h, w = degisti.shape
                integral = cv2.integral(degisti.astype(np.uint8))
                yari = parca_m / 2.0
                dokunanlar: list[int] = []
                for i, (ce, cn) in enumerate(self._merkezler):
                    c0 = max(0, min(w, int(math.floor((ce - yari - taban.x0) / taban.gsd))))
                    c1 = max(c0, min(w, int(math.ceil((ce + yari - taban.x0) / taban.gsd))))
                    r0 = max(0, min(h, int(math.floor((taban.y0 - (cn + yari)) / taban.gsd))))
                    r1 = max(r0, min(h, int(math.ceil((taban.y0 - (cn - yari)) / taban.gsd))))
                    if int(integral[r1, c1] - integral[r0, c1] - integral[r1, c0] + integral[r0, c0]) > 0:
                        dokunanlar.append(i)
                if dokunanlar:
                    parcalar = [parca_kes(yeni_raster, self._merkezler[i], parca_m, dizin_gsd)[0] for i in dokunanlar]
                    yeni_t = _l2_normla(self._tanimla(parcalar))
                    tanimlar[dokunanlar] = yeni_t

            gecici_klasor = Path(tempfile.mkdtemp(prefix=".onarilmis_", dir=self._motor_harita))
            try:
                yaz_rgb = rgb.copy()
                yaz_rgb[~maske] = 0
                bgr = cv2.cvtColor(yaz_rgb, cv2.COLOR_RGB2BGR)
                resim.yaz(gecici_klasor / "harita.png", bgr)
                resim.yaz(gecici_klasor / "maske.png", maske.astype(np.uint8) * 255)
                (gecici_klasor / "harita.json").write_text(
                    json.dumps(self._eski_ustveri, indent=2),
                    encoding="utf-8",
                )
                np.ascontiguousarray(self._merkezler, dtype="<f8").tofile(gecici_klasor / "merkezler.bin")
                np.ascontiguousarray(tanimlar.reshape(-1, 768), dtype="<f4").tofile(gecici_klasor / "tanimlar.bin")
                gecici_klasor.chmod(0o755)  # mkdtemp 0700 acar; motor baska kullaniciyla calisir
                _klasor_degistir(gecici_klasor, hedef_klasor)
            except BaseException:
                shutil.rmtree(gecici_klasor, ignore_errors=True)
                raise

            ew, eh = self._eski_jpg_boyut
            inter = cv2.INTER_AREA if (ew < bgr.shape[1] or eh < bgr.shape[0]) else cv2.INTER_LINEAR
            kucuk_bgr = (
                bgr if (bgr.shape[1] == ew and bgr.shape[0] == eh) else cv2.resize(bgr, (ew, eh), interpolation=inter)
            )
            ok, kodlu = cv2.imencode(".jpg", kucuk_bgr, [cv2.IMWRITE_JPEG_QUALITY, 88])
            if not ok:
                raise RuntimeError("onarilmis.jpg kodlanamadi")
            _atomik_yaz(onarilmis_jpg, kodlu.tobytes())

            self.guncel_harita = yeni_raster
            self._hazir_kume = kodlar
            return hedef_klasor


def adim_cevir(
    adim: kapali_dongu.Adim,
    no: int,
    onceki_tahmin: Sequence[float] | np.ndarray | None,
    taban: Raster | None,
    neden_modeli: NedenModeli | None,
    kare_yolu: str | None,
    gps: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """kapali_dongu.Adim nesnesini arayuzun bekledigi Adim sozlugune cevirir."""
    olcum_c = adim.cevap.get("olcum", {})
    adaylar = olcum_c.get("adaylar") or []

    konum_ham = olcum_c.get("konum")
    konum: list[float] | None = None
    if isinstance(konum_ham, dict):
        ke, kn = _sonlu_float(konum_ham.get("e")), _sonlu_float(konum_ham.get("n"))
        if ke is not None and kn is not None:
            konum = [round(ke, 2), round(kn, 2)]
    elif isinstance(konum_ham, (list, tuple)) and len(konum_ham) >= 2:
        ke, kn = _sonlu_float(konum_ham[0]), _sonlu_float(konum_ham[1])
        if ke is not None and kn is not None:
            konum = [round(ke, 2), round(kn, 2)]

    sinir_ham = _sonlu_float(olcum_c.get("pl_m"))
    sinir = round(sinir_ham, 2) if sinir_ham is not None else None

    olasilik_ham = _sonlu_float(olcum_c.get("p"))
    olasilik = round(olasilik_ham, 4) if olasilik_ham is not None else 0.0

    sure_ham = _sonlu_float(olcum_c.get("sure_ms"))
    sure_ms = round(sure_ham, 2) if sure_ham is not None else None

    eslesme = max((int(a["konum"]["ic"]) for a in adaylar if a.get("konum") is not None), default=0)

    gercek = [round(float(adim.kayit["gercek"][0]), 2), round(float(adim.kayit["gercek"][1]), 2)]
    tahmin = [round(float(adim.kayit["tahmin"][0]), 2), round(float(adim.kayit["tahmin"][1]), 2)]
    std_ham = _sonlu_float(adim.kayit.get("std"))
    std = round(std_ham, 2) if std_ham is not None else 0.0
    yon = round(math.degrees(float(adim.olcum["yaw"])) % 360.0, 2) % 360.0

    kalan_ham = _sonlu_float(adim.cevap.get("filtre", {}).get("kalan_yol_m"))
    kalan_yol = round(kalan_ham) if kalan_ham is not None else None

    nedenler: dict[str, float] = {}
    neden_sonuc: str | None = None
    if (sinir is None or sinir > 25.0) and neden_modeli is not None and neden_modeli.kullanilir:
        baz = tahmin if onceki_tahmin is None else onceki_tahmin
        on_e = float(baz[0]) + float(adim.olcum["artim_e"])
        on_n = float(baz[1]) + float(adim.olcum["artim_n"])
        kare_gor = gorunum(adim.kare)

        konumlu = [a for a in adaylar if a.get("konum") is not None]
        harita_gor: dict[str, float] | None = None
        if konumlu and taban is not None:
            en = max(konumlu, key=lambda a: (a["konum"]["ic"], -a["konum"]["rms"]))
            parca, _, _ = parca_kes(taban, (en["konum"]["e"], en["konum"]["n"]), 130.0, 0.6)
            harita_gor = gorunum(parca)

        x = neden.girdi(
            adaylar,
            {"yaw": float(adim.olcum["yaw"]), "h": float(adim.olcum["h"]), "on_e": on_e, "on_n": on_n},
            kare_gor,
            harita_gor,
        )
        olas = neden_modeli.olasilik(x)
        nedenler = {k: round(float(v), 3) for k, v in olas.items()}
        if olas:
            en_sinif, en_p = max(olas.items(), key=lambda kv: kv[1])
            if en_p >= 0.4:
                neden_sonuc = en_sinif

    return {
        "no": int(no),
        "gercek": gercek,
        "tahmin": tahmin,
        "std": std,
        "kalanYol": kalan_yol,
        "gps": gps,
        "yon": yon,
        "konum": konum,
        "sinir": sinir,
        "olasilik": olasilik,
        "eslesme": eslesme,
        "neden": neden_sonuc,
        "nedenler": nedenler,
        "sureMs": sure_ms,
        "kare": kare_yolu,
    }


def _kare_jpeg(rgb: np.ndarray, genislik: int = 480) -> bytes:
    """RGB kareyi verilen genislikte JPEG baytlarina kodlar."""
    h, w = rgb.shape[:2]
    yeni_h = max(1, int(round(h * genislik / max(1, w))))
    kucuk = cv2.resize(rgb, (genislik, yeni_h), interpolation=cv2.INTER_AREA)
    bgr = cv2.cvtColor(kucuk, cv2.COLOR_RGB2BGR)
    ok, veri = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        raise RuntimeError("Kare JPEG kodlanamadi")
    return veri.tobytes()


class UcusHatasi(Exception):
    """HTTP durum kodu tasiyan ucus yonetimi hatasi."""

    def __init__(self, kod: int, mesaj: str) -> None:
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj


class UcusYoneticisi:
    """Tek canli ucusu arka plan is parcaciginda yurutur ve SSE abonelerine yayinlar."""

    def __init__(
        self,
        paket: str | Path,
        onarimlar: Onarimlar,
        motor_adresi: str,
        hiz: float = 1.0,
        motor_fabrikasi: Callable[[str], Any] | None = None,
        motor_saglik: Callable[[], bool] | None = None,
    ) -> None:
        self._paket = Path(paket)
        self._onarimlar = onarimlar
        self._motor_adresi = motor_adresi.rstrip("/")
        self._hiz = max(0.01, float(hiz))
        self._motor_fabrikasi = motor_fabrikasi or (
            lambda harita_id: kapali_dongu.Sunucu(self._motor_adresi, harita_id)
        )
        self._motor_saglik = motor_saglik or self._varsayilan_motor_saglik

        paket_veri = json.loads((self._paket / "paket.json").read_text(encoding="utf-8"))
        self._haritalar: dict[str, dict[str, Any]] = paket_veri.get("haritalar", {})

        neden_yolu = self._paket / "neden.json"
        self._neden_modeli: NedenModeli | None = NedenModeli.oku(neden_yolu) if neden_yolu.is_file() else None

        self._kilit = threading.Lock()
        self._hal: str = "bos"
        self._aktif_harita: str | None = None
        self._kayit: dict[str, Any] | None = None
        self._sayac = 0
        self._dur_olayi = threading.Event()
        self._is_parcacigi: threading.Thread | None = None
        self._kareler: dict[int, bytes] = {}
        self._kare_sirasi: list[int] = []
        self._aboneler: set[queue.Queue[dict[str, Any] | None]] = set()

        self._drone: Raster | None = None
        self._alan: np.ndarray | None = None
        self._bilgi: dict[str, Any] | None = None
        self._taban: Raster | None = None

    def _varsayilan_motor_saglik(self) -> bool:
        try:
            r = requests.get(f"{self._motor_adresi}/saglik", timeout=3.0)
            return r.ok
        except requests.RequestException:
            return False

    def motor_hazir_mi(self) -> bool:
        """Konum motorunun erisilebilir olup olmadigini kontrol eder."""
        try:
            return bool(self._motor_saglik())
        except Exception:
            return False

    def onarilmis_ucuyor_mu(self) -> bool:
        """Onarilmis harita uzerinde aktif ucus olup olmadigini doner."""
        with self._kilit:
            return self._hal == "ucuyor" and self._aktif_harita == "onarilmis"

    def _ucus_verisini_yukle(self) -> tuple[Raster, dict[str, Any], Raster]:
        if self._drone is None:
            self._alan = kapali_dongu.alan_oku(self._paket / "ucus")
            self._drone = izgara.oku(self._paket / "ucus" / "drone.tif")
            self._bilgi = json.loads((self._paket / "ucus" / "bilgi.json").read_text(encoding="utf-8"))
            self._taban = izgara.oku(self._paket / "taban.tif")
        assert self._bilgi is not None
        assert self._taban is not None
        return self._drone, self._bilgi, self._taban

    def _kayit_kopya_kilitsiz(self) -> dict[str, Any] | None:
        if self._kayit is None:
            return None
        k = dict(self._kayit)
        k["adimlar"] = list(self._kayit["adimlar"])
        return k

    def _yayinla_kilitsiz(self, mesaj: dict[str, Any]) -> None:
        for q in list(self._aboneler):
            try:
                q.put_nowait(mesaj)
            except queue.Full:
                try:
                    q.get_nowait()
                    q.put_nowait(mesaj)
                except (queue.Empty, queue.Full):
                    pass

    def abone_ol(self) -> tuple[dict[str, Any], queue.Queue[dict[str, Any] | None]]:
        """Anlik durum goruntusunu ve yeni mesaj kuyrugunu tek kilit altinda dondurur."""
        kuyruk: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=_AZAMI_KUYRUK)
        with self._kilit:
            anlik = {"tur": "durum", "hal": self._hal, "kayit": self._kayit_kopya_kilitsiz()}
            self._aboneler.add(kuyruk)
        return anlik, kuyruk

    def abonelikten_cik(self, kuyruk: queue.Queue[dict[str, Any] | None]) -> None:
        """SSE istemcisini abone kumesinden cikarir."""
        with self._kilit:
            self._aboneler.discard(kuyruk)

    def kare_al(self, no: int) -> bytes | None:
        """Bellekteki JPEG kareyi doner; yoksa None."""
        with self._kilit:
            return self._kareler.get(no)

    def baslat(self, harita_id: Any, gps: Any = "yok") -> str:
        """Yeni bir canli ucusu arka planda baslatir ve ucus kimligini doner."""
        if not isinstance(harita_id, str) or harita_id not in ("eski", "onarilmis") or harita_id not in self._haritalar:
            raise UcusHatasi(400, "Bilinmeyen harita.")
        if gps not in kapali_dongu.GPS_SENARYOLARI:
            raise UcusHatasi(400, "Bilinmeyen uydu konumu seçeneği.")
        if harita_id == "onarilmis" and not self._onarimlar.onayli_var_mi():
            raise UcusHatasi(409, "Önce en az bir onarımı onaylayın.")

        with self._kilit:
            if self._hal == "ucuyor":
                raise UcusHatasi(409, "Zaten devam eden bir uçuş var.")

        if not self.motor_hazir_mi():
            raise UcusHatasi(502, "Konum motoruna ulaşılamıyor. Motorun çalıştığını doğrulayın.")

        with self._kilit:
            if self._hal == "ucuyor":
                raise UcusHatasi(409, "Zaten devam eden bir uçuş var.")
            self._sayac += 1
            ucus_id = f"canli-{self._sayac}"
            self._hal = "ucuyor"
            self._aktif_harita = harita_id
            self._kayit = None
            self._kareler.clear()
            self._kare_sirasi.clear()
            self._dur_olayi = threading.Event()
            dur_olayi = self._dur_olayi
            t = threading.Thread(target=self._yurut, args=(ucus_id, harita_id, gps, dur_olayi), daemon=True)
            self._is_parcacigi = t
            # Harita yuklenmesi saniyeler surer; ekran bu sirada bekleme durumuna gecsin
            self._yayinla_kilitsiz({"tur": "durum", "hal": "ucuyor", "kayit": None})
            t.start()
        return ucus_id

    def durdur(self) -> None:
        """Devam eden ucusu durdurmak icin isaret verir (idempotent)."""
        with self._kilit:
            self._dur_olayi.set()

    def kapat(self) -> None:
        """Sunucu kapanirken ucusu durdurur ve tum SSE abonelerini uyandirir."""
        with self._kilit:
            self._dur_olayi.set()
            for q in list(self._aboneler):
                try:
                    q.put_nowait(None)
                except queue.Full:
                    pass

    def _yurut(self, ucus_id: str, harita_id: str, gps: str, dur_olayi: threading.Event) -> None:
        son_durum = "sure_bitti"
        try:
            if harita_id == "onarilmis":
                self._onarimlar.hazirla()
            if dur_olayi.is_set():
                son_durum = "durduruldu"
                return

            drone, bilgi, taban = self._ucus_verisini_yukle()
            if harita_id == "onarilmis" and self._onarimlar.guncel_harita is not None:
                taban = self._onarimlar.guncel_harita
            motor = self._motor_fabrikasi(harita_id)
            harita_adi = self._haritalar.get(harita_id, {}).get("ad", harita_id)
            olaylar = kapali_dongu.ucus(motor, drone, bilgi["halkalar"], bilgi["cift"], 0, alan=self._alan)

            gps_benzetimi = kapali_dongu.GpsBenzetimi(gps, 0)
            adim_no = 0
            onceki_tahmin: Sequence[float] | None = None
            aralik = 1.0 / self._hiz
            son_zaman = 0.0

            for olay in olaylar:
                if dur_olayi.is_set():
                    son_durum = "durduruldu"
                    break
                if isinstance(olay, dict):
                    if "rota" in olay:
                        rota = olay["rota"]
                        onceki_tahmin = rota[0] if rota else None
                        yeni_kayit = {
                            "id": ucus_id,
                            "ad": f"Canlı uçuş ({harita_adi})",
                            "aciklama": f"{harita_adi} üzerinde canlı uçuş.",
                            "haritaId": harita_id,
                            "durum": "sure_bitti",
                            "rota": rota,
                            "adimlar": [],
                        }
                        with self._kilit:
                            self._kayit = yeni_kayit
                            self._yayinla_kilitsiz(
                                {"tur": "durum", "hal": "ucuyor", "kayit": self._kayit_kopya_kilitsiz()}
                            )
                    elif "durum" in olay:
                        son_durum = str(olay["durum"])
                    continue

                if son_zaman > 0.0:
                    kalan = aralik - (time.monotonic() - son_zaman)
                    if kalan > 0.0 and dur_olayi.wait(kalan):
                        son_durum = "durduruldu"
                        break

                jpg = _kare_jpeg(olay.kare, 480)
                kare_yolu = f"/api/kare/{adim_no}.jpg"
                k = olay.kayit
                gps_kare = gps_benzetimi.kare(k["gercek"], k["tahmin"], k["std"])
                adim_sozluk = adim_cevir(olay, adim_no, onceki_tahmin, taban, self._neden_modeli, kare_yolu, gps_kare)
                onceki_tahmin = adim_sozluk["tahmin"]

                with self._kilit:
                    self._kareler[adim_no] = jpg
                    self._kare_sirasi.append(adim_no)
                    if len(self._kare_sirasi) > _AZAMI_KARE:
                        eski_no = self._kare_sirasi.pop(0)
                        self._kareler.pop(eski_no, None)
                    if self._kayit is not None:
                        self._kayit["adimlar"].append(adim_sozluk)
                    self._yayinla_kilitsiz({"tur": "adim", "adim": adim_sozluk})

                son_zaman = time.monotonic()
                adim_no += 1
        except Exception as exc:
            print(f"Canli ucus hatasi ({ucus_id}): {exc}", file=sys.stderr, flush=True)
            son_durum = "motor_koptu"
        finally:
            with self._kilit:
                self._hal = "bitti"
                self._aktif_harita = None
                if self._kayit is not None:
                    self._kayit["durum"] = son_durum
                self._yayinla_kilitsiz({"tur": "bitti", "durum": son_durum})


def _host_normla(netloc: str, sema: str) -> str:
    """Host:port metnini kucuk harfe cevirip varsayilan portu temizler."""
    metin = netloc.strip().lower()
    if sema == "http" and metin.endswith(":80"):
        return metin[:-3]
    if sema == "https" and metin.endswith(":443"):
        return metin[:-4]
    return metin


class DemoSunucu(ThreadingHTTPServer):
    """Demo durumunu tasiyan cok is parcacikli HTTP/1.1 sunucusu."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        adres: tuple[str, int],
        paket: Path,
        arayuz: Path,
        onarimlar: Onarimlar,
        ucus: UcusYoneticisi,
    ) -> None:
        self.paket = paket.resolve()
        self.arayuz = arayuz.resolve()
        self.onarimlar = onarimlar
        self.ucus = ucus
        super().__init__(adres, DemoIsleyici)


class DemoIsleyici(BaseHTTPRequestHandler):
    """Statik arayuz, paket verileri, onarim API'si ve SSE akisini sunan isleyici."""

    protocol_version = "HTTP/1.1"
    server: DemoSunucu

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _origin_uygun_mu(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        host = self.headers.get("Host")
        if not host:
            return False
        parca = urllib.parse.urlsplit(origin)
        if parca.scheme not in ("http", "https") or not parca.netloc:
            return False
        return _host_normla(parca.netloc, parca.scheme) == _host_normla(host, parca.scheme)

    def _json_gonder(self, kod: int, nesne: Any, baslik_yalniz: bool = False) -> None:
        govde = _json_metin(nesne).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        if not baslik_yalniz:
            self.wfile.write(govde)

    def _hata_gonder(self, kod: int, mesaj: str, baslik_yalniz: bool = False) -> None:
        self._json_gonder(kod, {"hata": mesaj}, baslik_yalniz=baslik_yalniz)

    def _bayt_gonder(
        self,
        kod: int,
        govde: bytes,
        tip: str,
        onbellek: str | None = None,
        baslik_yalniz: bool = False,
        ek_basliklar: dict[str, str] | None = None,
    ) -> None:
        self.send_response(kod)
        self.send_header("Content-Type", tip)
        for ad, deger in (ek_basliklar or {}).items():
            self.send_header(ad, deger)
        if onbellek:
            self.send_header("Cache-Control", onbellek)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        if not baslik_yalniz:
            self.wfile.write(govde)

    def _dosya_gonder(
        self,
        yol: Path,
        kod: int = 200,
        onbellek: str | None = None,
        baslik_yalniz: bool = False,
    ) -> None:
        if not yol.is_file():
            self._404_gonder(baslik_yalniz)
            return
        govde = yol.read_bytes()
        self._bayt_gonder(kod, govde, _icerik_tipi(yol), onbellek=onbellek, baslik_yalniz=baslik_yalniz)

    def _404_gonder(self, baslik_yalniz: bool = False) -> None:
        sayfa = self.server.arayuz / "404.html"
        if sayfa.is_file():
            govde = sayfa.read_bytes()
            self._bayt_gonder(404, govde, "text/html; charset=utf-8", baslik_yalniz=baslik_yalniz)
        else:
            self._bayt_gonder(404, b"Bulunamadi", "text/plain; charset=utf-8", baslik_yalniz=baslik_yalniz)

    def _json_govde_oku(self) -> tuple[dict[str, Any] | None, tuple[int, str] | None]:
        uzunluk_ham = self.headers.get("Content-Length")
        if uzunluk_ham is None:
            return {}, None
        try:
            uzunluk = int(uzunluk_ham)
        except ValueError:
            return None, (400, "Geçersiz içerik uzunluğu.")
        if uzunluk < 0:
            return None, (400, "Geçersiz içerik uzunluğu.")
        if uzunluk > _AZAMI_GOVDE:
            return None, (413, "İstek gövdesi 64 KB sınırını aşıyor.")
        if uzunluk == 0:
            return {}, None
        ham = self.rfile.read(uzunluk)
        try:
            veri = json.loads(ham.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, (400, "Geçersiz JSON gövdesi.")
        if not isinstance(veri, dict):
            return None, (400, "JSON gövdesi nesne olmalıdır.")
        return veri, None

    def _veri_dosyasi_bul(self, yol: str) -> Path | None:
        goreli = yol[len("/veri/") :]
        if goreli == "harita/onarilmis.jpg":
            return self.server.onarimlar.onarilmis_goruntu_yolu()
        hedef = _guvenli_yol(self.server.paket, goreli)
        if hedef is None:
            return None
        try:
            parcalar = hedef.relative_to(self.server.paket).parts
        except ValueError:
            return None
        if not parcalar:
            return None
        if len(parcalar) == 1 and parcalar[0] in _IZINLI_VERI_DOSYALARI:
            return hedef if hedef.is_file() else None
        if len(parcalar) >= 2 and parcalar[0] in _IZINLI_VERI_KLASORLERI:
            return hedef if hedef.is_file() else None
        return None

    def _arayuz_dosyasi_bul(self, yol: str) -> Path | None:
        goreli = yol.lstrip("/")
        hedef = _guvenli_yol(self.server.arayuz, goreli)
        if hedef is None:
            return None
        if hedef.is_dir():
            dizin_sayfa = hedef / "index.html"
            return dizin_sayfa if dizin_sayfa.is_file() else None
        if hedef.is_file():
            return hedef
        return None

    def _akis_sun(self) -> None:
        self.close_connection = True
        anlik, kuyruk = self.server.ucus.abone_ol()

        def parca_yaz(veri: bytes) -> None:
            self.wfile.write(f"{len(veri):x}\r\n".encode() + veri + b"\r\n")
            self.wfile.flush()

        try:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Connection", "close")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            parca_yaz(f"data: {_json_metin(anlik)}\n\n".encode())

            while True:
                try:
                    mesaj = kuyruk.get(timeout=_PING_S)
                except queue.Empty:
                    parca_yaz(b": ping\n\n")
                    continue
                if mesaj is None:
                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
                    break
                parca_yaz(f"data: {_json_metin(mesaj)}\n\n".encode())
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            self.server.ucus.abonelikten_cik(kuyruk)

    def _disa_aktar(self, ad: str, baslik_yalniz: bool) -> None:
        o = self.server.onarimlar
        ureticiler: dict[str, tuple[str, Callable[[], bytes]]] = {
            "degisen-alanlar.geojson": ("application/geo+json", lambda: _json_metin(o.alanlar()).encode()),
            "onarim.tif": ("image/tiff", lambda: disa_aktar.cog_bayt(o.onayli_drone())),
            "onarim.json": ("application/json", lambda: _json_metin(o.onayli_drone_bilgisi()).encode()),
        }
        if ad not in ureticiler:
            self._hata_gonder(404, "Dosya bulunamadı.", baslik_yalniz=baslik_yalniz)
            return
        tip, uret = ureticiler[ad]
        try:
            veri = uret()
        except OnarimHatasi as exc:
            self._hata_gonder(exc.kod, exc.mesaj, baslik_yalniz=baslik_yalniz)
            return
        ek = {"Content-Disposition": f'attachment; filename="{ad}"'}
        self._bayt_gonder(200, veri, tip, onbellek="no-store", baslik_yalniz=baslik_yalniz, ek_basliklar=ek)

    def _get_veya_head(self, baslik_yalniz: bool) -> None:
        ham_yol = urllib.parse.urlsplit(self.path).path
        yol = urllib.parse.unquote(ham_yol)

        if yol == "/api/saglik":
            self._json_gonder(200, {"durum": "hazir", "motor": self.server.ucus.motor_hazir_mi()}, baslik_yalniz)
            return
        if yol == "/api/onarimlar":
            self._json_gonder(200, self.server.onarimlar.listele(), baslik_yalniz)
            return
        if yol.startswith("/api/disa-aktar/"):
            self._disa_aktar(yol.removeprefix("/api/disa-aktar/"), baslik_yalniz)
            return
        if yol == "/api/akis":
            if baslik_yalniz:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self._akis_sun()
            return
        if yol.startswith("/api/kare/") and yol.endswith(".jpg"):
            no_metin = yol[len("/api/kare/") : -len(".jpg")]
            if no_metin.isdigit():
                veri = self.server.ucus.kare_al(int(no_metin))
                if veri is not None:
                    self._bayt_gonder(200, veri, "image/jpeg", onbellek="no-store", baslik_yalniz=baslik_yalniz)
                    return
            self._hata_gonder(404, "Kare bulunamadı.", baslik_yalniz=baslik_yalniz)
            return
        if yol.startswith("/api/"):
            self._hata_gonder(404, "Uç nokta bulunamadı.", baslik_yalniz=baslik_yalniz)
            return

        if yol.startswith("/veri/"):
            hedef = self._veri_dosyasi_bul(yol)
            if hedef is None:
                self._404_gonder(baslik_yalniz)
                return
            self._dosya_gonder(hedef, kod=200, onbellek="no-store", baslik_yalniz=baslik_yalniz)
            return

        hedef = self._arayuz_dosyasi_bul(yol)
        if hedef is None:
            self._404_gonder(baslik_yalniz)
            return
        onbellek = "public, max-age=31536000, immutable" if yol.startswith("/_next/static/") else None
        self._dosya_gonder(hedef, kod=200, onbellek=onbellek, baslik_yalniz=baslik_yalniz)

    def do_GET(self) -> None:
        self._get_veya_head(baslik_yalniz=False)

    def do_HEAD(self) -> None:
        self._get_veya_head(baslik_yalniz=True)

    def do_POST(self) -> None:
        if not self._origin_uygun_mu():
            self._hata_gonder(403, "Geçersiz istek kaynağı.")
            return

        ham_yol = urllib.parse.urlsplit(self.path).path
        yol = urllib.parse.unquote(ham_yol)
        veri, hata = self._json_govde_oku()
        if hata is not None:
            self._hata_gonder(*hata)
            return
        assert veri is not None

        if yol.startswith("/api/onarimlar/"):
            onarim_id = yol[len("/api/onarimlar/") :]
            if not onarim_id or "/" in onarim_id:
                self._hata_gonder(404, "Onarım bulunamadı.")
                return
            try:
                liste = self.server.onarimlar.karar_ver(
                    onarim_id,
                    veri.get("durum"),
                    ucus_onarilmis_aktif=self.server.ucus.onarilmis_ucuyor_mu(),
                )
            except OnarimHatasi as exc:
                self._hata_gonder(exc.kod, exc.mesaj)
                return
            self._json_gonder(200, liste)
            return

        if yol == "/api/ucus":
            try:
                ucus_id = self.server.ucus.baslat(veri.get("haritaId"), veri.get("gps", "yok"))
            except UcusHatasi as exc:
                self._hata_gonder(exc.kod, exc.mesaj)
                return
            self._json_gonder(202, {"id": ucus_id})
            return

        self._hata_gonder(404, "Uç nokta bulunamadı.")

    def do_DELETE(self) -> None:
        if not self._origin_uygun_mu():
            self._hata_gonder(403, "Geçersiz istek kaynağı.")
            return

        yol = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if yol == "/api/ucus":
            self.server.ucus.durdur()
            self._json_gonder(200, {"durum": "durdu"})
            return
        self._hata_gonder(404, "Uç nokta bulunamadı.")


def sunucu_kur(
    paket: str | Path,
    arayuz: str | Path,
    motor: str,
    motor_harita: str | Path,
    modeller: str | Path,
    adres: str = "127.0.0.1",
    port: int = 8080,
    hiz: float = 1.0,
    tanimla: Callable[[Sequence[np.ndarray]], np.ndarray] | None = None,
    motor_fabrikasi: Callable[[str], Any] | None = None,
    motor_saglik: Callable[[], bool] | None = None,
) -> DemoSunucu:
    """Demo sunucusunu tum bilesenleriyle olusturur."""
    tanimlayici = tanimla if tanimla is not None else DinoOnnx(Path(modeller) / "dino.onnx")
    onarimlar = Onarimlar(paket, motor_harita, tanimlayici)
    ucus = UcusYoneticisi(
        paket=paket,
        onarimlar=onarimlar,
        motor_adresi=motor,
        hiz=hiz,
        motor_fabrikasi=motor_fabrikasi,
        motor_saglik=motor_saglik,
    )
    return DemoSunucu((adres, port), Path(paket), Path(arayuz), onarimlar, ucus)


def main() -> None:
    """Komut satiri argumanlarini okuyup demo sunucusunu baslatir."""
    p = argparse.ArgumentParser(description="Yitik Harita canli demo sunucusu.")
    p.add_argument("paket", type=Path, help="Salt okunur demo paketi klasoru")
    p.add_argument("--arayuz", type=Path, required=True, help="Statik arayuz klasoru (arayuz/out)")
    p.add_argument("--motor", type=str, required=True, help="Konum motoru HTTP adresi")
    p.add_argument("--motor-harita", type=Path, required=True, help="Motorla paylasilan yazilabilir harita klasoru")
    p.add_argument("--modeller", type=Path, required=True, help="ONNX model klasoru (dino.onnx)")
    p.add_argument("--adres", type=str, default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--hiz", type=float, default=1.0)
    a = p.parse_args()

    sunucu = sunucu_kur(
        paket=a.paket,
        arayuz=a.arayuz,
        motor=a.motor,
        motor_harita=a.motor_harita,
        modeller=a.modeller,
        adres=a.adres,
        port=a.port,
        hiz=a.hiz,
    )
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.ucus.kapat()
        sunucu.server_close()


if __name__ == "__main__":
    main()
