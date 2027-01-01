// Aday ozellikleri, olasilik ve hata siniri. Python karsiligi: src/yitik/guven.py, scripts/guven_ortak.py
#include "yitik/guven.hpp"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <limits>
#include <numeric>
#include <sstream>
#include <stdexcept>

#include <nlohmann/json.hpp>

namespace yitik {

namespace {

const std::vector<std::string> kAdayOzellikleri = {"log_ic", "ic_orani", "log_eslesme", "rms",     "yayilim", "aday_skoru",
                                                   "skor_sirasi", "ic_payi", "destek", "yaw_fark", "h_fark"};
constexpr double kDestekYaricapiM = 25.0;
constexpr double kPi = 3.14159265358979323846;

// Python (a - b + pi) % (2 pi) - pi isaretine uygun mutlak aci farki
double aci_farki(double a, double b) {
  const double iki_pi = 2.0 * kPi;
  double mod = std::fmod(a - b + kPi, iki_pi);
  if (mod < 0.0) mod += iki_pi;
  return std::abs(mod - kPi);
}

std::vector<double> sayi_dizisi(const nlohmann::json& j, const char* ad) {
  if (!j.contains(ad) || !j.at(ad).is_array()) throw std::runtime_error(std::string("guven paketi: dizi eksik: ") + ad);
  std::vector<double> d;
  for (const auto& v : j.at(ad)) {
    if (!v.is_number()) throw std::runtime_error(std::string("guven paketi: sayi bekleniyordu: ") + ad);
    d.push_back(v.get<double>());
  }
  return d;
}

double sayi(const nlohmann::json& j, const char* ad) {
  if (!j.contains(ad) || !j.at(ad).is_number())
    throw std::runtime_error(std::string("guven paketi: sayi eksik: ") + ad);
  return j.at(ad).get<double>();
}

}  // namespace

double GuvenPaketi::Dogrusal::deger(const std::vector<double>& x) const {
  double z = sabit;
  for (size_t i = 0; i < x.size() && i < katsayi.size(); ++i) z += (x[i] - ort[i]) / olcek[i] * katsayi[i];
  return z;
}

GuvenPaketi GuvenPaketi::oku(const std::string& json_yolu) {
  std::ifstream dosya(json_yolu);
  if (!dosya) throw std::runtime_error("guven paketi dosyasi acilamadi: " + json_yolu);
  std::stringstream tampon;
  tampon << dosya.rdbuf();
  return coz(tampon.str());
}

GuvenPaketi GuvenPaketi::coz(const std::string& json_metni) {
  nlohmann::json j;
  try {
    j = nlohmann::json::parse(json_metni);
  } catch (const nlohmann::json::exception& hata) {
    throw std::runtime_error(std::string("guven paketi json hatasi: ") + hata.what());
  }
  try {
    if (!j.contains("ozellikler") || j.at("ozellikler").get<std::vector<std::string>>() != kAdayOzellikleri)
      throw std::runtime_error("guven paketi: ozellik adlari derlenmis listeyle uyusmuyor");
    GuvenPaketi p;
    const auto& o = j.at("olasilik");
    p.olasilik_.ort = sayi_dizisi(o, "mean");
    p.olasilik_.olcek = sayi_dizisi(o, "scale");
    p.olasilik_.katsayi = sayi_dizisi(o, "coef");
    p.olasilik_.sabit = sayi(o, "intercept");
    const size_t d = kAdayOzellikleri.size();
    if (p.olasilik_.ort.size() != d || p.olasilik_.olcek.size() != d || p.olasilik_.katsayi.size() != d)
      throw std::runtime_error("guven paketi: olasilik modeli boyutu hatali");

    const auto& c = j.at("olcek");
    p.olcek_turu_ = c.at("tur").get<std::string>();
    if (p.olcek_turu_ == "ic") {
      p.sinirlar_ = sayi_dizisi(c, "sinirlar");
      p.degerler_ = sayi_dizisi(c, "degerler");
      if (p.degerler_.size() != p.sinirlar_.size() + 1)
        throw std::runtime_error("guven paketi: olcek sinir/deger sayilari uyusmuyor");
    } else if (p.olcek_turu_ == "dogrusal") {
      p.olcek_.ort = sayi_dizisi(c, "mean");
      p.olcek_.olcek = sayi_dizisi(c, "scale");
      p.olcek_.katsayi = sayi_dizisi(c, "coef");
      p.olcek_.sabit = sayi(c, "intercept");
      if (p.olcek_.ort.size() != d || p.olcek_.olcek.size() != d || p.olcek_.katsayi.size() != d)
        throw std::runtime_error("guven paketi: olcek modeli boyutu hatali");
    } else if (p.olcek_turu_ != "sabit") {
      throw std::runtime_error("guven paketi: bilinmeyen olcek turu: " + p.olcek_turu_);
    }
    // null: egitimde yeterli grup yok, sinir verilemez
    p.esik_ = j.at("esik").is_null() ? INFINITY : sayi(j, "esik");
    p.yerlesimli_ = j.value("arama", "ozet") == "yerlesim";
    return p;
  } catch (const nlohmann::json::exception& hata) {
    throw std::runtime_error(std::string("guven paketi bicim hatasi: ") + hata.what());
  }
}

void GuvenPaketi::denetle(bool yerlesimli_harita) const {
  if (yerlesimli_harita != yerlesimli_) {
    throw std::runtime_error("Harita ile guven paketi ayni arama icin kurulmamis (ozet / yerlesim)");
  }
}

std::vector<std::vector<double>> GuvenPaketi::ozellikler(const std::vector<Aday>& adaylar, double olc_yaw,
                                                         double olc_h) const {
  std::vector<std::vector<double>> x;
  const size_t n = adaylar.size();
  if (n == 0) return x;

  // skor sirasi: azalan skor, esitlikte kararli
  std::vector<size_t> sira_idx(n);
  std::iota(sira_idx.begin(), sira_idx.end(), size_t{0});
  std::stable_sort(sira_idx.begin(), sira_idx.end(),
                   [&](size_t a, size_t b) { return -adaylar[a].skor < -adaylar[b].skor; });
  std::vector<double> sira(n);
  for (size_t k = 0; k < n; ++k) sira[sira_idx[k]] = static_cast<double>(k);

  std::vector<size_t> gecerli;
  for (size_t i = 0; i < n; ++i)
    if (adaylar[i].konum) gecerli.push_back(i);
  const size_t m = gecerli.size();
  if (m == 0) return x;

  std::vector<double> icler(m);
  double toplam_ic = 0.0;
  for (size_t k = 0; k < m; ++k) {
    icler[k] = std::max(static_cast<double>(adaylar[gecerli[k]].konum->ic_sayisi), 0.0);
    toplam_ic += icler[k];
  }
  x.reserve(m);
  for (size_t k = 0; k < m; ++k) {
    const Aday& aday = adaylar[gecerli[k]];
    const KonumSonucu& kn = *aday.konum;
    double yakin_ic = 0.0;
    for (size_t j = 0; j < m; ++j) {
      const auto& kj = *adaylar[gecerli[j]].konum;
      if (std::hypot(kn.e - kj.e, kn.n - kj.n) <= kDestekYaricapiM) yakin_ic += icler[j];
    }
    const double ic_payi = toplam_ic > 0.0 ? icler[k] / toplam_ic : 0.0;
    const double destek = toplam_ic > 0.0 ? yakin_ic / toplam_ic : 0.0;
    x.push_back({std::log1p(icler[k]), kn.ic_orani, std::log1p(std::max(static_cast<double>(aday.eslesme), 0.0)),
                 kn.rms_m, kn.yayilim, aday.skor, sira[gecerli[k]], ic_payi, destek, aci_farki(kn.yaw, olc_yaw),
                 std::abs(kn.h - olc_h)});
  }
  return x;
}

Karar GuvenPaketi::karar(const std::vector<Aday>& adaylar, double olc_yaw, double olc_h) const {
  Karar k;
  k.pl_m = std::numeric_limits<double>::infinity();
  const auto x = ozellikler(adaylar, olc_yaw, olc_h);
  if (x.empty()) return k;

  std::vector<size_t> gecerli;
  for (size_t i = 0; i < adaylar.size(); ++i)
    if (adaylar[i].konum) gecerli.push_back(i);

  for (size_t i = 0; i < x.size(); ++i) {
    const auto& kn = *adaylar[gecerli[i]].konum;
    k.konumlar.emplace_back(kn.e, kn.n);
    const double z = std::clamp(olasilik_.deger(x[i]), -500.0, 500.0);
    k.olasiliklar.push_back(1.0 / (1.0 + std::exp(-z)));
  }
  // eslestiricinin secimi: en cok ic noktali aday, esitlikte artigi (rms, 3. sutun) kucuk olan
  size_t en = 0;
  for (size_t i = 1; i < x.size(); ++i)
    if (x[i][0] > x[en][0] || (x[i][0] == x[en][0] && x[i][3] < x[en][3])) en = i;

  const double ic = std::expm1(x[en][0]);
  double olcek = 1.0;
  if (olcek_turu_ == "ic") {
    const auto it = std::upper_bound(sinirlar_.begin(), sinirlar_.end(), ic);
    olcek = degerler_[static_cast<size_t>(it - sinirlar_.begin())];
  } else if (olcek_turu_ == "dogrusal") {
    const double tahmin = std::clamp(olcek_.deger(x[en]), -20.0, 20.0);
    olcek = std::clamp(std::expm1(tahmin), 1.0, 2000.0);
  }
  const auto& kn = *adaylar[gecerli[en]].konum;
  k.konum_var = true;
  k.konum = Poz{kn.e, kn.n, kn.h, kn.yaw, 0.0, 0.0};
  k.p = k.olasiliklar[en];
  k.pl_m = esik_ * olcek;
  k.secilen = static_cast<int>(gecerli[en]);
  return k;
}

}  // namespace yitik
