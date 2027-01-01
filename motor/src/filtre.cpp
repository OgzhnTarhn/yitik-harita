// Parcacik filtresi. Python karsiligi: src/yitik/filtre.py
#include "yitik/filtre.hpp"

#include <algorithm>
#include <cmath>
#include <map>
#include <numeric>
#include <stdexcept>
#include <utility>

namespace yitik {

namespace {

constexpr double kPi = 3.14159265358979323846;

double logtoplamexp(const std::vector<double>& v) {
  double mx = -INFINITY;
  for (double d : v) mx = std::max(mx, d);
  if (!std::isfinite(mx)) return mx;
  double t = 0.0;
  for (double d : v) t += std::exp(d - mx);
  return mx + std::log(t);
}

std::vector<double> agirliklar(const std::vector<double>& logw) {
  const double lse = logtoplamexp(logw);
  std::vector<double> w(logw.size());
  double t = 0.0;
  for (size_t i = 0; i < w.size(); ++i) {
    w[i] = std::exp(logw[i] - lse);
    t += w[i];
  }
  for (double& d : w) d /= t;
  return w;
}

struct Yayilim {
  double ox = 0, oy = 0, std_m = 0;  // std_m: en belirsiz yondeki standart sapma
};

Yayilim yayilim(const std::vector<double>& x, const std::vector<double>& y, const std::vector<double>& w) {
  Yayilim s;
  for (size_t i = 0; i < w.size(); ++i) {
    s.ox += w[i] * x[i];
    s.oy += w[i] * y[i];
  }
  double kxx = 0.0, kxy = 0.0, kyy = 0.0;
  for (size_t i = 0; i < w.size(); ++i) {
    const double dx = x[i] - s.ox, dy = y[i] - s.oy;
    kxx += w[i] * dx * dx;
    kxy += w[i] * dx * dy;
    kyy += w[i] * dy * dy;
  }
  const double en_buyuk = 0.5 * (kxx + kyy) + std::sqrt(0.25 * (kxx - kyy) * (kxx - kyy) + kxy * kxy);
  s.std_m = std::sqrt(std::max(en_buyuk, 0.0));
  return s;
}

double etkin_sayi(const std::vector<double>& w) {
  double t = 0.0;
  for (double d : w) t += d * d;
  return 1.0 / t;
}

}  // namespace

ParcacikFiltresi::ParcacikFiltresi(cv::Point2d on_konum, double on_std_m, FiltreAyari ayar, unsigned tohum)
    : ayar_(ayar), rng_(tohum) {
  if (ayar_.parcacik < 1) throw std::runtime_error("filtre: parcacik sayisi en az 1 olmali");
  const size_t k = static_cast<size_t>(ayar_.parcacik);
  std::normal_distribution<double> konum_dag(0.0, on_std_m), olcek_dag(0.0, ayar_.olcek_std),
      yon_dag(0.0, ayar_.yon_std);
  x_.resize(k);
  y_.resize(k);
  olcek_.resize(k);
  yon_.resize(k);
  for (size_t i = 0; i < k; ++i) {
    x_[i] = on_konum.x + konum_dag(rng_);
    y_[i] = on_konum.y + konum_dag(rng_);
  }
  for (size_t i = 0; i < k; ++i) olcek_[i] = 1.0 + olcek_dag(rng_);
  for (size_t i = 0; i < k; ++i) yon_[i] = yon_dag(rng_);
  logw_.assign(k, -std::log(static_cast<double>(k)));
}

void ParcacikFiltresi::ilerle(cv::Point2d artim_en, double std_m) {
  const size_t k = x_.size();
  std::normal_distribution<double> yuruyus(0.0, ayar_.yon_yuruyus), adim(0.0, std::max(ayar_.adim_std_m, std_m));
  for (size_t i = 0; i < k; ++i) yon_[i] += yuruyus(rng_);
  for (size_t i = 0; i < k; ++i) {
    const double c = std::cos(yon_[i]), s = std::sin(yon_[i]);
    x_[i] += olcek_[i] * (c * artim_en.x - s * artim_en.y) + adim(rng_);
    y_[i] += olcek_[i] * (s * artim_en.x + c * artim_en.y) + adim(rng_);
  }
}

void ParcacikFiltresi::guncelle(const std::vector<cv::Point2d>& konumlar, const std::vector<double>& olasiliklar,
                                const std::vector<double>& std_m) {
  if (olasiliklar.empty()) return;
  if (konumlar.size() != olasiliklar.size() || std_m.size() != olasiliklar.size())
    throw std::runtime_error("filtre: olcum dizilerinin boyutlari esit olmali");
  const size_t k = x_.size(), m = olasiliklar.size();
  std::vector<double> p(m), sd(m);
  double toplam_p = 0.0;
  for (size_t j = 0; j < m; ++j) {
    p[j] = std::clamp(olasiliklar[j], 0.0, 1.0);
    sd[j] = std::max(std_m[j], 1e-3);
    toplam_p += p[j];
  }
  const double aykiri = std::max(1.0 - toplam_p, 0.0);
  const double log_ayk = std::log(std::max(aykiri * ayar_.aykiri_yogunluk, 1e-300));
  std::vector<double> terim(m + 1), acik(m), acik_parcacik(k);
  const double log_w_toplam = logtoplamexp(logw_);
  for (size_t i = 0; i < k; ++i) {
    for (size_t j = 0; j < m; ++j) {
      const double dx = x_[i] - konumlar[j].x, dy = y_[i] - konumlar[j].y;
      const double d2 = dx * dx + dy * dy;
      terim[j] = std::log(std::max(p[j], 1e-300)) + (-d2 / (2.0 * sd[j] * sd[j]) - std::log(2.0 * kPi * sd[j] * sd[j]));
    }
    std::copy(terim.begin(), terim.begin() + static_cast<std::ptrdiff_t>(m), acik.begin());
    acik_parcacik[i] = logw_[i] + logtoplamexp(acik);
    terim[m] = log_ayk;
    logw_[i] += ayar_.yumusatma * logtoplamexp(terim);
  }
  // Olcumun filtrenin durdugu yerden aciklanma olasiligi; dusukse olcum filtreye karsi kanit sayilir
  const double log_acik = logtoplamexp(acik_parcacik) - log_w_toplam;
  const double destek = 1.0 / (1.0 + std::exp(std::clamp(log_ayk - log_acik, -700.0, 700.0)));
  karsi_kanit_ = destek >= 0.5 ? 0.0 : karsi_kanit_ + std::min(toplam_p, 1.0);
  normalle();

  if (ayar_.rastgele_oran > 0.0 && karsi_kanit_ >= ayar_.kurtarma_kaniti) {
    const long long adet = std::llround(std::nearbyint(ayar_.rastgele_oran * static_cast<double>(k)));
    if (adet <= 0 || toplam_p <= 0.0) return;
    const size_t mm = static_cast<size_t>(std::min<long long>(adet, static_cast<long long>(k)));
    std::discrete_distribution<size_t> secici(p.begin(), p.end());
    std::normal_distribution<double> norm(0.0, 1.0);
    std::vector<size_t> j(mm);
    for (auto& v : j) v = secici(rng_);
    std::vector<double> yx(mm), yy(mm);
    for (size_t t = 0; t < mm; ++t) {
      yx[t] = konumlar[j[t]].x + norm(rng_) * sd[j[t]];
      yy[t] = konumlar[j[t]].y + norm(rng_) * sd[j[t]];
    }
    // yerine koymadan secim: kismi Fisher-Yates
    std::vector<size_t> sira(k);
    std::iota(sira.begin(), sira.end(), size_t{0});
    for (size_t t = 0; t < mm; ++t) {
      std::uniform_int_distribution<size_t> d(t, k - 1);
      std::swap(sira[t], sira[d(rng_)]);
      x_[sira[t]] = yx[t];
      y_[sira[t]] = yy[t];
      logw_[sira[t]] = -std::log(static_cast<double>(k));
    }
    const double lse2 = logtoplamexp(logw_);
    for (double& d : logw_) d -= lse2;
  }
}

void ParcacikFiltresi::guncelle_harita(const cv::Mat& k, double x0, double y0, double hucre_m, double disari) {
  if (k.type() != CV_64F || k.rows < 2 || k.cols < 2 || hucre_m <= 0.0)
    throw std::runtime_error("filtre: kanit izgarasi en az 2x2 CV_64F olmali");
  for (size_t p = 0; p < x_.size(); ++p) {
    const double satir = (y0 - y_[p]) / hucre_m, sutun = (x_[p] - x0) / hucre_m;
    if (!(satir >= 0 && sutun >= 0 && satir <= k.rows - 1 && sutun <= k.cols - 1)) {
      logw_[p] += disari;
      continue;
    }
    const int i = std::min(static_cast<int>(satir), k.rows - 2), j = std::min(static_cast<int>(sutun), k.cols - 2);
    const double a = satir - i, b = sutun - j;
    logw_[p] += (1 - a) * ((1 - b) * k.at<double>(i, j) + b * k.at<double>(i, j + 1)) +
                a * ((1 - b) * k.at<double>(i + 1, j) + b * k.at<double>(i + 1, j + 1));
  }
  normalle();
}

void ParcacikFiltresi::normalle() {
  const double lse = logtoplamexp(logw_);
  for (double& d : logw_) d -= lse;
  if (etkin_sayi(agirliklar(logw_)) < static_cast<double>(logw_.size()) / 2.0) yeniden_ornekle();
}

void ParcacikFiltresi::yeniden_ornekle() {
  const size_t k = x_.size();
  const double kd = static_cast<double>(k);
  const auto w = agirliklar(logw_);
  std::vector<double> kum(k);
  std::partial_sum(w.begin(), w.end(), kum.begin());
  std::uniform_real_distribution<double> bir(0.0, 1.0);
  const double baslangic = bir(rng_);
  std::vector<size_t> idx(k);
  for (size_t i = 0; i < k; ++i) {
    const double konum = (baslangic + static_cast<double>(i)) / kd;
    const auto it = std::lower_bound(kum.begin(), kum.end(), konum);
    idx[i] = std::min(static_cast<size_t>(it - kum.begin()), k - 1);
  }
  double ox = 0.0, oy = 0.0;
  for (size_t i = 0; i < k; ++i) {
    ox += w[i] * x_[i];
    oy += w[i] * y_[i];
  }
  double vx = 0.0, vy = 0.0;
  for (size_t i = 0; i < k; ++i) {
    vx += w[i] * (x_[i] - ox) * (x_[i] - ox);
    vy += w[i] * (y_[i] - oy) * (y_[i] - oy);
  }
  const double olcek_k = std::pow(kd, -0.25);
  const double jx = std::max(0.1 * std::sqrt(std::max(vx, 0.0)) * olcek_k, 0.05);
  const double jy = std::max(0.1 * std::sqrt(std::max(vy, 0.0)) * olcek_k, 0.05);
  std::normal_distribution<double> norm(0.0, 1.0);
  std::vector<double> yx(k), yy(k), yolcek(k), yyon(k);
  for (size_t i = 0; i < k; ++i) {
    yx[i] = x_[idx[i]] + norm(rng_) * jx;
    yy[i] = y_[idx[i]] + norm(rng_) * jy;
  }
  std::normal_distribution<double> olcek_gur(0.0, 0.1 * ayar_.olcek_std * olcek_k);
  for (size_t i = 0; i < k; ++i) yolcek[i] = olcek_[idx[i]] + olcek_gur(rng_);
  std::normal_distribution<double> yon_gur(0.0, 0.1 * ayar_.yon_std * olcek_k);
  for (size_t i = 0; i < k; ++i) yyon[i] = yon_[idx[i]] + yon_gur(rng_);
  x_ = std::move(yx);
  y_ = std::move(yy);
  olcek_ = std::move(yolcek);
  yon_ = std::move(yyon);
  logw_.assign(k, -std::log(kd));
}

FiltreDurumu ParcacikFiltresi::kestirim() const {
  const size_t k = x_.size();
  const auto w = agirliklar(logw_);
  const Yayilim s = yayilim(x_, y_, w);
  FiltreDurumu d;
  d.e = s.ox;
  d.n = s.oy;
  d.std_m = s.std_m;
  d.ess = etkin_sayi(w);

  // 5 m hucrelerde en yogun kutle (leksikografik ilk en buyuk)
  std::map<std::pair<long long, long long>, double> kutle;
  for (size_t i = 0; i < k; ++i)
    kutle[{static_cast<long long>(std::floor(x_[i] / 5.0)), static_cast<long long>(std::floor(y_[i] / 5.0))}] += w[i];
  auto en = kutle.begin();
  for (auto it = kutle.begin(); it != kutle.end(); ++it)
    if (it->second > en->second) en = it;
  const double mx = (static_cast<double>(en->first.first) + 0.5) * 5.0;
  const double my = (static_cast<double>(en->first.second) + 0.5) * 5.0;
  double mk = 0.0, sx = 0.0, sy = 0.0;
  for (size_t i = 0; i < k; ++i) {
    const double dx = x_[i] - mx, dy = y_[i] - my;
    if (dx * dx + dy * dy <= 15.0 * 15.0) {
      mk += w[i];
      sx += w[i] * x_[i];
      sy += w[i] * y_[i];
    }
  }
  d.mod_kutle = mk;
  d.mod_e = mk > 0 ? sx / mk : mx;
  d.mod_n = mk > 0 ? sy / mk : my;
  return d;
}

double ParcacikFiltresi::kalan_yol(double yon, double std_siniri_m, double adim_m, double en_cok_m) const {
  const auto w = agirliklar(logw_);
  std::vector<double> x = x_, y = y_, aci = yon_;
  std::mt19937_64 rng(0);
  std::normal_distribution<double> yuruyus(0.0, ayar_.yon_yuruyus), adim(0.0, ayar_.adim_std_m);
  const int son = static_cast<int>(std::lround(en_cok_m / adim_m));
  for (int i = 0; i <= son; ++i) {
    if (yayilim(x, y, w).std_m > std_siniri_m) return std::max(0.0, (i - 1) * adim_m);
    for (size_t j = 0; j < x.size(); ++j) {
      aci[j] += yuruyus(rng);
      x[j] += olcek_[j] * adim_m * std::sin(yon - aci[j]) + adim(rng);
      y[j] += olcek_[j] * adim_m * std::cos(yon - aci[j]) + adim(rng);
    }
  }
  return en_cok_m;
}

}  // namespace yitik
