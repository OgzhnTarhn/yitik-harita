#include <doctest/doctest.h>

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <limits>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>
#include <opencv2/core.hpp>

#include "yitik/filtre.hpp"
#include "yitik/yerlesim.hpp"

namespace {

nlohmann::json altin_f() {
  const char* yol = std::getenv("YITIK_ALTIN");
  std::ifstream akis(yol ? yol : YITIK_ALTIN_VARSAYILAN);
  REQUIRE(akis);
  return nlohmann::json::parse(akis).at("f");
}

yitik::SkorHaritasi skor_oku(const nlohmann::json& j) {
  yitik::SkorHaritasi h{cv::Mat(j.at("satir"), j.at("sutun"), CV_32F), j.at("x0"), j.at("y0"), j.at("hucre_m")};
  const auto& v = j.at("deger");
  for (size_t i = 0; i < v.size(); ++i)
    h.skor.ptr<float>()[i] = v[i].is_null() ? -std::numeric_limits<float>::infinity() : v[i].get<float>();
  return h;
}

// Python testindeki desen() ile ayni, kaydirilmis ve bir kosesi bos
cv::Mat parca(int kayma) {
  cv::Mat m(100, 120, CV_8UC3);
  for (int r = 0; r < 100; ++r) {
    const int q = ((r - kayma) % 100 + 100) % 100;
    for (int c = 0; c < 120; ++c)
      for (int k = 0; k < 3; ++k)
        m.at<cv::Vec3b>(r, c)[k] = (q < 33 && c < 41) ? 0 : static_cast<uchar>((q * 7 + c * 13 + k * 31 + q * c) % 256);
  }
  return m;
}

}  // namespace

TEST_CASE("altin f: tepeler ve kanit Python ile ayni") {
  const auto j = altin_f();
  const auto h = skor_oku(j.at("skor"));
  const cv::Point2d merkez(j.at("merkez")[0], j.at("merkez")[1]);
  const auto t = yitik::tepeler(h, merkez, j.at("yaricap_m"), 5);
  REQUIRE(t.size() == j.at("tepeler").size());
  for (size_t i = 0; i < t.size(); ++i) {
    CHECK(t[i].yer.x == doctest::Approx(j.at("tepeler")[i].at("yer")[0].get<double>()));
    CHECK(t[i].yer.y == doctest::Approx(j.at("tepeler")[i].at("yer")[1].get<double>()));
    CHECK(t[i].skor == doctest::Approx(j.at("tepeler")[i].at("skor").get<double>()).epsilon(1e-6));
  }
  yitik::KanitAyari ayar;
  ayar.yaricap_m = j.at("yaricap_m");
  yitik::ParcacikFiltresi f(merkez, 60.0);
  for (int i = 0; i < 6; ++i) REQUIRE(yitik::kanit_uygula(f, h, ayar));
  const auto d = f.kestirim();
  const auto& s = j.at("filtre");  // rastgele diziler farkli; dagilim ayni yere toplanmali
  CHECK(std::hypot(d.e - s.at("e").get<double>(), d.n - s.at("n").get<double>()) < 6.0);
  CHECK(d.std_m == doctest::Approx(s.at("std_m").get<double>()).epsilon(0.35));
}

TEST_CASE("kanit: harita uzaktaysa filtreye dokunulmaz") {
  const auto h = skor_oku(altin_f().at("skor"));
  yitik::ParcacikFiltresi f({90000.0, 90000.0}, 10.0);
  const double once = f.kestirim().e;
  CHECK_FALSE(yitik::kanit_uygula(f, h));
  CHECK(f.kestirim().e == once);
}

TEST_CASE("altin f: dort karelik gorus ve dolu hucreler Python ile ayni") {
  const auto g = altin_f().at("genis");
  yitik::GenisParca genis(g.at("gsd"), g.at("adet").get<size_t>());
  cv::Mat cikti;
  for (size_t i = 0; i < g.at("artimlar").size(); ++i) {
    const auto& a = g.at("artimlar")[i];
    std::optional<cv::Point2d> artim;
    if (!a.is_null()) artim = cv::Point2d(a[0], a[1]);
    cikti = genis.ekle(parca(5 * static_cast<int>(i)), artim);
  }
  const auto rgb = g.at("rgb").get<std::vector<int>>();
  REQUIRE(rgb.size() == cikti.total() * 3);
  int farkli = 0;
  for (size_t i = 0; i < rgb.size(); ++i) farkli += cikti.data[i] != rgb[i];
  CHECK(farkli == 0);
  const cv::Mat dolu = yitik::hucre_maskesi(cikti);
  const auto beklenen = g.at("dolu").get<std::vector<int>>();
  for (size_t i = 0; i < beklenen.size(); ++i) CHECK(static_cast<int>(dolu.data[i]) == beklenen[i]);
}

TEST_CASE("yasla: hazir merkeze tasir, ayni merkeze dusen ikinci aday atilir") {
  const std::vector<cv::Point2d> izgara = {{0, 0}, {50, 0}};
  const auto t = yitik::yasla({{{3, 4}, 0.9}, {{10, -5}, 0.8}, {{300, 300}, 0.7}}, izgara);
  REQUIRE(t.size() == 2);
  CHECK(t[0].yer == cv::Point2d(0, 0));
  CHECK(t[1].yer == cv::Point2d(300, 300));
}

TEST_CASE("genis gorus: goruntusuz adimda hareket bilinmiyorsa eski kareler birakilir") {
  const cv::Mat once(40, 40, CV_8UC3, cv::Scalar::all(200)), simdi = cv::Mat::zeros(40, 40, CV_8UC3);
  yitik::GenisParca bilinen(0.6), bilinmeyen(0.6);
  bilinen.ekle(once, std::nullopt);
  bilinmeyen.ekle(once, std::nullopt);
  bilinen.kaydir(cv::Point2d(0, 0));
  bilinmeyen.kaydir(std::nullopt);
  CHECK(cv::countNonZero(bilinen.ekle(simdi, cv::Point2d(0, 0)).reshape(1)) == 40 * 40 * 3);
  CHECK(cv::countNonZero(bilinmeyen.ekle(simdi, cv::Point2d(0, 0)).reshape(1)) == 0);
}
