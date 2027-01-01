// Parcacik filtresi testleri; altin veri: tests/veri/motor_altin.json (bolum d)
#include <doctest/doctest.h>

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <stdexcept>

#include <nlohmann/json.hpp>

#include "yitik/filtre.hpp"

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

std::vector<cv::Point2d> noktalar(const json& j) {
  std::vector<cv::Point2d> v;
  for (const auto& p : j) v.emplace_back(p.at(0).get<double>(), p.at(1).get<double>());
  return v;
}

}  // namespace

TEST_CASE("altin d: 40 adimlik yol python sonucuna yakin") {
  const json j = altin_yukle().at("d");
  const auto on = noktalar(json::array({j.at("on_konum")})).front();
  ParcacikFiltresi f(on, j.at("on_std_m"), FiltreAyari{}, 0);
  const auto& artimlar = j.at("artimlar");
  const auto& olcumler = j.at("olcumler");
  REQUIRE(artimlar.size() == olcumler.size());
  for (size_t i = 0; i < artimlar.size(); ++i) {
    f.ilerle({artimlar[i][0].get<double>(), artimlar[i][1].get<double>()});
    if (olcumler[i].is_null()) continue;
    f.guncelle(noktalar(olcumler[i].at("konumlar")), olcumler[i].at("olasiliklar").get<std::vector<double>>(),
               olcumler[i].at("std_m").get<std::vector<double>>());
  }
  const FiltreDurumu d = f.kestirim();
  const auto& py = j.at("sonuc");
  CHECK(std::hypot(d.e - py.at("e").get<double>(), d.n - py.at("n").get<double>()) <= 3.0);
  CHECK(std::hypot(d.e - j.at("gercek")[0].get<double>(), d.n - j.at("gercek")[1].get<double>()) <= 6.0);
  CHECK(f.kalan_yol(0.7) == doctest::Approx(py.at("kalan_yol_m").get<double>()).epsilon(0.12));
}

TEST_CASE("filtre: haritasiz kalan yol belirsizlikle kisalir ve filtreyi degistirmez") {
  ParcacikFiltresi f({0.0, 0.0}, 4.0, FiltreAyari{}, 3), g({0.0, 0.0}, 4.0, FiltreAyari{}, 3);
  const double yol = f.kalan_yol(0.7);
  CHECK(yol > 300.0);
  CHECK(yol < 900.0);
  f.ilerle({20.0, 0.0});
  g.ilerle({20.0, 0.0});
  CHECK(f.kestirim().e == g.kestirim().e);
  CHECK(ParcacikFiltresi({0.0, 0.0}, 15.0, FiltreAyari{}, 3).kalan_yol(0.7) < yol);
  CHECK(ParcacikFiltresi({0.0, 0.0}, 30.0, FiltreAyari{}, 3).kalan_yol(0.7) == 0.0);
}

TEST_CASE("filtre: baslangic, ilerleme ve olcum cekimi") {
  ParcacikFiltresi f({1000.0, 2000.0}, 2.0, FiltreAyari{}, 7);
  const auto d0 = f.kestirim();
  CHECK(std::hypot(d0.e - 1000.0, d0.n - 2000.0) < 0.5);
  CHECK(d0.ess == doctest::Approx(1500.0).epsilon(1e-6));
  f.ilerle({10.0, 0.0});
  const auto d1 = f.kestirim();
  CHECK(std::hypot(d1.e - 1010.0, d1.n - 2000.0) < 1.5);
  f.guncelle(std::vector<cv::Point2d>{{1012.0, 2002.0}}, std::vector<double>{0.95}, std::vector<double>{2.0});
  const auto d2 = f.kestirim();
  CHECK(std::hypot(d2.e - 1011.0, d2.n - 2001.0) < 1.5);
  CHECK(d2.std_m > 0.0);
  f.guncelle({}, std::vector<double>{}, std::vector<double>{});  // bos olcum durumu degistirmez
  CHECK(f.kestirim().e == doctest::Approx(d2.e));
  CHECK_THROWS_AS(f.guncelle(std::vector<cv::Point2d>{{0.0, 0.0}}, std::vector<double>{0.5, 0.5},
                             std::vector<double>{1.0}),
                  std::runtime_error);
}

namespace {

FiltreAyari kurtarma_ayari() {  // ADR 0012, ikinci tur; varsayilan degil
  FiltreAyari a;
  a.yumusatma = 0.5;
  a.rastgele_oran = 0.02;
  return a;
}

}  // namespace

TEST_CASE("filtre: kurtarma acikken yanlis yerden kurtulur, varsayilan ayarda kalir") {
  for (const bool acik : {true, false}) {
    ParcacikFiltresi f({300.0, 0.0}, 5.0, acik ? kurtarma_ayari() : FiltreAyari{}, 11);
    for (int i = 1; i <= 15; ++i) {
      f.ilerle({20.0, 0.0});
      f.guncelle(std::vector<cv::Point2d>{{20.0 * i, 0.0}}, std::vector<double>{0.6}, std::vector<double>{5.0});
    }
    const auto d = f.kestirim();
    const double hata = std::hypot(d.e - 300.0, d.n);
    CHECK((acik ? hata < 25.0 : hata > 100.0));
  }
}

TEST_CASE("filtre: tek guclu ya da zayif yanlis eslesmeler oturmus filtrenin belirsizligini patlatmaz") {
  for (const bool guclu : {true, false}) {
    ParcacikFiltresi f({0.0, 0.0}, 10.0, kurtarma_ayari(), 12);
    double e = 0.0;
    for (int i = 0; i < 5; ++i) {
      e += 20.0;
      f.ilerle({20.0, 0.0});
      f.guncelle(std::vector<cv::Point2d>{{e, 0.0}}, std::vector<double>{0.95}, std::vector<double>{5.0});
    }
    for (int i = 0; i < 6; ++i) {
      e += 20.0;
      f.ilerle({20.0, 0.0});
      const double uzak = (guclu && i % 2 == 1) ? 0.0 : 180.0;
      f.guncelle(std::vector<cv::Point2d>{{e, uzak}}, std::vector<double>{guclu ? 0.98 : 0.1},
                 std::vector<double>{5.0});
      const auto d = f.kestirim();
      CHECK(d.std_m < 12.5);
      CHECK(std::hypot(d.e - e, d.n) < 25.0);
    }
  }
}
