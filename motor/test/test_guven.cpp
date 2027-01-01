// Guven paketi testleri; altin veri: tests/veri/motor_altin.json (bolum c)
#include <doctest/doctest.h>

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <limits>
#include <stdexcept>

#include <nlohmann/json.hpp>

#include "yitik/guven.hpp"

using namespace yitik;
using nlohmann::json;

namespace {

json altin_yukle() {
  const char* ortam = std::getenv("YITIK_ALTIN");
  const std::string yol = ortam ? ortam : YITIK_ALTIN_VARSAYILAN;
  std::ifstream dosya(yol);
  if (!dosya) throw std::runtime_error("altin veri acilamadi: " + yol);
  return json::parse(dosya);
}

bool yakin(double a, double b, double goreli = 1e-6, double mutlak = 1e-9) {
  return std::abs(a - b) <= mutlak + goreli * std::abs(b);
}

std::vector<Aday> adaylar_oku(const json& kare) {
  std::vector<Aday> adaylar;
  for (const auto& a : kare.at("adaylar")) {
    Aday aday;
    aday.skor = a.at("skor");
    aday.eslesme = a.at("eslesme");
    if (!a.at("konum").is_null()) {
      const auto& k = a.at("konum");
      KonumSonucu s;
      s.e = k.at("e");
      s.n = k.at("n");
      s.h = k.at("h");
      s.yaw = k.at("yaw");
      s.ic_sayisi = k.at("ic");
      s.ic_orani = k.at("ic_orani");
      s.rms_m = k.at("rms");
      s.yayilim = k.at("yayilim");
      aday.konum = s;
    }
    adaylar.push_back(aday);
  }
  return adaylar;
}

}  // namespace

TEST_CASE("altin c: ozellikler, olasilik ve pl") {
  const json j = altin_yukle().at("c");
  for (const auto& paket_j : j.at("paketler")) {
    const GuvenPaketi paket = GuvenPaketi::coz(paket_j.at("paket").dump());
    size_t no = 0;
    for (const auto& kare : j.at("kareler")) {
      const auto& bek = paket_j.at("beklenen").at(no++);
      const auto adaylar = adaylar_oku(kare);
      const double olc_yaw = kare.at("olc_yaw"), olc_h = kare.at("olc_h");
      const auto x = paket.ozellikler(adaylar, olc_yaw, olc_h);
      const auto& bx = bek.at("ozellikler");
      REQUIRE(x.size() == bx.size());
      for (size_t i = 0; i < x.size(); ++i)
        for (size_t d = 0; d < x[i].size(); ++d) CHECK(yakin(x[i][d], bx[i][d].get<double>()));

      const Karar k = paket.karar(adaylar, olc_yaw, olc_h);
      const auto& bp = bek.at("p");
      REQUIRE(k.olasiliklar.size() == bp.size());
      for (size_t i = 0; i < bp.size(); ++i) CHECK(yakin(k.olasiliklar[i], bp[i].get<double>()));
      CHECK(k.secilen == bek.at("secilen").get<int>());
      CHECK(k.konum_var == !x.empty());
      if (x.empty()) {
        CHECK(std::isinf(k.pl_m));
        CHECK(bek.at("pl").is_null());
      } else {
        CHECK(yakin(k.p, bek.at("secilen_p").get<double>()));
        CHECK(yakin(k.pl_m, bek.at("pl").get<double>()));
      }
    }
  }
}

TEST_CASE("guven paketi: bozuk girdi hata verir") {
  CHECK_THROWS_AS(GuvenPaketi::oku("/yok/boyle/dosya.json"), std::runtime_error);
  CHECK_THROWS_AS(GuvenPaketi::coz("{"), std::runtime_error);
  CHECK_THROWS_AS(GuvenPaketi::coz(R"({"ozellikler":["a"],"olasilik":{},"olcek":{},"esik":1})"), std::runtime_error);
}

TEST_CASE("aday ozellikleri: bos ve konumsuz") {
  const json j = altin_yukle().at("c");
  const auto& p = j.at("paketler").at(0).at("paket");
  const GuvenPaketi paket = GuvenPaketi::coz(p.dump());
  CHECK(paket.ozellikler({}, 0.0, 100.0).empty());
  const Karar k = paket.karar({}, 0.0, 100.0);
  CHECK_FALSE(k.konum_var);
  CHECK(k.secilen == -1);
  CHECK(k.pl_m == std::numeric_limits<double>::infinity());
}

TEST_CASE("guven paketi: bos esik sinirsiz demektir") {
  const json j = altin_yukle().at("c");
  json p = j.at("paketler").at(0).at("paket");
  p["esik"] = nullptr;
  const GuvenPaketi paket = GuvenPaketi::coz(p.dump());
  for (const auto& kare : j.at("kareler")) {
    const Karar k = paket.karar(adaylar_oku(kare), kare.at("olc_yaw"), kare.at("olc_h"));
    CHECK(std::isinf(k.pl_m));
  }
}

TEST_CASE("guven paketi: baska arama icin kurulmus harita kabul edilmez") {
  json p = altin_yukle().at("c").at("paketler").at(0).at("paket");
  CHECK_NOTHROW(GuvenPaketi::coz(p.dump()).denetle(false));
  CHECK_THROWS_AS(GuvenPaketi::coz(p.dump()).denetle(true), std::runtime_error);
  p["arama"] = "yerlesim";
  CHECK_NOTHROW(GuvenPaketi::coz(p.dump()).denetle(true));
  CHECK_THROWS_AS(GuvenPaketi::coz(p.dump()).denetle(false), std::runtime_error);
}
