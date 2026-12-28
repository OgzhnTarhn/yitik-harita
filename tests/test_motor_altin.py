"""C++ motoru icin kayitli altin verinin Python modullerinden uretilenle ayni kaldigini denetler."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

KOK = Path(__file__).resolve().parents[1]
DOSYA = KOK / "tests" / "veri" / "motor_altin.json"


def _betik() -> Any:
    ozellik = importlib.util.spec_from_file_location("motor_altin", KOK / "scripts" / "motor_altin.py")
    modul = importlib.util.module_from_spec(ozellik)
    ozellik.loader.exec_module(modul)
    return modul


def _esit(a: Any, b: Any, yol: str = "") -> None:
    if isinstance(a, dict):
        assert isinstance(b, dict) and a.keys() == b.keys(), yol
        for k in a:
            _esit(a[k], b[k], f"{yol}/{k}")
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), yol
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            _esit(x, y, f"{yol}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        assert a == pytest.approx(b, rel=1e-6, abs=1e-9), yol
    else:
        assert a == b, yol


def test_altin_dosyasi_guncel() -> None:
    assert DOSYA.exists(), "tests/veri/motor_altin.json yok: scripts/motor_altin.py calistirin"
    assert DOSYA.stat().st_size < 400 * 1024
    kayitli = json.loads(DOSYA.read_text(encoding="utf8"))
    taze = json.loads(json.dumps(_betik().uret(), allow_nan=False))
    _esit(taze, kayitli)
