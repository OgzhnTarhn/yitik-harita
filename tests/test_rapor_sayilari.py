"""Raporlardaki her olcum results/ altindaki bir dosyadan gelir."""

import json

import pytest

import rapor_sayilari as r


@pytest.mark.parametrize("yol", r.raporlar(), ids=lambda p: p.name)
def test_raporlar_sonuc_dosyalariyla_ayni(yol):
    metin = yol.read_text(encoding="utf8")
    assert r.yeniden_yaz(metin)[1] == []
    assert r.kaynaksiz(metin) == []


@pytest.mark.parametrize("yol", sorted((r.KOK / "docs/adr").glob("*.md")), ids=lambda p: p.name)
def test_karar_kayitlarindaki_sayilar_guncel(yol):
    assert r.yeniden_yaz(yol.read_text(encoding="utf8"))[1] == []


def test_uyusmayan_sayi_yakalanir_ve_duzeltilir(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results/a.json").write_text(json.dumps({"x": [{"oran": 0.8462}], "m": 2.349}))
    metin = "| %84,9<!--=a.json#x/0/oran*100--> | 2.35<!--=a.json#m--> m |"
    yeni, farklar = r.yeniden_yaz(metin, tmp_path)
    assert yeni == metin.replace("84,9", "84,6")
    assert len(farklar) == 1 and "84,9" in farklar[0]


def test_kaynaksiz_tablo_sayisi_yakalanir():
    assert r.kaynaksiz("| hata | 3.4 m |") != []
    assert r.kaynaksiz("| hata | 3.4<!--=a.json#m--> m |\nmetin 5.6") == []


def test_anahtardaki_bolu_isareti_okunur(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results/a.json").write_text(json.dumps({"s": {"degismis/eski": {"x": 0.5}, "degismis": {"y": 0.7}}}))
    assert r.deger_bul(tmp_path, "a.json", "s/degismis/eski/x") == 0.5
    assert r.deger_bul(tmp_path, "a.json", "s/degismis/y") == 0.7
    with pytest.raises(KeyError):
        r.deger_bul(tmp_path, "a.json", "s/kontrol/x")
