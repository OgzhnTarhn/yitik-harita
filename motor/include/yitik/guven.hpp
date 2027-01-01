#pragma once
// Aday ozellikleri, dogru olma olasiligi ve hata siniri (PL). Python karsiligi: src/yitik/guven.py, scripts/guven_ortak.py
#include <optional>
#include <string>
#include <vector>

#include "yitik/geometri.hpp"

namespace yitik {

struct Aday {
  cv::Point2d merkez;
  double skor = 0;
  int eslesme = 0;
  std::optional<KonumSonucu> konum;
};

struct Karar {
  bool konum_var = false;
  Poz konum;                         // secilen adayin e, n, h, yaw degerleri
  double p = 0;                      // secilen adayin dogru olma olasiligi
  double pl_m = 0;                   // hata siniri; konum yoksa +sonsuz
  int secilen = -1;                  // adaylar vektorundeki sira
  std::vector<cv::Point2d> konumlar;  // konumu bulunan adaylar
  std::vector<double> olasiliklar;
};

class GuvenPaketi {
 public:
  static GuvenPaketi oku(const std::string& json_yolu);
  static GuvenPaketi coz(const std::string& json_metni);
  Karar karar(const std::vector<Aday>& adaylar, double olc_yaw, double olc_h) const;
  // konumu bulunan her aday icin ADAY_OZELLIKLERI sirasinda ozellik satiri
  std::vector<std::vector<double>> ozellikler(const std::vector<Aday>& adaylar, double olc_yaw, double olc_h) const;
  // Aday skorunun olcegi aramaya bagli: paket baska arama icin kurulduysa hata verir
  void denetle(bool yerlesimli_harita) const;

 private:
  struct Dogrusal {
    std::vector<double> ort, olcek, katsayi;
    double sabit = 0;
    double deger(const std::vector<double>& x) const;
  };
  Dogrusal olasilik_, olcek_;
  std::string olcek_turu_;                // "sabit" | "ic" | "dogrusal"
  std::vector<double> sinirlar_, degerler_;  // "ic" turu: basamakli olcek
  double esik_ = 0;
  bool yerlesimli_ = false;  // json'da "arama": "yerlesim"
};

}  // namespace yitik
