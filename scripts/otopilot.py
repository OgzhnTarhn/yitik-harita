"""ArduPilot benzetimi uydu konumu olmadan, haritadan bulunan konumla ucar (ADR 0024).

Kurulum: uv sync --group otopilot; 'indir' ArduPilot'un resmi benzetim programini veri/otopilot klasorune indirir.
Motor:   konum motoru 8090'da, ust klasorunde cift adlariyla haritalar (scripts/kapali_dongu.py ile ayni duzen).
Kullanim: indir | kos CIFT [--ucus 5] [--dis-konum-yok] | ozet -> results/faz21_otopilot.json
"""

import argparse
import contextlib
import json
import math
import subprocess
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import kapali_dongu as kd
from cift_referansi import CIFTLER, zinciri_tasi
from tek_kare import KAMERA, kare_yap
from yitik import izgara
from yitik.kamera import Poz
from yitik.kopru import AkisHareketi, KonumKoprusu, YerelCerceve

KOK = Path(__file__).resolve().parents[1]
KLASOR, CIKTI = KOK / "veri/otopilot", KOK / "veri/sonuc/otopilot"
SONUC = KOK / "results/faz21_otopilot.json"
ADRES = "https://firmware.ardupilot.org/Copter/stable/SITL_x86_64_linux_gnu/arducopter"
AYARLAR = "https://raw.githubusercontent.com/ArduPilot/ardupilot/master/Tools/autotest/default_params/copter.parm"
KAP, PORT = "yitik-otopilot", 5760
CIFT_LISTESI = ("canoas-25-28", "canoas-dogu-28", "dandora", "ruai-yeni-dandora3")
YUKSEKLIK_M, HIZ_MS = 100.0, 10.0
KARE_S, AKIS_S = 2.0, 0.2  # motora giden kare ve otopilota giden konum araligi
HIZ_STD_MS = 1.0  # goruntuden olculen hizin hatasi; otopilot bunu iletiden degil ayardan okur
HAZIRLIK_KATI = 4  # yerde bekleme, kalkis ve baslangica gidis (hepsi uyduyla) bu kadar hizli benzetilir
UYDULU_M, VARIS_M, HEDEF_M, BEKLEME_S = 100.0, kd.VARIS_M, 25.0, 30.0
GUIDED, KAYNAK_KOMUTU = 4, 42007  # MAV_CMD_SET_EKF_SOURCE_SET
# 1. kaynak uydu, 2. kaynak dis konum; yukseklik hep barometre, yon hep pusula
PARAMETRELER = {
    "VISO_TYPE": 1, "VISO_DELAY_MS": 0, "VISO_POS_M_NSE": 1.0, "VISO_VEL_M_NSE": HIZ_STD_MS,
    "EK3_SRC1_POSXY": 3, "EK3_SRC1_VELXY": 3, "EK3_SRC1_POSZ": 1, "EK3_SRC1_VELZ": 3, "EK3_SRC1_YAW": 1,
    "EK3_SRC2_POSXY": 6, "EK3_SRC2_VELXY": 6, "EK3_SRC2_POSZ": 1, "EK3_SRC2_VELZ": 0, "EK3_SRC2_YAW": 1,
    "SIM_WIND_SPD": 3, "SIM_WIND_DIR": 220,
}  # fmt: skip


def indir() -> None:
    KLASOR.mkdir(parents=True, exist_ok=True)
    for adres, ad in ((ADRES, "arducopter"), (AYARLAR, "copter.parm")):
        if not (KLASOR / ad).exists():
            with urllib.request.urlopen(adres, timeout=120) as y:
                (KLASOR / ad).write_bytes(y.read())
        print(ad, (KLASOR / ad).stat().st_size, "bayt")


@contextlib.contextmanager
def benzetim(enlem: float, boylam: float):
    """Otopilotu kapsayicida, verilen noktada yerde baslatir; cikista kapsayiciyi kapatir."""
    (KLASOR / "yitik.parm").write_text("".join(f"{a} {v}\n" for a, v in PARAMETRELER.items()), newline="\n")
    komut = f"cp /s/arducopter /tmp/a && chmod +x /tmp/a && cd /tmp && exec ./a --model quad --speedup 1 -I0 " \
            f"--home {enlem:.7f},{boylam:.7f},0,0 --defaults /s/copter.parm,/s/yitik.parm"  # fmt: skip
    subprocess.run(
        ["docker", "run", "-d", "--rm", "--name", KAP, "-p", f"127.0.0.1:{PORT}:5760", "-v", f"{KLASOR}:/s:ro",
         "ubuntu:24.04", "sh", "-c", komut], check=True, stdout=subprocess.DEVNULL)  # fmt: skip
    try:
        yield
    finally:
        subprocess.run(["docker", "stop", "-t", "1", KAP], stdout=subprocess.DEVNULL, check=False)


class Arac:
    """Otopilotla baglanti: son iletileri tutan okuyucu ve komutlar."""

    def __init__(self) -> None:
        from pymavlink import mavutil

        self.m = mavutil.mavlink_connection(f"tcp:127.0.0.1:{PORT}", source_system=255, retries=30)
        self.mav, self.son, self.yazilar, self._dur = mavutil.mavlink, {}, [], False
        self.bas = time.time()
        self.m.wait_heartbeat(timeout=60)
        for ad, hz in {"SIMSTATE": 50, "SIM_STATE": 50, "ATTITUDE": 50, "GLOBAL_POSITION_INT": 10,
                       "GPS_GLOBAL_ORIGIN": 1, "EKF_STATUS_REPORT": 2}.items():  # fmt: skip
            no = getattr(self.mav, f"MAVLINK_MSG_ID_{ad}")
            self.komut(self.mav.MAV_CMD_SET_MESSAGE_INTERVAL, no, 1e6 / hz)
        threading.Thread(target=self._oku, daemon=True).start()
        threading.Thread(target=self._nabiz, daemon=True).start()

    def t(self) -> float:
        return time.time() - self.bas

    def saat(self) -> float:
        """Otopilotun kendi saati (s): son iletisinin damgasi ve ondan bu yana gecen sure."""
        i = self.son["ATTITUDE"]
        return i.time_boot_ms / 1000 + self.t() - i.gelis

    def _oku(self) -> None:
        while not self._dur:
            i = self.m.recv_match(blocking=True, timeout=1)
            if i is None:
                continue
            if i.get_type() == "STATUSTEXT":
                self.yazilar.append((round(self.t(), 1), i.text))
            i.gelis = self.t()  # ileti ve gelis ani tek okumada alinabilsin
            self.son[i.get_type()] = i

    def _nabiz(self) -> None:
        while not self._dur:
            self.m.mav.heartbeat_send(self.mav.MAV_TYPE_GCS, self.mav.MAV_AUTOPILOT_INVALID, 0, 0, 0)
            time.sleep(0.25)

    def komut(self, no: int, *p: float) -> None:
        p = [*p, *[0] * (7 - len(p))]
        self.m.mav.command_long_send(self.m.target_system, self.m.target_component, no, 0, *p)

    def ayar(self, ad: str, deger: float) -> None:
        self.m.mav.param_set_send(self.m.target_system, self.m.target_component, ad.encode(), deger,
                                  self.mav.MAV_PARAM_TYPE_REAL32)  # fmt: skip

    def uydu(self, acik: bool) -> None:
        """Uydu alicisini acar ya da kapatir ve EKF kaynagini buna gore secer."""
        self.komut(KAYNAK_KOMUTU, 1 if acik else 2)
        self.ayar("SIM_GPS1_ENABLE", float(acik))

    def bekle(self, kosul, sure_s: float, ne: str) -> None:
        son = time.time() + sure_s
        while not kosul():
            if time.time() > son:
                raise RuntimeError(f"{ne} {sure_s:.0f} saniyede olmadı; son iletiler: {self.yazilar[-5:]}")
            time.sleep(0.1)

    @property
    def mod(self) -> int:
        return self.son["HEARTBEAT"].custom_mode if "HEARTBEAT" in self.son else -1

    def gercek(self) -> tuple[float, float, float, float, float, float, float]:
        """Benzetimin bildigi enlem, boylam, yerden yukseklik, yon, yunuslama, yatis ve bunlarin gelis ani."""
        s = self.son["SIMSTATE"]
        return s.lat / 1e7, s.lng / 1e7, self.son["SIM_STATE"].alt, s.yaw, s.pitch, s.roll, s.gelis

    def inanilan(self) -> tuple[float, float]:
        g = self.son["GLOBAL_POSITION_INT"]
        return g.lat / 1e7, g.lon / 1e7

    def hedef(self, enlem: float, boylam: float) -> None:
        self.m.mav.set_position_target_global_int_send(
            0, self.m.target_system, self.m.target_component, self.mav.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, 0x0DF8,
            int(enlem * 1e7), int(boylam * 1e7), YUKSEKLIK_M, 0, 0, 0, 0, 0, 0, 0, 0)  # fmt: skip

    def konum_gonder(self, t: float, yerel: np.ndarray, hiz: np.ndarray, std_m: float, sifirlama: int) -> None:
        """ODOMETRY: konum baslangica gore kuzey/dogu/asagi, hiz govde ekseninde, kovaryans metrekare."""
        from pymavlink.quaternion import QuaternionBase

        a = self.son["ATTITUDE"]
        q = QuaternionBase([a.roll, a.pitch, a.yaw])
        govde = (q.dcm.T @ [float(hiz[0]), float(hiz[1]), 0.0]).tolist()
        konum_kov, hiz_kov = [0.0] * 21, [0.0] * 21
        konum_kov[0] = konum_kov[6] = std_m**2
        konum_kov[11], hiz_kov[0], hiz_kov[6], hiz_kov[11] = 1.0, 0.25, 0.25, 1.0
        z = -self.son["GLOBAL_POSITION_INT"].relative_alt / 1000
        self.m.mav.odometry_send(
            int(t * 1e6), self.mav.MAV_FRAME_LOCAL_FRD, self.mav.MAV_FRAME_BODY_FRD, *map(float, yerel), z,
            list(q.q), *govde, 0, 0, 0, konum_kov, hiz_kov, sifirlama % 256,
            self.mav.MAV_ESTIMATOR_TYPE_VISION, 100)  # fmt: skip

    def calistir(self, c: YerelCerceve) -> None:
        """Motorlari calistirir. Otopilot dis konum gelmeden izin vermez; yerde uyduyla bilinen konum gonderilir."""
        son, no = time.time() + 60, 0
        while not self.son["HEARTBEAT"].base_mode & self.mav.MAV_MODE_FLAG_SAFETY_ARMED:
            if time.time() > son:
                raise RuntimeError(f"Motorlar 60 saniyede çalışmadı; son iletiler: {self.yazilar[-5:]}")
            self.konum_gonder(self.saat(), c.yerel(c.harita(*self.inanilan())), np.zeros(2), 1.0, 0)
            if no % 20 == 19:
                self.komut(self.mav.MAV_CMD_COMPONENT_ARM_DISARM, 1)
            no += 1
            time.sleep(0.1)

    def kapat(self) -> None:
        self._dur = True
        time.sleep(1.2)
        self.m.close()


class Ucus:
    """Tek gorev: kopru yalniz kareyi uretmek ve sonucu olcmek icin gercek konumu okur."""

    def __init__(self, arac: Arac, motor: kd.Sunucu, drone, halkalar, c: YerelCerceve, cift: str, no: int) -> None:
        self.a, self.motor, self.drone, self.halkalar, self.c = arac, motor, drone, halkalar, c
        alan = kd.rota_alani(drone, halkalar, izgara.oku(kd.VERI / CIFTLER[cift][0] / "drone.tif"))
        self.rota, self.rng, self.uzunluk = kd.rota_sec(drone, cift, no, alan)  # drone cercevesi: benzetimin dunyasi
        self.pusula = math.radians(float(np.clip(self.rng.normal(0, 4), -8, 8)))
        self.h_olcek = 1 + float(np.clip(self.rng.normal(0, 0.03), -0.05, 0.05))
        self.no = no

    def haritaya(self, en) -> np.ndarray:
        return zinciri_tasi(self.halkalar, np.asarray(en, float))

    def dunyaya(self, en) -> np.ndarray:
        """Harita konumunu drone mozaiginin cercevesine tasir; kayma birkac metre oldugu icin tek adim yeter."""
        return np.asarray(en, float) - (self.haritaya(en) - np.asarray(en, float))

    def cek(self, adim: int) -> tuple[float, np.ndarray, float, Poz, np.ndarray]:
        """Karenin cekildigi an, gercek pozdan kare, gecerli piksel orani, algilayicilarin o andaki pozu, gercek konum.

        Algilayicilar kare cizilmeden okunur: 100 m'de 1 derecelik egim farki yerde 1,7 m eder.
        """
        o, yukseklik = self.a.son["ATTITUDE"], self.a.son["GLOBAL_POSITION_INT"].relative_alt / 1000
        enlem, boylam, h, yaw, pitch, roll, an = self.a.gercek()
        p = self.c.harita(enlem, boylam)
        kuzey = self.c.yakinsama(p)
        r = self.rng
        t = {"no": adim, "e": p[0], "n": p[1], "h": h, "yaw": yaw - kuzey, "pitch": pitch, "roll": -roll,
             "bulaniklik": r.uniform(0, 3), "parlaklik": r.uniform(-20, 20), "kontrast": r.uniform(0.8, 1.2),
             "jpeg": int(r.integers(60, 96))}  # fmt: skip
        kare, oran = kare_yap(t, self.drone, "temiz")
        return an, kare, oran, Poz(0, 0, yukseklik * self.h_olcek, o.yaw - kuzey + self.pusula, o.pitch, -o.roll), p

    def uc(self, dis_konum: bool) -> dict:
        a, rota = self.a, self.rota
        a.uydu(True)
        a.hedef(*self.c.dunya(rota[0]))
        a.bekle(lambda: np.hypot(*(self.c.harita(*a.inanilan()) - rota[0])) < 5, 240, "Başlangıç noktasına varış")
        a.ayar("SIM_SPEEDUP", 1)
        time.sleep(3)
        bas = self.haritaya(rota[0]) + self.rng.normal(0, kd.BASLANGIC_STD_M, 2)
        self.motor.baslat(bas, 10.0)
        akis, kopru = AkisHareketi(KAMERA), KonumKoprusu(a.t(), bas, 10.0)
        s = {"no": self.no, "dis_konum": dis_konum, "iz": [], "gonderim_ms": [], "motor_ms": []}
        havuz, is_, son_kare_t, motor_t = ThreadPoolExecutor(1), None, -1e9, None
        std, hedef, uydusuz, bekleme, durum = 10.0, 1, False, None, "sure_bitti"
        ucus_bas, son_gonderim, adim = a.t(), None, 0
        a.hedef(*self.c.dunya(rota[1]))
        while a.t() - ucus_bas < 2.5 * self.uzunluk / HIZ_MS:
            dongu, adim = a.t(), adim + 1
            t, kare, oran, olcum, gercek = self.cek(adim)
            if oran < 0.5:
                durum = "goruntu_alanindan_cikti"
                break
            kopru.hareket(t, akis.ekle(kare, olcum))
            if is_ is not None and is_.done():
                cevap, t0 = is_.result()
                f = cevap["filtre"]
                kopru.kare(t0, (f["e"], f["n"]), f["std_m"])
                std, is_ = f["std_m"], None
                s["motor_ms"].append(round(cevap["olcum"]["sure_ms"]))
            if is_ is None and t - son_kare_t >= KARE_S:
                artim = kopru.artim(motor_t, t) if motor_t is not None else kopru.artim(ucus_bas, t)
                o = {"yaw": olcum.yaw, "pitch": olcum.pitch, "roll": olcum.roll, "h": olcum.h,
                     "artim_e": float(artim[0]), "artim_n": float(artim[1]), "yalniz_odometri": False}  # fmt: skip
                is_ = havuz.submit(lambda k=kare, o=o, t=t: (self.motor.kare(k, o), t))
                son_kare_t = motor_t = t
            simdi = kopru.simdi(a.t())
            dunya = self.dunyaya(simdi.en)
            if dis_konum or not uydusuz:
                aci = self.c.yakinsama(dunya)
                hiz = np.array([simdi.hiz[1] * math.cos(aci) - simdi.hiz[0] * math.sin(aci),
                                simdi.hiz[1] * math.sin(aci) + simdi.hiz[0] * math.cos(aci)])  # fmt: skip
                a.konum_gonder(a.saat(), self.c.yerel(dunya), hiz, simdi.std_m, simdi.sifirlama)
                if son_gonderim is not None:
                    s["gonderim_ms"].append(round(1000 * (a.t() - son_gonderim)))
                son_gonderim = a.t()
            inanilan = self.c.harita(*a.inanilan())
            s["iz"].append([round(t - ucus_bas, 2), *np.round(gercek - rota[0], 1).tolist(),
                            *np.round(inanilan - rota[0], 1).tolist(), *np.round(dunya - rota[0], 1).tolist(),
                            round(simdi.std_m, 1)])  # fmt: skip
            if not uydusuz and np.hypot(*(gercek - rota[0])) >= UYDULU_M:
                uydusuz, s["uydu_kesildi_s"] = True, round(t - ucus_bas, 1)
                a.uydu(False)
            if uydusuz and a.mod != GUIDED:
                durum = "otopilot_gorevi_birakti"
                break
            if std > kd.DUR_STD_M and dis_konum:
                if bekleme is None:
                    bekleme = t
                    a.hedef(*a.inanilan())
                elif t - bekleme > BEKLEME_S:
                    durum = "belirsizlikte_durdu"
                    break
            elif bekleme is not None:
                bekleme = None
                a.hedef(*self.c.dunya(rota[hedef]))
            elif np.hypot(*(inanilan - rota[hedef])) <= VARIS_M:
                hedef += 1
                if hedef == len(rota):
                    durum = "vardi"
                    break
                a.hedef(*self.c.dunya(rota[hedef]))
            time.sleep(max(0.0, AKIS_S - (a.t() - dongu)))
        havuz.shutdown(wait=True)
        son = self.c.harita(*a.gercek()[:2])
        s |= {"durum": durum, "varis_hatasi_m": round(float(np.hypot(*(son - rota[-1]))), 1),
              "yol_m": self.uzunluk, "iletiler": [x for x in a.yazilar if x[0] >= ucus_bas]}  # fmt: skip
        a.uydu(True)
        return s


def kos(cift: str, adet: int, dis_konum: bool, port: int) -> None:
    halkalar = json.loads((KOK / "veri/sonuc/onarim" / cift / "referans.json").read_text(encoding="utf8"))["halkalar"]
    drone = izgara.oku(kd.VERI / CIFTLER[cift][1] / "drone.tif")
    motor = kd.Sunucu(f"http://127.0.0.1:{port}", "eski")
    hedef = CIKTI / f"{cift}{'' if dis_konum else '_yalniz'}.json"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    liste = json.loads(hedef.read_text(encoding="utf8")) if hedef.exists() else []
    c0 = YerelCerceve(drone.epsg, 0.0, 0.0)
    boy, en = drone.maske.shape
    enlem, boylam = c0.dunya((drone.x0 + en * drone.gsd / 2, drone.y0 - boy * drone.gsd / 2))
    for no in range(adet):
        if any(x["no"] == no for x in liste):
            continue
        with benzetim(enlem, boylam):
            a = Arac()
            try:
                a.ayar("SIM_SPEEDUP", HAZIRLIK_KATI)
                a.bekle(lambda a=a: {"GPS_GLOBAL_ORIGIN", "SIMSTATE", "SIM_STATE", "GLOBAL_POSITION_INT"} <= set(a.son)
                        and a.son["EKF_STATUS_REPORT"].flags & 0x10, 90, "Uydu konumu")  # fmt: skip
                o = a.son["GPS_GLOBAL_ORIGIN"]
                c = YerelCerceve(drone.epsg, o.latitude / 1e7, o.longitude / 1e7)
                a.ayar("WPNAV_SPEED", 100 * HIZ_MS)
                a.ayar("WPNAV_SPEED_UP", 800)
                a.komut(a.mav.MAV_CMD_DO_SET_MODE, 1, GUIDED)
                a.bekle(lambda a=a: a.mod == GUIDED, 20, "GUIDED kipi")
                a.ayar("SIM_SPEEDUP", 1)
                a.calistir(c)
                a.ayar("SIM_SPEEDUP", HAZIRLIK_KATI)
                a.komut(a.mav.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, YUKSEKLIK_M)
                a.bekle(lambda a=a: a.gercek()[2] > 0.97 * YUKSEKLIK_M, 90, "Kalkış")
                s = Ucus(a, motor, drone, halkalar, c, cift, no).uc(dis_konum)
            finally:
                a.kapat()
        liste.append(s)
        hedef.write_text(json.dumps(liste), encoding="utf8")
        g = s["gonderim_ms"] or [0]
        print(cift, no, s["durum"], "hata", s["varis_hatasi_m"], "m, kare", len(s["motor_ms"]), "gonderim p95",
              round(float(np.percentile(g, 95))), "ms", s["iletiler"][-2:], flush=True)  # fmt: skip


def ozetle(ucuslar: list[dict]) -> dict:
    """ADR 0024'teki dort olcu. Yanlis varis: gorev bitti sayildi ama gercek konum hedeften uzak."""
    ara = np.concatenate([u["gonderim_ms"] for u in ucuslar])
    vardi = [u["durum"] == "vardi" for u in ucuslar]
    yakin = [u["varis_hatasi_m"] <= HEDEF_M for u in ucuslar]
    hata = [u["varis_hatasi_m"] for u, v in zip(ucuslar, vardi, strict=True) if v]
    return {
        "ucus": len(ucuslar),
        "varan": sum(v and y for v, y in zip(vardi, yakin, strict=True)),
        "yanlis_varis": sum(v and not y for v, y in zip(vardi, yakin, strict=True)),
        "varis_hatasi_ortanca_m": float(np.median(hata)) if hata else None,
        "gonderim_p95_ms": float(np.percentile(ara, 95)) if len(ara) else None,
        "ekf_kopmasi": sum(any("ekf failsafe" in m.lower() for _, m in u["iletiler"]) for u in ucuslar),
        "durumlar": {d: sum(u["durum"] == d for u in ucuslar) for d in sorted({u["durum"] for u in ucuslar})},
        "yol_m": round(sum(u["yol_m"] for u in ucuslar)),
    }


def ozet() -> None:
    oku = {ek: [json.loads((CIKTI / f"{c}{ek}.json").read_text(encoding="utf8")) for c in CIFT_LISTESI]
           for ek in ("", "_yalniz")}  # fmt: skip
    hepsi, yalniz = (ozetle([u for x in oku[ek] for u in x]) for ek in ("", "_yalniz"))
    c = {"haritali": hepsi, "dis_konumsuz": yalniz,
         "ciftler": {a: ozetle(x) for a, x in zip(CIFT_LISTESI, oku[""], strict=True)}}  # fmt: skip
    c["olcut"] = {
        "varis": hepsi["ucus"] == 20 and hepsi["varan"] >= 18, "yanlis_varis": hepsi["yanlis_varis"] == 0,
        "hiz": hepsi["gonderim_p95_ms"] <= 250, "kopma": hepsi["ekf_kopmasi"] == 0,
    }  # fmt: skip
    SONUC.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(json.dumps({k: c[k] for k in ("haritali", "dis_konumsuz", "olcut")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("is_", choices=("indir", "kos", "ozet"))
    p.add_argument("cift", nargs="?", choices=CIFT_LISTESI)
    p.add_argument("--ucus", type=int, default=5)
    p.add_argument("--dis-konum-yok", action="store_true")
    p.add_argument("--port", type=int, default=8090)
    p = p.parse_args()
    if p.is_ == "kos":
        kos(p.cift, p.ucus, not p.dis_konum_yok, p.port)
    else:
        {"indir": indir, "ozet": ozet}[p.is_]()
