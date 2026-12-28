"""Sakli veri erisimini denetleyen ve gunlukleyen kilit modulu."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path

KOK: Path = Path(__file__).resolve().parents[2]
SAKLI: Path = KOK / "veri" / "sakli"
IZINLI_NEDENLER: frozenset[str] = frozenset({"kapsama", "hizalama", "faz8-tek-kosu"})
_SAKLI_IZIN: ContextVar[bool] = ContextVar("sakli_izin", default=False)


class SakliVeriHatasi(RuntimeError):
    """Sakli veri alanina yetkisiz erisim denemesinde firlatilir."""


def _git_surumu() -> str:
    """Depodaki kisa git surum karmasini dondurur."""
    try:
        sonuc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=KOK,
            capture_output=True,
            text=True,
            check=False,
        )
        surum = sonuc.stdout.strip()
        return surum if sonuc.returncode == 0 and surum else "bilinmiyor"
    except OSError:
        return "bilinmiyor"


def denetle(yol: str | Path) -> Path | str:
    """Verilen yolu sakli veri kuralina gore denetler ve cozulmus yolu dondurur."""
    if isinstance(yol, str):
        kucuk = yol.lower()
        if kucuk.startswith("http") or kucuk.startswith("/vsicurl"):
            if "turkey-earthquake" in kucuk and not _SAKLI_IZIN.get():
                raise SakliVeriHatasi(f"Sakli uzak veri erisimi engellendi: {yol}")
            return yol

    cozulmus = Path(yol).resolve()
    # Harf duzeni dosya sisteminden bagimsiz yok sayilir; kilit her yerde ayni katilikta
    hedef_norm = Path(str(cozulmus).casefold())
    sakli_norm = Path(str(SAKLI.resolve()).casefold())
    if hedef_norm.is_relative_to(sakli_norm) and not _SAKLI_IZIN.get():
        raise SakliVeriHatasi(f"Sakli yerel veri erisimi engellendi: {cozulmus}")
    return cozulmus


@contextmanager
def sakli_izin(neden: str, gunluk: Path | None = None) -> Iterator[None]:
    """Gecerli bir nedenle sakli veri kilidini gecici olarak acar ve gunluk yazar."""
    if neden not in IZINLI_NEDENLER:
        raise ValueError(f"Gecersiz sakli erisim nedeni: {neden}")

    hedef_gunluk = gunluk if gunluk is not None else KOK / "results" / "sakli_erisim_gunlugu.jsonl"
    hedef_gunluk.parent.mkdir(parents=True, exist_ok=True)
    kayit = {
        "zaman": datetime.now(UTC).isoformat(),
        "neden": neden,
        "git_surumu": _git_surumu(),
    }
    with hedef_gunluk.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=True) + "\n")

    belirtec = _SAKLI_IZIN.set(True)
    try:
        yield
    finally:
        _SAKLI_IZIN.reset(belirtec)
