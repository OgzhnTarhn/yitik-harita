"""Referans kaymasi olcumunun degerlendirmeye girip giremeyecegine karar veren kural (ADR 0001 ve 0002)."""

from __future__ import annotations

import math

U_REF_SINIRI_M = 25 / 3  # ana alarm sinirinin ucte biri
EN_AZ_BLOK = 3
EN_AZ_UZLASMA = 0.5


def kullanilabilir(olcum: dict) -> bool:
    """Kayma en az 3 blokta ve guclu bloklarin en az yarisinda uzlasmali, kalan belirsizlik sinirin altinda olmali."""
    dx, u, guclu = olcum.get("dx_m"), olcum.get("u_ref_m"), olcum.get("guclu_blok") or 0
    if dx is None or u is None or not (math.isfinite(dx) and math.isfinite(u)) or guclu == 0:
        return False
    n = olcum["kullanilan"]
    return bool(n >= EN_AZ_BLOK and n / guclu >= EN_AZ_UZLASMA and u <= U_REF_SINIRI_M)
