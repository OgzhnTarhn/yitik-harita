"""ALIKED, LightGlue ve DINOv2 modellerini ONNX'e cevirir, PyTorch ciktisiyla karsilastirir.

Bukulebilir evrisim, birebir esdegeri olan ornekleme + 3 adimli evrisime acilir; boylece ek islec gerekmez.
Cikti: {aliked_kare,aliked_harita,lightglue,lightglue_yarim,dino}.onnx (varsayilan klasor veri/onnx).
lightglue_yarim ekran karti icindir: katmanlar 16 bit, girdi, cikti ve son eslestirme adimi 32 bit.
Fark sinirlarin disindaysa 1 ile biter.
"""

import argparse
import math
import os
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from lightglue import aliked as aliked_modul
from lightglue import lightglue as lg_modul

from yitik import aday, eslestir, yerlesim

KOK = Path(__file__).resolve().parents[1]
os.environ["ORT_DISABLE_TELEMETRY"] = "1"  # onnxruntime asagida, bundan sonra yuklenir
NOKTA = 2048
KARE_PX, HARITA_PX = 640, 880


def bukulebilir_evrisim(self, x):
    """deform_conv2d(kernel=3, padding=1) ile ayni sonucu GridSample ile verir; offset sirasi (dy, dx)."""
    h, w = x.shape[2], x.shape[3]
    sinir = max(h, w) / 4.0
    o = self.offset_conv(x).clamp(-sinir, sinir).view(1, 9, 2, h, w)
    ky, kx = torch.meshgrid(torch.arange(-1, 2), torch.arange(-1, 2), indexing="ij")
    y = torch.arange(h).view(1, 1, h, 1).to(x) + ky.reshape(1, 9, 1, 1).to(x) + o[:, :, 0]
    xx = torch.arange(w).view(1, 1, 1, w).to(x) + kx.reshape(1, 9, 1, 1).to(x) + o[:, :, 1]
    # 9 ornegi 3x3 dose olarak diz: [3h, 3w]
    y = y.view(3, 3, h, w).permute(2, 0, 3, 1).reshape(1, 3 * h, 3 * w)
    xx = xx.view(3, 3, h, w).permute(2, 0, 3, 1).reshape(1, 3 * h, 3 * w)
    izgara = torch.stack([(2 * xx + 1) / w - 1, (2 * y + 1) / h - 1], dim=-1)
    doseme = F.grid_sample(x, izgara, mode="bilinear", padding_mode="zeros", align_corners=False)
    return F.conv2d(doseme, self.regular_conv.weight, self.regular_conv.bias, stride=3)


class AlikedOnnx(torch.nn.Module):
    """RGB [1,3,H,W] (0-1) -> piksel noktalari [1,K,2], tanimlayici [1,K,128], NMS skoru [1,K] (azalan)."""

    def __init__(self, model):
        super().__init__()
        self.m = model

    def forward(self, goruntu):
        m = self.m
        oz, skor = m.extract_dense_map(goruntu)
        h, w = goruntu.shape[2], goruntu.shape[3]
        nms = aliked_modul.simple_nms(skor, m.dkd.radius)
        r = m.dkd.radius
        kenar = torch.zeros_like(nms)
        kenar[:, :, r : h - r, r : w - r] = 1.0
        deger, sira = torch.topk((nms * kenar).reshape(-1), NOKTA)
        px, py = sira % w, torch.div(sira, w, rounding_mode="trunc")
        # yumusak tepe: 5x5 komsuluk
        dy, dx = torch.meshgrid(torch.arange(-r, r + 1), torch.arange(-r, r + 1), indexing="ij")
        dy, dx = dy.reshape(1, -1), dx.reshape(1, -1)
        yerel = skor.reshape(-1)[((py[:, None] + dy).clamp(0, h - 1)) * w + (px[:, None] + dx).clamp(0, w - 1)]
        a = ((yerel - yerel.max(dim=1, keepdim=True).values) / m.dkd.temperature).exp()
        toplam = a.sum(dim=1)
        kx = px + (a * dx).sum(dim=1) / toplam
        ky = py + (a * dy).sum(dim=1) / toplam
        wh = torch.tensor([w - 1.0, h - 1.0])
        kp = torch.stack([kx, ky], dim=1)
        tanim = m.desc_head(oz, [kp / wh * 2 - 1])[0][0]
        return kp[None], tanim[None], deger[None]


def yarim_dondur(x):
    """rotate_half'in izlenebilir esdegeri."""
    return torch.stack((-x[..., 1::2], x[..., 0::2]), dim=-1).flatten(-2)


def konum_kodu(m, kp):
    a = m.posenc.Wr(kp)
    e = torch.stack([torch.cos(a), torch.sin(a)], 0).unsqueeze(-3)
    return torch.stack([e, e], dim=-1).flatten(-2)


class LightGlueOnnx(torch.nn.Module):
    """Normlanmis noktalar ve tanimlayicilardan iki yonlu en iyi eslesme (budamasiz, 9 katman)."""

    def __init__(self, model, tip=torch.float32):
        super().__init__()
        self.m, self.tip = model, tip
        model.transformers.to(tip)

    def forward(self, kp0, kp1, d0, d1):
        m = self.m
        d0, d1 = m.input_proj(d0), m.input_proj(d1)
        e0, e1 = konum_kodu(m, kp0), konum_kodu(m, kp1)
        d0, d1, e0, e1 = (x.to(self.tip) for x in (d0, d1, e0, e1))
        for k in m.transformers:
            d0, d1 = k(d0, d1, e0, e1)
        d0, d1 = d0.float(), d1.float()
        son = m.log_assignment[-1]
        u0, u1 = son.final_proj(d0), son.final_proj(d1)
        olcek = u0.shape[-1] ** 0.25
        benzerlik = (u0 / olcek) @ (u1 / olcek).transpose(1, 2)
        s = F.log_softmax(benzerlik, 2) + F.log_softmax(benzerlik, 1)
        s = s + F.logsigmoid(son.matchability(d0)) + F.logsigmoid(son.matchability(d1)).transpose(1, 2)
        en0, i0 = s.max(dim=2)
        _, i1 = s.max(dim=1)
        karsilikli = i1.gather(1, i0) == torch.arange(kp0.shape[1])[None]
        return i0, torch.where(karsilikli, en0.exp(), torch.zeros_like(en0))


class DinoOnnx(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.m = model

    def forward(self, x):
        oz = self.m.forward_features(x)
        gem = oz["x_norm_patchtokens"].clamp(min=1e-6).pow(3.0).mean(dim=1).pow(1.0 / 3.0)
        hucreler = self.m.get_intermediate_layers(x, n=[yerlesim.KATMAN], norm=True)[0]
        return F.normalize(torch.cat([oz["x_norm_clstoken"], gem], dim=1), p=2, dim=1), hucreler


class YerlesimOnnx(torch.nn.Module):
    """Karenin hucrelerini haritanin hucreleri ustunde kaydirir (yerlesim.SkorHesabi); ortusmeyen yer -1e9."""

    def forward(self, harita, harita_maske, olcek, sorgu, sorgu_maske):
        m = harita_maske.to(torch.float32)[None, None]
        t = harita.to(torch.float32).permute(2, 0, 1)[None] * olcek
        t = t / t.norm(dim=1, keepdim=True).clamp(min=1e-9)
        q, qm, pay = sorgu.permute(2, 0, 1)[None], sorgu_maske[None, None], yerlesim.HUCRE // 2
        toplam, sayi = F.conv2d(t * m, q * qm, padding=pay), F.conv2d(m, qm, padding=pay)
        bos = torch.full_like(toplam, -1e9)
        return torch.where(sayi >= 0.6 * qm.sum(), toplam / sayi.clamp(min=1.0), bos)[0, 0]


def arama_modelleri(cikti, kare) -> None:
    """dino.onnx ve yerlesim.onnx; ciktilari PyTorch ve SkorHesabi ile karsilastirir."""
    import onnxruntime as ort

    d = aday.DinoTanimlayici()
    dm = DinoOnnx(d._model.cpu().float())
    x = F.interpolate(kare, size=(224, 224), mode="area")
    eksen = {a: {0: "n"} for a in ("goruntu", "tanim", "hucreler")}
    aktar(cikti, dm, (x,), "dino", ["goruntu"], ["tanim", "hucreler"], eksen)
    iki = torch.cat([x, x.flip(3)])
    with torch.inference_mode():
        t = [v.numpy() for v in dm(iki)]
    o = ort.InferenceSession(str(cikti / "dino.onnx")).run(None, {"goruntu": iki.numpy()})
    fark = [float(np.abs(a - b).max()) for a, b in zip(t, o, strict=True)]
    print("dino en buyuk fark", fark, "norm", math.hypot(*o[0][0]))

    rng = np.random.default_rng(1)
    h = yerlesim.l2(rng.normal(size=(40, 50, 384))).astype(np.float32)
    maske, sorgu_maske = np.ones((40, 50), bool), np.ones((16, 16), bool)
    maske[:6, :9] = sorgu_maske[:5, :5] = False
    sekiz, olcek = yerlesim.sekiz_bit(h * maske[..., None])
    sorgu = h[12:28, 20:36]
    girdi = {"harita": sekiz, "harita_maske": maske.astype(np.uint8), "olcek": np.array(olcek, np.float32),
             "sorgu": sorgu, "sorgu_maske": sorgu_maske.astype(np.float32)}  # fmt: skip
    eksen = {"harita": {0: "r", 1: "c"}, "harita_maske": {0: "r", 1: "c"}, "skor": {0: "p", 1: "q"}}
    aktar(cikti, YerlesimOnnx(), tuple(map(torch.from_numpy, girdi.values())), "yerlesim", list(girdi), ["skor"], eksen)
    girdi |= {"harita": sekiz[:33], "harita_maske": girdi["harita_maske"][:33]}  # baska boyda harita
    v = ort.InferenceSession(str(cikti / "yerlesim.onnx")).run(None, girdi)[0]
    asil = yerlesim.skor_haritasi(yerlesim.HucreHaritasi(h[:33], maske[:33], 0.0, 0.0, 8.0), sorgu, sorgu_maske)[0]
    dolu = np.isfinite(asil)
    skor_fark = float(np.abs(v[dolu] - asil[dolu]).max())
    print("yerlesim en buyuk fark", skor_fark, "bos yer ayni", bool((dolu == (v > -1e8)).all()))
    if max(fark) > 1e-2 or fark[0] > 1e-3 or skor_fark > 5e-3 or (dolu != (v > -1e8)).any():
        raise SystemExit("Arama modellerinin ONNX ciktisi PyTorch ile uyusmuyor")


def kisalt(girdi):
    """Degisken nokta sayisini sinamak ve hizli izlemek icin ilk 700 ve 900 nokta."""
    return girdi[0][:, :700], girdi[1][:, :900], girdi[2][:, :700], girdi[3][:, :900]


def aktar(klasor, model, girdi, ad, girdiler, ciktilar, eksenler):
    yol = klasor / f"{ad}.onnx"
    with torch.inference_mode():
        torch.onnx.export(
            model, girdi, yol, input_names=girdiler, output_names=ciktilar, dynamic_axes=eksenler,
            opset_version=17, dynamo=False, do_constant_folding=True,
        )  # fmt: skip
    return yol


def main():
    import onnxruntime as ort

    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("cikti", nargs="?", type=Path, default=KOK / "veri/onnx")
    a.add_argument("--yalniz-arama", action="store_true", help="yalniz dino.onnx ve yerlesim.onnx")
    a = a.parse_args()
    cikti = a.cikti
    cikti.mkdir(parents=True, exist_ok=True)
    e = eslestir.AlikedLightGlue()
    al, lg = e._cikarici.cpu(), e._esleyici.cpu()
    rng = np.random.default_rng(0)
    # test goruntusu: yumusatilmis gurultu, ikinci goruntu birincinin kaydirilmisi
    g = torch.from_numpy(rng.random((1, 3, HARITA_PX, HARITA_PX), dtype=np.float32))
    g = F.interpolate(F.avg_pool2d(g, 5, 1, 2)[:, :, ::3, ::3], size=(HARITA_PX, HARITA_PX), mode="bicubic").clamp(0, 1)
    g = ((g - g.min()) / (g.max() - g.min())).contiguous()
    k = g[:, :, 90 : 90 + KARE_PX, 60 : 60 + KARE_PX].contiguous()
    arama_modelleri(cikti, k)
    if a.yalniz_arama:
        return

    with torch.inference_mode():
        x = torch.randn(1, *[al.block3.conv1.regular_conv.in_channels, 40, 56])
        asil = al.block3.conv1(x)
        fark = float((bukulebilir_evrisim(al.block3.conv1, x) - asil).abs().max() / asil.abs().max())
    print("bukulebilir evrisim en buyuk bagil fark", fark)
    with torch.inference_mode():
        asil_oz = al.extract(k[0], resize=None)
    aliked_modul.DeformableConv2d.forward = bukulebilir_evrisim

    for ad, goruntu in (("aliked_kare", k), ("aliked_harita", g)):
        aktar(cikti, AlikedOnnx(al), (goruntu,), ad, ["goruntu"], ["nokta", "tanim", "skor"], None)
    s = {ad: ort.InferenceSession(str(cikti / f"{ad}.onnx")) for ad in ("aliked_kare", "aliked_harita")}
    c0 = s["aliked_kare"].run(None, {"goruntu": k.numpy()})
    c1 = s["aliked_harita"].run(None, {"goruntu": g.numpy()})
    asil_n, b = asil_oz["keypoints"][0].numpy(), c0[0][0][c0[2][0] > 0.01]
    uzak = np.sqrt(((asil_n[:, None] - b[None]) ** 2).sum(-1)).min(1)
    bulunan = float(np.mean(uzak < 0.05))
    print("nokta sayisi", len(asil_n), len(b), "0.05 px icinde bulunan", bulunan)

    def norm(kp, px):
        return torch.from_numpy((kp - px / 2) / (px / 2)).float()

    m0, m1 = c0[2][0] > 0.01, c1[2][0] > 0.01
    girdi = (
        norm(c0[0][:, m0], KARE_PX), norm(c1[0][:, m1], HARITA_PX),
        torch.from_numpy(c0[1][:, m0]), torch.from_numpy(c1[1][:, m1]),
    )  # fmt: skip
    lg_modul.rotate_half = yarim_dondur
    lgo = LightGlueOnnx(lg)
    with torch.inference_mode():
        ti, ts = lgo(*girdi)
        asil = lg({"image0": {"keypoints": torch.from_numpy(c0[0][:, m0]), "descriptors": girdi[2],
                              "image_size": torch.tensor([[KARE_PX, KARE_PX]])},
                   "image1": {"keypoints": torch.from_numpy(c1[0][:, m1]), "descriptors": girdi[3],
                              "image_size": torch.tensor([[HARITA_PX, HARITA_PX]])}})  # fmt: skip
    adlar = ["nokta0", "nokta1", "tanim0", "tanim1"]
    eksen = {
        "nokta0": {1: "n0"},
        "tanim0": {1: "n0"},
        "nokta1": {1: "n1"},
        "tanim1": {1: "n1"},
        "es": {1: "n0"},
        "guven": {1: "n0"},
    }
    aktar(cikti, lgo, girdi, "lightglue", adlar, ["es", "guven"], eksen)
    sl = ort.InferenceSession(str(cikti / "lightglue.onnx"))
    oi, og = sl.run(None, dict(zip(adlar, [t.numpy() for t in girdi], strict=True)))
    var = og[0] > lg.conf.filter_threshold
    p0, p1 = c0[0][0][m0][var], c1[0][0][m1][oi[0][var]]
    print("eslesme torch(budamali)", len(asil["matches"][0]), "torch", int((ts[0] > 0.1).sum()), "onnx", int(var.sum()),
          "guven farki", float(np.abs(og - ts.numpy()).max()),
          "dogru kayma orani", float(np.mean(np.hypot(*(p1 - p0 - [60, 90]).T) < 2)))  # fmt: skip
    aktar(cikti, LightGlueOnnx(lg, torch.float16), kisalt(girdi), "lightglue_yarim", adlar, ["es", "guven"], eksen)
    sy = ort.InferenceSession(str(cikti / "lightglue_yarim.onnx"))
    yi, yg = sy.run(None, dict(zip(adlar, [t.numpy() for t in girdi], strict=True)))
    yvar = yg[0] > lg.conf.filter_threshold
    ayni = float(np.mean(oi[0][var & yvar] == yi[0][var & yvar]))
    yarim_fark = abs(int(yvar.sum()) - int(var.sum())) / max(1, int(var.sum()))
    print("yarim hassasiyet: eslesme", int(yvar.sum()), "ayni es orani", ayni)
    # degisken nokta sayisi
    kisa = kisalt(girdi)
    print("kisa", sl.run(None, dict(zip(adlar, [t.numpy() for t in kisa], strict=True)))[0].shape)

    if bulunan < 0.99 or float(np.abs(og - ts.numpy()).max()) > 0.01:
        raise SystemExit("ONNX ciktisi PyTorch ciktisiyla uyusmuyor")
    if ayni < 0.99 or yarim_fark > 0.02:
        raise SystemExit("Yarim hassasiyetli LightGlue tam hassasiyetliden ayriliyor")


if __name__ == "__main__":
    main()
