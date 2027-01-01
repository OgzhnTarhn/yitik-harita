// Python karsiligi: src/yitik/yerlesim.py, src/yitik/kanit.py, src/yitik/genis_gorus.py
#include "yitik/yerlesim.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace yitik {
namespace {

constexpr double kYaslamaM = 40.0;
constexpr int kEnAzYer = 50;

}  // namespace

std::vector<Tepe> tepeler(const SkorHaritasi& h, cv::Point2d merkez, double yaricap_m, int k, double aralik_m) {
  cv::Mat s = h.skor.clone();
  const auto yer = [&h](int i, int j) { return cv::Point2d(h.x0 + j * h.hucre_m, h.y0 - i * h.hucre_m); };
  const float bos = -std::numeric_limits<float>::infinity();
  const auto sil = [&](cv::Point2d m, double r, bool icerisi) {
    for (int i = 0; i < s.rows; ++i) {
      float* satir = s.ptr<float>(i);
      for (int j = 0; j < s.cols; ++j) {
        const cv::Point2d d = yer(i, j) - m;
        const double uzak = std::hypot(d.x, d.y);
        if (icerisi ? uzak < r : uzak > r) satir[j] = bos;
      }
    }
  };
  sil(merkez, yaricap_m, false);
  std::vector<Tepe> cikti;
  while (static_cast<int>(cikti.size()) < k) {
    float en = bos;
    int ei = -1, ej = -1;
    for (int i = 0; i < s.rows; ++i) {
      const float* satir = s.ptr<float>(i);
      for (int j = 0; j < s.cols; ++j) {
        if (satir[j] > en) {
          en = satir[j];
          ei = i;
          ej = j;
        }
      }
    }
    if (ei < 0) break;
    cikti.push_back({yer(ei, ej), en});
    sil(cikti.back().yer, aralik_m, true);
  }
  return cikti;
}

std::vector<Tepe> yasla(const std::vector<Tepe>& adaylar, const std::vector<cv::Point2d>& izgara) {
  std::vector<Tepe> cikti;
  for (Tepe t : adaylar) {
    double en = std::numeric_limits<double>::infinity();
    cv::Point2d yakin;
    for (const auto& m : izgara) {
      const double uzak = std::hypot(m.x - t.yer.x, m.y - t.yer.y);
      if (uzak < en) {
        en = uzak;
        yakin = m;
      }
    }
    if (en <= kYaslamaM) t.yer = yakin;
    if (std::none_of(cikti.begin(), cikti.end(), [&t](const Tepe& c) { return c.yer == t.yer; })) cikti.push_back(t);
  }
  return cikti;
}

cv::Mat hucre_maskesi(const cv::Mat& rgb, int n, double en_az) {
  cv::Mat cikti(n, n, CV_8U);
  std::vector<int> r(static_cast<size_t>(n) + 1), c(static_cast<size_t>(n) + 1);
  for (int i = 0; i <= n; ++i) {
    r[static_cast<size_t>(i)] = static_cast<int>(std::nearbyint(static_cast<double>(i) * rgb.rows / n));
    c[static_cast<size_t>(i)] = static_cast<int>(std::nearbyint(static_cast<double>(i) * rgb.cols / n));
  }
  for (int i = 0; i < n; ++i) {
    for (int j = 0; j < n; ++j) {
      const int r0 = r[static_cast<size_t>(i)], r1 = r[static_cast<size_t>(i) + 1];
      const int c0 = c[static_cast<size_t>(j)], c1 = c[static_cast<size_t>(j) + 1];
      int dolu = 0;
      for (int y = r0; y < r1; ++y) {
        const cv::Vec3b* satir = rgb.ptr<cv::Vec3b>(y);
        for (int x = c0; x < c1; ++x) dolu += satir[x] != cv::Vec3b(0, 0, 0);
      }
      cikti.at<uchar>(i, j) = dolu >= en_az * ((r1 - r0) * (c1 - c0));
    }
  }
  return cikti;
}

bool kanit_uygula(ParcacikFiltresi& filtre, const SkorHaritasi& h, const KanitAyari& a) {
  const auto d = filtre.kestirim();
  const double s = (h.y0 - d.n) / h.hucre_m, t = (d.e - h.x0) / h.hucre_m;
  const int n = static_cast<int>(a.yaricap_m / h.hucre_m) + 1;
  const int i0 = std::max(0, static_cast<int>(s) - n), j0 = std::max(0, static_cast<int>(t) - n);
  const int i1 = std::min(h.skor.rows, static_cast<int>(s) + n + 2), j1 = std::min(h.skor.cols, static_cast<int>(t) + n + 2);
  if (i1 - i0 < 2 || j1 - j0 < 2) return false;
  cv::Mat k(i1 - i0, j1 - j0, CV_64F, cv::Scalar(std::numeric_limits<double>::quiet_NaN()));
  double toplam = 0.0;
  int adet = 0;
  for (int i = i0; i < i1; ++i) {
    for (int j = j0; j < j1; ++j) {
      const double v = h.skor.at<float>(i, j);
      if (!std::isfinite(v) || std::hypot(i - s, j - t) * h.hucre_m > a.yaricap_m) continue;
      k.at<double>(i - i0, j - j0) = v;
      toplam += v;
      ++adet;
    }
  }
  if (adet < kEnAzYer) return false;
  const double ort = toplam / adet, disari = a.agirlik * std::log(a.taban);
  double kare = 0.0;
  for (int i = 0; i < k.rows; ++i) {
    for (int j = 0; j < k.cols; ++j) {
      const double v = k.at<double>(i, j);
      if (std::isfinite(v)) kare += (v - ort) * (v - ort);
    }
  }
  const double std_s = std::max(std::sqrt(kare / adet), 1e-6);
  for (int i = 0; i < k.rows; ++i) {
    for (int j = 0; j < k.cols; ++j) {
      double& v = k.at<double>(i, j);
      if (!std::isfinite(v)) {
        v = disari;
        continue;
      }
      const double us = std::min(a.egim * (v - ort) / std_s - a.kayma, 20.0);
      v = a.agirlik * std::log(a.taban + (1.0 - a.taban) * std::exp(us));
    }
  }
  filtre.guncelle_harita(k, h.x0 + j0 * h.hucre_m, h.y0 - i0 * h.hucre_m, h.hucre_m, disari);
  return true;
}

void GenisParca::kaydir(std::optional<cv::Point2d> artim) {
  if (!artim) son_.clear();
  for (auto& [parca, yol] : son_) yol += *artim;
}

cv::Mat GenisParca::ekle(const cv::Mat& parca, std::optional<cv::Point2d> artim) {
  kaydir(artim);
  son_.emplace_back(parca.clone(), cv::Point2d(0, 0));
  while (son_.size() > adet_) son_.pop_front();
  cv::Mat cikti = cv::Mat::zeros(parca.size(), parca.type());
  for (const auto& [p, yol] : son_) {  // eskiden yeniye: ustte en yeni kare kalir
    const int sag = static_cast<int>(std::nearbyint(-yol.x / gsd_)), asagi = static_cast<int>(std::nearbyint(yol.y / gsd_));
    for (int i = std::max(0, asagi); i < std::min(p.rows, p.rows + asagi); ++i) {
      const cv::Vec3b* kaynak = p.ptr<cv::Vec3b>(i - asagi);
      cv::Vec3b* hedef = cikti.ptr<cv::Vec3b>(i);
      for (int j = std::max(0, sag); j < std::min(p.cols, p.cols + sag); ++j) {
        if (kaynak[j - sag] != cv::Vec3b(0, 0, 0)) hedef[j] = kaynak[j - sag];
      }
    }
  }
  return cikti;
}

}  // namespace yitik
