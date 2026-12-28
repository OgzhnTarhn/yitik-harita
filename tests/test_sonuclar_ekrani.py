"""Sonuclar ekranindaki sayilar results/ dosyalarindan okunur, kaynak notu ekrana sizmaz."""

import json

from sonuclar_ekrani import doldur


def test_sayilar_dosyadan_gelir(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results/a.json").write_text(json.dumps({"b": {"deger": 0.56, "alt": 0.4, "ust": 0.7}, "m": 2.41}))
    s = doldur(
        {
            "giris": "Başarı %1<!--=a.json#b/deger*100-->.",
            "sorular": [
                {
                    "olcumler": [
                        {"ad": "x", "kaynak": "a.json#b", "aralik": True, "birim": "oran"},
                        {"ad": "y", "kaynak": "a.json#m", "birim": "m"},
                    ]
                }
            ],
            "kapilar": [{"gecti": False}],
        },
        tmp_path,
    )
    assert s["giris"] == "Başarı %56."
    assert s["sorular"][0]["olcumler"] == [
        {"ad": "x", "birim": "oran", "deger": 0.56, "alt": 0.4, "ust": 0.7},
        {"ad": "y", "birim": "m", "deger": 2.41},
    ]
    assert s["kapilar"] == [{"gecti": False}]
