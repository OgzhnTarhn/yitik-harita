#pragma once
// Yerlesimli arama, butun yerlerin kaniti ve dort karelik gorus (ADR 0023).
// Python karsiligi: src/yitik/yerlesim.py, src/yitik/kanit.py, src/yitik/genis_gorus.py
#include <deque>
#include <optional>
#include <utility>
#include <vector>

#include <opencv2/core.hpp>

#include "yitik/filtre.hpp"

namespace yitik {

constexpr int kHucre = 16;        // karenin bir kenarindaki hucre
constexpr int kHucreBoyut = 384;  // hucre taniminin uzunlugu

// Kare merkezi her hucre kosesine konunca benzerlik; (i, j) -> (x0 + j hucre_m, y0 - i hucre_m). Bos yer: -sonsuz
struct SkorHaritasi {
  cv::Mat skor;  // CV_32F
  double x0 = 0, y0 = 0, hucre_m = 1;
};

struct Tepe {
  cv::Point2d yer;
  double skor = 0;
};

// Yaricap icindeki en yuksek k tepe; aralari en az aralik_m
std::vector<Tepe> tepeler(const SkorHaritasi&, cv::Point2d merkez, double yaricap_m, int k, double aralik_m = 60.0);
// Adayi, harita noktalari ucustan once hesaplanmis en yakin merkeze tasir (en cok 40 m); ayni yere dusenler tekilesir
std::vector<Tepe> yasla(const std::vector<Tepe>&, const std::vector<cv::Point2d>& izgara);

// Hucrelerin ne kadari goruntuyle dolu: CV_8U n x n, 0/1. rgb'de siyah piksel bos sayilir
cv::Mat hucre_maskesi(const cv::Mat& rgb, int n = kHucre, double en_az = 0.9);

struct KanitAyari {
  double egim = 2.5, kayma = 4.5, taban = 0.1, agirlik = 0.25, yaricap_m = 300.0;
};
// Skoru, filtrenin durdugu yerin cevresindeki ortalama ve yayilima gore kanita cevirip filtreye isler
bool kanit_uygula(ParcacikFiltresi&, const SkorHaritasi&, const KanitAyari& ayar = {});

// Son karelerin kuzeye cevrilmis parcalarini, arada gidilen yol kadar kaydirip ust uste koyar
class GenisParca {
 public:
  explicit GenisParca(double gsd, size_t adet = 4) : gsd_(gsd), adet_(adet) {}
  // artim: onceki kareden bu yana gidilen (dogu, kuzey) metre; bos ise hareket bilinmiyor, eskiler birakilir
  cv::Mat ekle(const cv::Mat& parca, std::optional<cv::Point2d> artim);
  void kaydir(std::optional<cv::Point2d> artim);  // goruntusuz adim

 private:
  double gsd_;
  size_t adet_;
  std::deque<std::pair<cv::Mat, cv::Point2d>> son_;
};

}  // namespace yitik
