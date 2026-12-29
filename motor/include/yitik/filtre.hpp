#pragma once
// Parcacik filtresi. Python karsiligi: src/yitik/filtre.py
#include <random>
#include <vector>

#include <opencv2/core.hpp>

namespace yitik {

struct FiltreAyari {
  int parcacik = 1500;
  double olcek_std = 0.02;
  double yon_std = 0.03490658503988659;
  double yon_yuruyus = 0.008726646259971648;
  double adim_std_m = 0.5;
  double aykiri_yogunluk = 1.0 / (600.0 * 600.0);
  double yumusatma = 1.0;  // 1: her karenin kaniti tam sayilir; 0.5 denendi, varsayilan olmadi (ADR 0012)
  double rastgele_oran = 0.0;  // kurtarma payi; 0: kapali, gereksiz durusa yol acti (ADR 0012)
  // filtreyi desteklemeyen art arda olcumlerin toplam olasiligi buna varinca kurtarma baslar
  double kurtarma_kaniti = 2.0;
};

struct FiltreDurumu {
  double e = 0, n = 0, std_m = 0, ess = 0, mod_e = 0, mod_n = 0, mod_kutle = 0;
};

class ParcacikFiltresi {
 public:
  ParcacikFiltresi(cv::Point2d on_konum, double on_std_m, FiltreAyari ayar = {}, unsigned tohum = 0);
  void ilerle(cv::Point2d artim_en);
  void guncelle(const std::vector<cv::Point2d>& konumlar, const std::vector<double>& olasiliklar,
                const std::vector<double>& std_m);
  FiltreDurumu kestirim() const;

 private:
  FiltreAyari ayar_;
  std::mt19937_64 rng_;
  std::vector<double> x_, y_, olcek_, yon_, logw_;
  double karsi_kanit_ = 0.0;
  void yeniden_ornekle();
};

}  // namespace yitik
