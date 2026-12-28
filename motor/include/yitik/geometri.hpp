#pragma once
// Kamera modeli, 4 serbestlik dereceli konum cozucu. Python karsiligi: src/yitik/kamera.py, src/yitik/konum.py
#include <array>
#include <optional>
#include <vector>

#include <opencv2/core.hpp>

namespace yitik {

struct Kamera {
  int genislik = 640;
  int yukseklik = 480;
  double yatay_fov = 0.0;  // radyan
  double f() const;
  cv::Matx33d K() const;
  // piksel (u,v) -> birim yukseklik yer ofseti (sag, ileri)
  std::vector<cv::Point2d> birim_yer(const std::vector<cv::Point2d>& uv, double pitch, double roll) const;
};

struct Poz {
  double e = 0, n = 0, h = 0, yaw = 0, pitch = 0, roll = 0;
};

std::vector<cv::Point2d> yere_izdusur(const Kamera&, const Poz&, const std::vector<cv::Point2d>& uv);
std::vector<cv::Point2d> goruntuye_izdusur(const Kamera&, const Poz&, const std::vector<cv::Point2d>& en);
cv::Matx33d yer_homografisi(const Kamera&, const Poz&);

struct KonumSonucu {
  double e = 0, n = 0, h = 0, yaw = 0;
  int ic_sayisi = 0;
  double ic_orani = 0, rms_m = 0, var_en = 0, yayilim = 0;
  std::vector<unsigned char> ic_maske;
};

struct KonumAyari {
  double esik_m = 3.0;
  int tekrar = 2000;
  double h_tolerans = 0.25;
  double yaw_tolerans = 0.5235987755982988;
  int en_az_ic = 6;
  unsigned tohum = 0;
};

std::optional<KonumSonucu> konum_coz(const Kamera&, const std::vector<cv::Point2d>& uv,
                                     const std::vector<cv::Point2d>& en, double pitch, double roll,
                                     std::optional<double> h_olcum, std::optional<double> yaw_olcum,
                                     const KonumAyari& ayar = {});

}  // namespace yitik
