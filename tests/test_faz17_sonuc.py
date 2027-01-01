"""ADR 0023'teki sayilar results/faz17_yerlesim.json ile ayni ve karar olcutlerden cikiyor."""

import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))

from rapor_sayilari import yeniden_yaz  # noqa: E402

C = json.loads((KOK / "results/faz17_yerlesim.json").read_text(encoding="utf8"))


def test_karar_dort_olcutten_cikar():
    fark = C["tek_kare"]["fark"]
    assert C["olcut"]["tek_kare_basari"] == (fark["basari"]["deger"] >= 0.05 and fark["basari"]["alt"] > 0)
    assert C["benimsenir"] == all(C["olcut"].values())
    assert not C["benimsenir"]


def test_adr_sayilari_dosyayla_ayni():
    metin = (KOK / "docs/adr/0023-yerlesimli-arama.md").read_text(encoding="utf8")
    assert metin.count("faz17_yerlesim.json#") > 20
    assert yeniden_yaz(metin)[1] == []
