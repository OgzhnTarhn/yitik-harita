"""Kilit modulu icin birim ve statik guvenlik testleri."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from yitik import kilit


def test_denetle_sakli_yollari_engeller() -> None:
    """Sakli klasoru altindaki yollar farkli yazimlarla engellenmelidir."""
    dogrudan = kilit.KOK / "veri" / "sakli" / "x.tif"
    ust_dizin = kilit.KOK / "src" / ".." / "veri" / "sakli" / "x.tif"
    buyuk_harf = kilit.KOK / "VERI" / "SAKLI" / "X.TIF"

    for yol in (dogrudan, ust_dizin, buyuk_harf):
        with pytest.raises(kilit.SakliVeriHatasi):
            kilit.denetle(yol)


def test_denetle_url_ve_vsicurl() -> None:
    """Uzaktaki URL'ler degistirilmeden donmeli, yasakli olanlar engellenmelidir."""
    guvenli_http = "https://ornek.test/harita/alan.tif"
    guvenli_vsi = "/vsicurl/https://ornek.test/harita/alan.tif"
    assert kilit.denetle(guvenli_http) == guvenli_http
    assert kilit.denetle(guvenli_vsi) == guvenli_vsi

    yasak_http = "https://ornek.test/turkey-earthquake/goruntu.tif"
    yasak_vsi = "/vsicurl/https://ornek.test/Turkey-Earthquake/goruntu.tif"
    with pytest.raises(kilit.SakliVeriHatasi):
        kilit.denetle(yasak_http)
    with pytest.raises(kilit.SakliVeriHatasi):
        kilit.denetle(yasak_vsi)


def test_denetle_guvenli_yerel_yol(tmp_path: Path) -> None:
    """Sakli disindaki yerel yollar cozulmus Path olarak donmelidir."""
    dosya = tmp_path / "alt" / ".." / "test.tif"
    sonuc = kilit.denetle(dosya)
    assert isinstance(sonuc, Path)
    assert sonuc == dosya.resolve()


def test_sakli_izin_acma_kapama_ve_hata_sonrasi_kilit(tmp_path: Path) -> None:
    """sakli_izin icinde erisim acilmali, cikista ve hata sonrasi tekrar kilitlenmelidir."""
    sakli_yol = kilit.KOK / "veri" / "sakli" / "x.tif"
    gunluk = tmp_path / "erisim.jsonl"

    with kilit.sakli_izin("kapsama", gunluk=gunluk):
        sonuc = kilit.denetle(sakli_yol)
        assert sonuc == sakli_yol.resolve()

    with pytest.raises(kilit.SakliVeriHatasi):
        kilit.denetle(sakli_yol)

    with pytest.raises(RuntimeError, match="bilerek"):
        with kilit.sakli_izin("hizalama", gunluk=gunluk):
            assert kilit.denetle(sakli_yol) == sakli_yol.resolve()
            raise RuntimeError("bilerek")

    with pytest.raises(kilit.SakliVeriHatasi):
        kilit.denetle(sakli_yol)

    satirlar = gunluk.read_text(encoding="utf-8").strip().splitlines()
    assert len(satirlar) == 2
    kayit_ilk = json.loads(satirlar[0])
    kayit_iki = json.loads(satirlar[1])
    assert set(kayit_ilk.keys()) == {"zaman", "neden", "git_surumu"}
    assert kayit_ilk["neden"] == "kapsama"
    assert kayit_iki["neden"] == "hizalama"


def test_sakli_izin_ic_ice_ve_gecersiz_neden(tmp_path: Path) -> None:
    """Ic ice izinler dogru geri yuklenmeli ve gecersiz neden ValueError vermelidir."""
    sakli_yol = kilit.KOK / "veri" / "sakli" / "x.tif"
    gunluk = tmp_path / "ic_ice.jsonl"

    with pytest.raises(ValueError):
        with kilit.sakli_izin("gecersiz-neden", gunluk=gunluk):
            pass

    with kilit.sakli_izin("faz8-tek-kosu", gunluk=gunluk):
        with kilit.sakli_izin("kapsama", gunluk=gunluk):
            assert kilit.denetle(sakli_yol) == sakli_yol.resolve()
        assert kilit.denetle(sakli_yol) == sakli_yol.resolve()

    with pytest.raises(kilit.SakliVeriHatasi):
        kilit.denetle(sakli_yol)


def test_statik_sakli_erisim_taramasi() -> None:
    """Yetkisiz kaynak ve betik dosyalarinda sakli erisim metni bulunmamalidir."""
    yasak_metinler = ("sakli_izin(", "veri/sakli")
    paket_dizini = kilit.KOK / "src" / "yitik"
    for dosya in paket_dizini.rglob("*.py"):
        if dosya.name == "kilit.py":
            continue
        icerik = dosya.read_text(encoding="utf-8")
        for metin in yasak_metinler:
            assert metin not in icerik, f"{dosya} icinde yasak metin: {metin}"

    betik_dizini = kilit.KOK / "scripts"
    if betik_dizini.exists():
        for dosya in betik_dizini.rglob("*.py"):
            if dosya.name == "kapsama_kontrol.py" or dosya.name.startswith("sakli_"):
                continue
            icerik = dosya.read_text(encoding="utf-8")
            for metin in yasak_metinler:
                assert metin not in icerik, f"{dosya} icinde yasak metin: {metin}"
