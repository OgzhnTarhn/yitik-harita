"""Sakli test yalniz bir kez ve yalniz etiketli kodla kosar."""

import pytest

import sakli_turkiye as f


def test_ikinci_kosu_reddedilir(tmp_path, monkeypatch):
    sonuc = tmp_path / "s.json"
    sonuc.write_text("{}")
    monkeypatch.setattr(f, "SONUC", sonuc)
    monkeypatch.setattr(f, "tablo", lambda *a: pytest.fail("olcum basladi"))
    with pytest.raises(SystemExit, match="bir kez"):
        f.olc()


@pytest.mark.parametrize(("durum", "etiket", "hata"), [(" M a.py", "v1", "degismis"), ("", "", "etiketli degil")])
def test_donmamis_kod_reddedilir(monkeypatch, durum, etiket, hata):
    cikti = {"status": durum, "describe": etiket}
    sahte = lambda komut, **k: type("S", (), {"stdout": cikti[komut[1]]})()  # noqa: E731
    monkeypatch.setattr(f.subprocess, "run", sahte)
    with pytest.raises(SystemExit, match=hata):
        f.donmus_surum()


def test_buyuk_kutu_ortasindan_kirpilir_kucuk_kutu_aynen_kalir():
    kucuk = [36.0, 37.0, 36.005, 37.004]
    assert f.kutu_kirp(kucuk) == pytest.approx(kucuk)
    x0, y0, x1, y1 = f.kutu_kirp([36.0, 37.0, 36.2, 37.2])
    assert ((x0 + x1) / 2, (y0 + y1) / 2) == pytest.approx((36.1, 37.1))
    assert (y1 - y0) * 110_950 == pytest.approx(2000.0)
