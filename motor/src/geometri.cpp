// Kamera modeli ve 4-DOF konum cozucu. Python karsiligi: src/yitik/kamera.py, src/yitik/konum.py
#include "yitik/geometri.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <map>
#include <numeric>
#include <random>
#include <stdexcept>

#include <opencv2/imgproc.hpp>

namespace yitik {

namespace {

// Rx(pitch) * Ry(roll)
cv::Matx33d egim_donusumu(double pitch, double roll) {
  const double cp = std::cos(pitch), sp = std::sin(pitch);
  const double cr = std::cos(roll), sr = std::sin(roll);
  const cv::Matx33d rx(1, 0, 0, 0, cp, -sp, 0, sp, cp);
  const cv::Matx33d ry(cr, 0, sr, 0, 1, 0, -sr, 0, cr);
  return rx * ry;
}

double aci_normalle(double a) { return std::atan2(std::sin(a), std::cos(a)); }

struct Benzerlik {
  double e0, n0, a, b;
};

// Secili noktalar uzerinde benzerlik en kucuk kareler; tekil ise nullopt
std::optional<Benzerlik> benzerlik_en_kucuk_kareler(const std::vector<double>& r, const std::vector<double>& g,
                                                    const std::vector<double>& e, const std::vector<double>& n,
                                                    const std::vector<unsigned char>& sec) {
  double r_ort = 0, g_ort = 0, e_ort = 0, n_ort = 0;
  int adet = 0;
  for (size_t i = 0; i < r.size(); ++i) {
    if (!sec[i]) continue;
    r_ort += r[i];
    g_ort += g[i];
    e_ort += e[i];
    n_ort += n[i];
    ++adet;
  }
  if (adet < 2) return std::nullopt;
  r_ort /= adet;
  g_ort /= adet;
  e_ort /= adet;
  n_ort /= adet;
  double payda = 0, pay_a = 0, pay_b = 0;
  for (size_t i = 0; i < r.size(); ++i) {
    if (!sec[i]) continue;
    const double dr = r[i] - r_ort, dg = g[i] - g_ort, de = e[i] - e_ort, dn = n[i] - n_ort;
    payda += dr * dr + dg * dg;
    pay_a += dr * de + dg * dn;
    pay_b += dg * de - dr * dn;
  }
  if (payda <= 1e-15) return std::nullopt;
  Benzerlik s{};
  s.a = pay_a / payda;
  s.b = pay_b / payda;
  s.e0 = e_ort - s.a * r_ort - s.b * g_ort;
  s.n0 = n_ort - s.a * g_ort + s.b * r_ort;
  return s;
}

bool kapi_uygun_mu(double h, double yaw, std::optional<double> h_olcum, std::optional<double> yaw_olcum,
                   double h_tolerans, double yaw_tolerans) {
  if (h <= 1e-6) return false;
  if (h_olcum && std::abs(h - *h_olcum) > h_tolerans * *h_olcum) return false;
  if (yaw_olcum && std::abs(aci_normalle(yaw - *yaw_olcum)) > yaw_tolerans) return false;
  return true;
}

double yayilim_hesapla(const std::vector<cv::Point2f>& uv_ic, const Kamera& kamera) {
  if (uv_ic.size() < 3) return 0.0;
  std::vector<cv::Point2f> zarf;
  cv::convexHull(uv_ic, zarf);
  const double alan = cv::contourArea(zarf);
  const double goruntu_alani = static_cast<double>(kamera.genislik) * kamera.yukseklik;
  return goruntu_alani > 0.0 ? alan / goruntu_alani : 0.0;
}

// Tek tek hipotezler icin ic nokta sayisi; float ve duz dizilerle vektorlestirilir
void ic_sayilari(const float* r, const float* g, const float* e, const float* n, int m, const float* e0,
                 const float* n0, const float* a, const float* b, int hipotez, float esik2, int* sayi) {
  for (int h = 0; h < hipotez; ++h) {
    const float eh = e0[h], nh = n0[h], ah = a[h], bh = b[h];
    int s = 0;
    for (int j = 0; j < m; ++j) {
      const float de = eh + ah * r[j] + bh * g[j] - e[j];
      const float dn = nh + ah * g[j] - bh * r[j] - n[j];
      s += (de * de + dn * dn <= esik2) ? 1 : 0;
    }
    sayi[h] = s;
  }
}

}  // namespace

double Kamera::f() const { return genislik / (2.0 * std::tan(yatay_fov / 2.0)); }

cv::Matx33d Kamera::K() const {
  const double odak = f();
  const double cx = (genislik - 1) / 2.0, cy = (yukseklik - 1) / 2.0;
  return cv::Matx33d(odak, 0, cx, 0, odak, cy, 0, 0, 1);
}

std::vector<cv::Point2d> Kamera::birim_yer(const std::vector<cv::Point2d>& uv, double pitch, double roll) const {
  std::vector<cv::Point2d> sonuc;
  sonuc.reserve(uv.size());
  const double odak = f();
  const double cx = (genislik - 1) / 2.0, cy = (yukseklik - 1) / 2.0;
  const cv::Matx33d rm = egim_donusumu(pitch, roll);
  for (const auto& p : uv) {
    const cv::Vec3d d_c((p.x - cx) / odak, (p.y - cy) / odak, 1.0);
    const cv::Vec3d d_l = rm * d_c;
    sonuc.emplace_back(d_l[0] / d_l[2], -d_l[1] / d_l[2]);
  }
  return sonuc;
}

std::vector<cv::Point2d> yere_izdusur(const Kamera& kamera, const Poz& poz, const std::vector<cv::Point2d>& uv) {
  const auto rg = kamera.birim_yer(uv, poz.pitch, poz.roll);
  const double s = std::sin(poz.yaw), c = std::cos(poz.yaw);
  std::vector<cv::Point2d> sonuc;
  sonuc.reserve(rg.size());
  for (const auto& q : rg) {
    const double r = q.x, g = q.y;
    sonuc.emplace_back(poz.e + poz.h * (g * s + r * c), poz.n + poz.h * (g * c - r * s));
  }
  return sonuc;
}

std::vector<cv::Point2d> goruntuye_izdusur(const Kamera& kamera, const Poz& poz, const std::vector<cv::Point2d>& en) {
  std::vector<cv::Point2d> sonuc;
  sonuc.reserve(en.size());
  const double s = std::sin(poz.yaw), c = std::cos(poz.yaw);
  const cv::Matx33d rm = egim_donusumu(poz.pitch, poz.roll);
  const double odak = kamera.f();
  const double cx = (kamera.genislik - 1) / 2.0, cy = (kamera.yukseklik - 1) / 2.0;
  for (const auto& p : en) {
    const double de = p.x - poz.e, dn = p.y - poz.n;
    const double r = (de * c - dn * s) / poz.h;
    const double g = (de * s + dn * c) / poz.h;
    const cv::Vec3d d_l(r, -g, 1.0);
    const cv::Vec3d d_c = rm.t() * d_l;
    sonuc.emplace_back(odak * (d_c[0] / d_c[2]) + cx, odak * (d_c[1] / d_c[2]) + cy);
  }
  return sonuc;
}

cv::Matx33d yer_homografisi(const Kamera& kamera, const Poz& poz) {
  const double s = std::sin(poz.yaw), c = std::cos(poz.yaw);
  const double ters_h = 1.0 / poz.h;
  const cv::Matx33d yer_yatay(c * ters_h, -s * ters_h, 0, -s * ters_h, -c * ters_h, 0, 0, 0, 1);
  const cv::Matx33d rm = egim_donusumu(poz.pitch, poz.roll);
  cv::Matx33d hm = kamera.K() * rm.t() * yer_yatay;
  if (std::abs(hm(2, 2)) > 1e-12) hm = hm * (1.0 / hm(2, 2));
  return hm;
}

std::optional<KonumSonucu> konum_coz(const Kamera& kamera, const std::vector<cv::Point2d>& uv_tum,
                                     const std::vector<cv::Point2d>& en_tum, double pitch, double roll,
                                     std::optional<double> h_olcum, std::optional<double> yaw_olcum,
                                     const KonumAyari& ayar) {
  const int en_az = std::max(2, ayar.en_az_ic);
  if (uv_tum.size() != en_tum.size() || static_cast<int>(uv_tum.size()) < en_az) return std::nullopt;

  // kopya eslesmeleri ele: pikselde 1 px, haritada 0.5 m yuvarlama
  std::map<std::array<long long, 4>, size_t> ilk;
  for (size_t i = 0; i < uv_tum.size(); ++i) {
    const std::array<long long, 4> anahtar{
        static_cast<long long>(std::nearbyint(uv_tum[i].x)), static_cast<long long>(std::nearbyint(uv_tum[i].y)),
        static_cast<long long>(std::nearbyint(en_tum[i].x * 2.0)),
        static_cast<long long>(std::nearbyint(en_tum[i].y * 2.0))};
    ilk.emplace(anahtar, i);
  }
  std::vector<size_t> tekil_idx;
  tekil_idx.reserve(ilk.size());
  for (const auto& kv : ilk) tekil_idx.push_back(kv.second);
  std::sort(tekil_idx.begin(), tekil_idx.end());
  const int m = static_cast<int>(tekil_idx.size());
  if (m < en_az) return std::nullopt;

  std::vector<cv::Point2d> uv_u(m), en_u(m);
  for (int i = 0; i < m; ++i) {
    uv_u[i] = uv_tum[tekil_idx[i]];
    en_u[i] = en_tum[tekil_idx[i]];
  }
  const auto rg_u = kamera.birim_yer(uv_u, pitch, roll);
  std::vector<double> r(m), g(m), e_k(m), n_k(m);
  for (int i = 0; i < m; ++i) {
    r[i] = rg_u[i].x;
    g[i] = rg_u[i].y;
    e_k[i] = en_u[i].x;
    n_k[i] = en_u[i].y;
  }

  // hipotezler: iki nokta secimi
  std::mt19937_64 rng(ayar.tohum);
  std::uniform_int_distribution<int> dag1(0, m - 1), dag2(0, m - 2);
  const int tekrar = std::max(ayar.tekrar, 0);
  std::vector<double> a_h, b_h, e0_h, n0_h;
  a_h.reserve(tekrar);
  b_h.reserve(tekrar);
  e0_h.reserve(tekrar);
  n0_h.reserve(tekrar);
  for (int t = 0; t < tekrar; ++t) {
    const int i1 = dag1(rng);
    int i2 = dag2(rng);
    if (i2 >= i1) ++i2;
    const double dr = r[i2] - r[i1], dg = g[i2] - g[i1], de = e_k[i2] - e_k[i1], dn = n_k[i2] - n_k[i1];
    const double payda = dr * dr + dg * dg;
    if (!(payda > 1e-12)) continue;
    const double a = (dr * de + dg * dn) / payda;
    const double b = (dg * de - dr * dn) / payda;
    const double h = std::hypot(a, b);
    const double yaw = std::atan2(b, a);
    bool ok = h > 1e-6;
    if (h_olcum) ok = ok && std::abs(h - *h_olcum) <= ayar.h_tolerans * *h_olcum;
    if (yaw_olcum) ok = ok && std::abs(aci_normalle(yaw - *yaw_olcum)) <= ayar.yaw_tolerans;
    if (!ok) continue;
    a_h.push_back(a);
    b_h.push_back(b);
    e0_h.push_back(e_k[i1] - a * r[i1] - b * g[i1]);
    n0_h.push_back(n_k[i1] - a * g[i1] + b * r[i1]);
  }
  const int hipotez = static_cast<int>(a_h.size());
  if (hipotez == 0) return std::nullopt;

  // sayim float ile, merkez kaydirilmis koordinatlarda (hassasiyet icin)
  const double ec = std::accumulate(e_k.begin(), e_k.end(), 0.0) / m;
  const double nc = std::accumulate(n_k.begin(), n_k.end(), 0.0) / m;
  std::vector<float> rf(m), gf(m), ef(m), nf(m);
  for (int j = 0; j < m; ++j) {
    rf[j] = static_cast<float>(r[j]);
    gf[j] = static_cast<float>(g[j]);
    ef[j] = static_cast<float>(e_k[j] - ec);
    nf[j] = static_cast<float>(n_k[j] - nc);
  }
  std::vector<float> e0f(hipotez), n0f(hipotez), af(hipotez), bf(hipotez);
  for (int h = 0; h < hipotez; ++h) {
    e0f[h] = static_cast<float>(e0_h[h] - ec);
    n0f[h] = static_cast<float>(n0_h[h] - nc);
    af[h] = static_cast<float>(a_h[h]);
    bf[h] = static_cast<float>(b_h[h]);
  }
  std::vector<int> sayi(hipotez);
  const double esik2 = ayar.esik_m * ayar.esik_m;
  ic_sayilari(rf.data(), gf.data(), ef.data(), nf.data(), m, e0f.data(), n0f.data(), af.data(), bf.data(), hipotez,
              static_cast<float>(esik2), sayi.data());

  const int maks = *std::max_element(sayi.begin(), sayi.end());
  if (maks < 2) return std::nullopt;
  int en_iyi = -1;
  double en_iyi_ort = std::numeric_limits<double>::infinity();
  for (int h = 0; h < hipotez; ++h) {
    if (sayi[h] != maks) continue;
    double toplam = 0.0;
    for (int j = 0; j < m; ++j) {
      const double de = e0_h[h] + a_h[h] * r[j] + b_h[h] * g[j] - e_k[j];
      const double dn = n0_h[h] + a_h[h] * g[j] - b_h[h] * r[j] - n_k[j];
      const double d2 = de * de + dn * dn;
      if (d2 <= esik2) toplam += std::sqrt(d2);
    }
    const double ort = toplam / maks;
    if (en_iyi < 0 || ort < en_iyi_ort) {
      en_iyi = h;
      en_iyi_ort = ort;
    }
  }
  if (en_iyi < 0) return std::nullopt;

  double e0 = e0_h[en_iyi], n0 = n0_h[en_iyi], a = a_h[en_iyi], b = b_h[en_iyi];
  auto ic_belirle = [&]() {
    std::vector<unsigned char> ic(m);
    for (int j = 0; j < m; ++j) {
      const double de = e0 + a * r[j] + b * g[j] - e_k[j];
      const double dn = n0 + a * g[j] - b * r[j] - n_k[j];
      ic[j] = (de * de + dn * dn <= esik2) ? 1 : 0;
    }
    return ic;
  };
  auto ic_say = [](const std::vector<unsigned char>& ic) {
    return static_cast<int>(std::count(ic.begin(), ic.end(), static_cast<unsigned char>(1)));
  };

  auto ic_u = ic_belirle();
  for (int tur = 0; tur < 5; ++tur) {
    if (ic_say(ic_u) < 2) return std::nullopt;
    const auto s = benzerlik_en_kucuk_kareler(r, g, e_k, n_k, ic_u);
    if (!s) return std::nullopt;
    e0 = s->e0;
    n0 = s->n0;
    a = s->a;
    b = s->b;
    const auto yeni_ic = ic_belirle();
    if (yeni_ic == ic_u) break;
    ic_u = yeni_ic;
  }

  const int ic_sayisi = ic_say(ic_u);
  if (ic_sayisi < ayar.en_az_ic) return std::nullopt;
  const auto son = benzerlik_en_kucuk_kareler(r, g, e_k, n_k, ic_u);
  if (!son) return std::nullopt;
  e0 = son->e0;
  n0 = son->n0;
  a = son->a;
  b = son->b;

  const double h = std::hypot(a, b);
  const double yaw = std::atan2(b, a);
  if (!kapi_uygun_mu(h, yaw, h_olcum, yaw_olcum, ayar.h_tolerans, ayar.yaw_tolerans)) return std::nullopt;

  double kare_toplam = 0.0, r_ort = 0.0, g_ort = 0.0;
  for (int j = 0; j < m; ++j) {
    if (!ic_u[j]) continue;
    const double de = e0 + a * r[j] + b * g[j] - e_k[j];
    const double dn = n0 + a * g[j] - b * r[j] - n_k[j];
    kare_toplam += de * de + dn * dn;
    r_ort += r[j];
    g_ort += g[j];
  }
  const double rms_m = std::sqrt(kare_toplam / ic_sayisi);
  r_ort /= ic_sayisi;
  g_ort /= ic_sayisi;
  double payda_ic = 0.0;
  for (int j = 0; j < m; ++j) {
    if (!ic_u[j]) continue;
    payda_ic += (r[j] - r_ort) * (r[j] - r_ort) + (g[j] - g_ort) * (g[j] - g_ort);
  }
  if (payda_ic <= 1e-15) return std::nullopt;
  const double sigma = std::max(rms_m, 0.3);
  const double var_en = sigma * sigma * (1.0 / ic_sayisi + (r_ort * r_ort + g_ort * g_ort) / payda_ic);

  KonumSonucu sonuc;
  sonuc.e = e0;
  sonuc.n = n0;
  sonuc.h = h;
  sonuc.yaw = yaw;
  sonuc.ic_sayisi = ic_sayisi;
  sonuc.ic_orani = static_cast<double>(ic_sayisi) / m;
  sonuc.rms_m = rms_m;
  sonuc.var_en = var_en;
  std::vector<cv::Point2f> uv_ic;
  sonuc.ic_maske.assign(uv_tum.size(), 0);
  for (int j = 0; j < m; ++j) {
    if (!ic_u[j]) continue;
    uv_ic.emplace_back(static_cast<float>(uv_u[j].x), static_cast<float>(uv_u[j].y));
    sonuc.ic_maske[tekil_idx[j]] = 1;
  }
  sonuc.yayilim = yayilim_hesapla(uv_ic, kamera);
  return sonuc;
}

}  // namespace yitik
