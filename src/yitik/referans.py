"""Referans kayma alani: blok kaymalarina sabit ya da dogrusal alan uydurur, kabul kuralini uygular (ADR 0001-0003)."""

from __future__ import annotations

import math

import numpy as np

U_REF_SINIRI_M = 25 / 3  # ana alarm sinirinin ucte biri
EN_AZ_BLOK = 3
EN_AZ_UZLASMA = 0.5
ESIK_M = 3.0  # blogun alana uydugu kabul edilen uzaklik
EN_BUYUK_EGIM = 0.05  # kaymanin yer boyunca en cok degisimi (m/m)
EN_AZ_DOGRUSAL = 6


def _tasarim(en: np.ndarray, merkez: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(len(en)), en - merkez])


def alan_uydur(en: np.ndarray, kayma: np.ndarray, tekrar: int = 3000, tohum: int = 0) -> dict:
    """Guclu bloklarin merkezleri (n,2) ve kaymalari (n,2) icin RANSAC ile kayma alani bulur.

    Dogrusal alan ancak en az 6 blokta ve sabit alandan en az 2 fazla blokta uzlasirsa secilir.
    """
    en, kayma = np.asarray(en, float).reshape(-1, 2), np.asarray(kayma, float).reshape(-1, 2)
    n, nan = len(en), float("nan")
    bos = {"dx_m": nan, "dy_m": nan, "egim": [[0.0, 0.0], [0.0, 0.0]], "merkez": [0.0, 0.0], "tur": "yok"}
    if n < EN_AZ_BLOK:
        return bos | {"kullanilan": 0, "guclu_blok": n, "u_ref_m": nan, "uye": np.zeros(n, bool)}
    merkez = en.mean(axis=0)
    uzak = np.hypot(*(kayma[:, None] - kayma[None]).transpose(2, 0, 1))
    uye = uzak[np.argmax((uzak <= ESIK_M).sum(axis=1))] <= ESIK_M
    katsayi = np.vstack([np.median(kayma[uye], axis=0), np.zeros((2, 2))])
    tur, a = "sabit", _tasarim(en, merkez)
    if n >= EN_AZ_DOGRUSAL:
        rng, en_iyi = np.random.default_rng(tohum), None
        for _ in range(tekrar):
            uc = rng.choice(n, 3, replace=False)
            if abs(np.linalg.det(a[uc])) < 2 * 50.0**2:  # neredeyse ayni dogruda duran uclu egimi belirlemez
                continue
            k = np.linalg.solve(a[uc], kayma[uc])
            if np.abs(k[1:]).max() > EN_BUYUK_EGIM:
                continue
            ic = np.hypot(*(a @ k - kayma).T) <= ESIK_M
            if en_iyi is None or ic.sum() > en_iyi.sum():
                en_iyi = ic
        if en_iyi is not None and en_iyi.sum() >= max(EN_AZ_DOGRUSAL, uye.sum() + 2):
            for _ in range(5):
                k = np.linalg.lstsq(a[en_iyi], kayma[en_iyi], rcond=None)[0]
                yeni = np.hypot(*(a @ k - kayma).T) <= ESIK_M
                if (yeni == en_iyi).all() or yeni.sum() < EN_AZ_DOGRUSAL:
                    break
                en_iyi = yeni
            uye, katsayi, tur = en_iyi, k, "dogrusal"
    if uye.sum() < EN_AZ_BLOK:
        return bos | {"kullanilan": int(uye.sum()), "guclu_blok": n, "u_ref_m": nan, "uye": uye}
    artik = np.hypot(*(a[uye] @ katsayi - kayma[uye]).T)
    return {
        "dx_m": float(katsayi[0, 0]),
        "dy_m": float(katsayi[0, 1]),
        "egim": katsayi[1:].tolist(),
        "merkez": merkez.tolist(),
        "tur": tur,
        "kullanilan": int(uye.sum()),
        "guclu_blok": n,
        "u_ref_m": float(np.percentile(artik, 90)),
        "uye": uye,
    }


def kayma_al(olcum: dict, en: np.ndarray) -> np.ndarray:
    """Verilen drone cercevesi konumlarinda (n,2) haritaya gore kaymayi (dx, dy) hesaplar."""
    en = np.asarray(en, float)
    sabit = np.array([olcum["dx_m"], olcum["dy_m"]])
    if "egim" not in olcum:
        return np.broadcast_to(sabit, en.shape).copy()
    return sabit + (en - np.asarray(olcum["merkez"])) @ np.asarray(olcum["egim"])


def haritaya_tasi(olcum: dict, en: np.ndarray) -> np.ndarray:
    """Drone cercevesindeki konumlari harita cercevesine tasir."""
    return np.asarray(en, float) + kayma_al(olcum, en)


def kullanilabilir(olcum: dict) -> bool:
    """Kayma en az 3 blokta ve guclu bloklarin en az yarisinda uzlasmali, kalan belirsizlik sinirin altinda olmali."""
    dx, u, guclu = olcum.get("dx_m"), olcum.get("u_ref_m"), olcum.get("guclu_blok") or 0
    if dx is None or u is None or not (math.isfinite(dx) and math.isfinite(u)) or guclu == 0:
        return False
    n = olcum["kullanilan"]
    return bool(n >= EN_AZ_BLOK and n / guclu >= EN_AZ_UZLASMA and u <= U_REF_SINIRI_M)


def capraz_belirsizlik(olcum: dict) -> float:
    """Uzlasan her blogu disarida birakip alani kalanlardan yeniden kurar; disaridaki farkin %90'lik degeri (ADR 0006).

    `u_ref_m` alanin uyduruldugu bloklarda olculdugu icin kucuk cikar; bu deger o yanliligi tasimaz.
    """
    b = np.asarray(olcum.get("bloklar") or np.empty((0, 4)), float)[:, :4]
    if not len(b) or not math.isfinite(olcum["dx_m"]):
        return float("nan")
    en, kayma = b[:, :2], b[:, 2:]
    uye = np.hypot(*(haritaya_tasi(olcum, en) - en - kayma).T) <= ESIK_M + 0.02  # kayitta iki basamak yuvarlama var
    en, kayma, fark = en[uye], kayma[uye], []
    for i in range(len(en)):
        d = np.arange(len(en)) != i
        if olcum["tur"] == "dogrusal":
            m = en[d].mean(axis=0)
            k = np.linalg.lstsq(_tasarim(en[d], m), kayma[d], rcond=None)[0]
            tahmin = _tasarim(en[i : i + 1], m) @ k
        else:
            tahmin = np.median(kayma[d], axis=0)[None]
        fark.append(np.hypot(*(tahmin - kayma[i])[0]))
    return float(np.percentile(fark, 90)) if len(fark) > 1 else float("nan")
