"""Bolge hazirlik ciktilarini tek JSON'da toplar ve Faz 2 kapisini ADR 0001'e gore degerlendirir."""

import json
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[1]
U_REF_SINIRI_M = 25 / 3  # ana alarm sinirinin ucte biri
SINAMA_SINIRI_M, SINAMA_ORANI = 1.0, 0.90


def main():
    bolgeler, sinama = [], []
    for p in sorted((KOK / "veri/gelistirme").glob("*/hazirlik.json")):
        d = json.loads(p.read_text(encoding="utf8"))
        for h in d["haritalar"].values():
            h.pop("bloklar", None)
            gecti = [e is not None and np.isfinite(e) and e <= SINAMA_SINIRI_M for e in h["sinama_hatasi_m"]]
            olculdu = bool(np.isfinite(h["dx_m"]) and np.isfinite(h["u_ref_m"]))
            h["olculebilir"] = olculdu
            h["kullanilabilir"] = bool(olculdu and h["kullanilan"] >= 3 and h["u_ref_m"] <= U_REF_SINIRI_M)
            sinama.append(gecti)
            for ad, v in h.items():  # JSON'da nan yok
                if isinstance(v, float) and not np.isfinite(v):
                    h[ad] = None
            h["sinama_hatasi_m"] = [e if np.isfinite(e) else None for e in h["sinama_hatasi_m"]]
        bolgeler.append(d)
    haritalar = [h for d in bolgeler for h in d["haritalar"].values()]
    s = np.array(sinama)
    olculen = np.array([h["olculebilir"] for h in haritalar])
    tam = s.all(axis=1)
    kapi = {
        "harita_sayisi": len(haritalar),
        "olculebilen_harita": int(olculen.sum()),
        "kullanilabilir_harita": int(sum(h["kullanilabilir"] for h in haritalar)),
        "kayma_basina_1m_ici_oran": dict(zip(["1", "3", "5", "10"], np.round(s.mean(axis=0), 3).tolist(), strict=True)),
        "dort_kaymada_da_gecen_oran_tum": round(float(tam.mean()), 3),
        "dort_kaymada_da_gecen_oran_olculebilen": round(float(tam[olculen].mean()), 3),
        "sinir_oran": SINAMA_ORANI,
        "u_ref_siniri_m": round(U_REF_SINIRI_M, 2),
        "medyan_kayma_m": round(
            float(np.median([np.hypot(h["dx_m"], h["dy_m"]) for h in haritalar if h["olculebilir"]])), 2
        ),
        "medyan_u_ref_m": round(float(np.median([h["u_ref_m"] for h in haritalar if h["olculebilir"]])), 2),
        "kullanilabilir_grup": len(
            {d["grup"] for d in bolgeler if any(h["kullanilabilir"] for h in d["haritalar"].values())}
        ),
    }
    kapi["gecti"] = kapi["dort_kaymada_da_gecen_oran_tum"] >= SINAMA_ORANI
    hedef = KOK / "results/faz2_referans.json"
    hedef.write_text(json.dumps({"kapi": kapi, "bolgeler": bolgeler}, indent=1, ensure_ascii=False), encoding="utf8")
    print(json.dumps(kapi, indent=1))
    for d in bolgeler:
        for rol, h in d["haritalar"].items():
            if not h["kullanilabilir"]:
                print(
                    "DISI",
                    d["bolge"],
                    rol,
                    h["tarih"],
                    h["kullanilan"],
                    "/",
                    h["blok"],
                    h["u_ref_m"],
                    h["sinama_hatasi_m"],
                )


if __name__ == "__main__":
    main()
