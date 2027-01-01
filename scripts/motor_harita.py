"""GeoTIFF harita ve npz dizinini C++ motorunun bekledigi klasor bicimine donusturur."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from yitik import izgara, resim


def _l2_normla(vektorler: np.ndarray) -> np.ndarray:
    """Satir vektorlerini sifir bolme guvenligiyle L2 normalize eder."""
    dizi = np.asarray(vektorler, dtype=np.float32)
    normlar = np.linalg.norm(dizi, axis=-1, keepdims=True)
    return np.where(normlar > 1e-12, dizi / np.maximum(normlar, 1e-12), 0.0).astype(np.float32, copy=False)


def goruntu_yaz(raster: izgara.Raster, cikti_klasor: Path) -> None:
    """Haritanin goruntusunu ve maskesini motorun okuyacagi PNG'ler olarak yazar."""
    cikti_klasor.mkdir(parents=True, exist_ok=True)
    rgb = raster.rgb.copy()
    rgb[~raster.maske] = 0
    resim.yaz(cikti_klasor / "harita.png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    resim.yaz(cikti_klasor / "maske.png", raster.maske.astype(np.uint8) * 255)


def yerlesim_yaz(dizin, cikti_klasor: Path) -> None:
    """Yerlesimli aramanin (ADR 0023) haritasini yazar; motor bunu bulursa ozet tanimlari kullanmaz."""
    from yitik.yerlesim import sekiz_bit

    goruntu_yaz(dizin.raster, cikti_klasor)
    h, r = dizin.hucreler, dizin.raster
    sekiz, olcek = sekiz_bit(h.tanim.astype(np.float32) * h.maske[..., None])
    ustveri = {"x0": float(r.x0), "y0": float(r.y0), "gsd": float(r.gsd), "parca_m": dizin.parca_m,
               "dizin_gsd": dizin.gsd,
               "hucre": {"x0": float(h.x0), "y0": float(h.y0), "hucre_m": float(h.hucre_m), "satir": sekiz.shape[0],
                         "sutun": sekiz.shape[1], "olcek": olcek}}  # fmt: skip
    (cikti_klasor / "harita.json").write_text(json.dumps(ustveri, indent=2), encoding="utf-8")
    np.ascontiguousarray(dizin.izgara, dtype="<f8").tofile(cikti_klasor / "merkezler.bin")
    sekiz.tofile(cikti_klasor / "hucreler.bin")


def donustur(
    harita_yol: Path,
    dizin_yol: Path,
    cikti_klasor: Path,
    sinir: tuple[float, float, float, float] | None = None,
) -> None:
    """GeoTIFF ve npz dosyasini motorun okuyacagi harita klasorune yazar."""
    raster = izgara.oku(harita_yol)
    if sinir is not None:
        raster = raster.kes(*sinir)

    with np.load(dizin_yol) as veri:
        merkezler = np.asarray(veri["merkezler"], dtype=np.float64).reshape(-1, 2)
        tanimlar = _l2_normla(np.asarray(veri["tanimlar"], dtype=np.float32))
        parca_m = float(veri["parca_m"])
        dizin_gsd = float(veri["gsd"])

    if sinir is not None:
        xmin, ymin, xmax, ymax = sinir
        ic = (
            (merkezler[:, 0] >= xmin)
            & (merkezler[:, 0] <= xmax)
            & (merkezler[:, 1] >= ymin)
            & (merkezler[:, 1] <= ymax)
        )
        merkezler = merkezler[ic]
        tanimlar = tanimlar[ic]

    if len(merkezler) > 0 and tanimlar.shape != (len(merkezler), 768):
        raise ValueError(f"Beklenmeyen tanimlar sekli: {tanimlar.shape}")

    goruntu_yaz(raster, cikti_klasor)

    ustveri = {
        "x0": float(raster.x0),
        "y0": float(raster.y0),
        "gsd": float(raster.gsd),
        "parca_m": parca_m,
        "dizin_gsd": dizin_gsd,
    }
    (cikti_klasor / "harita.json").write_text(json.dumps(ustveri, indent=2), encoding="utf-8")

    np.ascontiguousarray(merkezler, dtype="<f8").tofile(cikti_klasor / "merkezler.bin")
    np.ascontiguousarray(tanimlar.reshape(-1, 768), dtype="<f4").tofile(cikti_klasor / "tanimlar.bin")


def main() -> None:
    """Komut satiri argumanlarini cozumleyip donusumu calistirir."""
    ayristirici = argparse.ArgumentParser(description="GeoTIFF + npz haritayi motor klasor bicimine cevirir.")
    ayristirici.add_argument("harita", type=Path, help="Girdi GeoTIFF dosyasi")
    ayristirici.add_argument("dizin", help="Girdi HaritaDizini npz dosyasi; '-' yalniz goruntuyu yazar")
    ayristirici.add_argument("cikti", type=Path, help="Cikti klasor yolu")
    ayristirici.add_argument("--sinir", type=float, nargs=4, metavar=("XMIN", "YMIN", "XMAX", "YMAX"))
    arg = ayristirici.parse_args()
    sinir = tuple(arg.sinir) if arg.sinir is not None else None
    if arg.dizin == "-":
        goruntu_yaz(izgara.oku(arg.harita), arg.cikti)
    else:
        donustur(arg.harita, Path(arg.dizin), arg.cikti, sinir=sinir)


if __name__ == "__main__":
    main()
