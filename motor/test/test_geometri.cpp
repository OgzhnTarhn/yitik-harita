// Kamera ve konum cozucu testleri; altin veri: tests/veri/motor_altin.json (bolum a ve b)
#include <doctest/doctest.h>

#include <chrono>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <random>
#include <stdexcept>

#include <nlohmann/json.hpp>

#include "yitik/geometri.hpp"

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

Kamera kamera_oku(const json& j) {
  Kamera k;
  k.genislik = j.at("genislik").get<int>();
  k.yukseklik = j.at("yukseklik").get<int>();
  k.yatay_fov = j.at("yatay_fov").get<double>();
  return k;
}

std::vector<cv::Point2d> noktalar(const json& j) {
  std::vector<cv::Point2d> v;
  for (const auto& p : j) v.emplace_back(p.at(0).get<double>(), p.at(1).get<double>());
  return v;
}

Poz poz_oku(const json& j) {
  return Poz{j.at("e"), j.at("n"), j.at("h"), j.at("yaw"), j.at("pitch"), j.at("roll")};
}

void noktalar_yakin(const std::vector<cv::Point2d>& a, const json& b) {
  const auto beklenen = noktalar(b);
  REQUIRE(a.size() == beklenen.size());
  for (size_t i = 0; i < a.size(); ++i) {
    CHECK(yakin(a[i].x, beklenen[i].x));
    CHECK(yakin(a[i].y, beklenen[i].y));
  }
}

}  // namespace

TEST_CASE("altin a: kamera izdusumleri") {
  const json j = altin_yukle();
  const Kamera kamera = kamera_oku(j.at("kamera"));
  for (const auto& c : j.at("a")) {
    const Poz poz = poz_oku(c.at("poz"));
    const auto uv = noktalar(c.at("uv"));
    noktalar_yakin(kamera.birim_yer(uv, poz.pitch, poz.roll), c.at("birim_yer"));
    noktalar_yakin(yere_izdusur(kamera, poz, uv), c.at("yere"));
    noktalar_yakin(goruntuye_izdusur(kamera, poz, noktalar(c.at("en"))), c.at("goruntuye"));
    const cv::Matx33d hm = yer_homografisi(kamera, poz);
    const auto& beklenen = c.at("homografi");
    for (int i = 0; i < 9; ++i) CHECK(yakin(hm(i / 3, i % 3), beklenen.at(i).get<double>()));
  }
}

TEST_CASE("altin b: konum cozucu") {
  const json j = altin_yukle();
  const Kamera kamera = kamera_oku(j.at("kamera"));
  for (const auto& c : j.at("b")) {
    std::optional<double> h_olcum, yaw_olcum;
    if (!c.at("h_olcum").is_null()) h_olcum = c.at("h_olcum").get<double>();
    if (!c.at("yaw_olcum").is_null()) yaw_olcum = c.at("yaw_olcum").get<double>();
    const auto sonuc = konum_coz(kamera, noktalar(c.at("uv")), noktalar(c.at("en")), c.at("pitch"), c.at("roll"),
                                 h_olcum, yaw_olcum);
    const auto& beklenen = c.at("sonuc");
    if (beklenen.is_null()) {
      CHECK_FALSE(sonuc.has_value());
      continue;
    }
    REQUIRE(sonuc.has_value());
    // python ic kumesi ile fark orani
    std::vector<unsigned char> py_maske(sonuc->ic_maske.size(), 0);
    for (const auto& i : beklenen.at("ic_indeks")) py_maske.at(i.get<size_t>()) = 1;
    size_t fark = 0;
    for (size_t i = 0; i < py_maske.size(); ++i) fark += py_maske[i] != sonuc->ic_maske[i];
    const double py_ic = beklenen.at("ic_sayisi").get<double>();
    const double sinir = fark <= 0.05 * py_ic ? 0.25 : 0.5;
    const double konum_fark =
        std::hypot(sonuc->e - beklenen.at("e").get<double>(), sonuc->n - beklenen.at("n").get<double>());
    CHECK(konum_fark <= sinir);
    CHECK(konum_fark <= 0.5);
  }
}

namespace {

struct Sentetik {
  Kamera kamera;
  Poz poz;
  std::vector<cv::Point2d> uv, en;
};

Sentetik sentetik_uret(double yaw) {
  Sentetik s;
  s.kamera.genislik = 640;
  s.kamera.yukseklik = 480;
  s.kamera.yatay_fov = 1.3;
  s.poz = Poz{500123.4, 4300456.7, 150.0, yaw, 0.03, -0.02};
  for (int i = 0; i < 6; ++i)
    for (int k = 0; k < 5; ++k) s.uv.emplace_back(20.0 + i * 105.3 + k * 3.1, 25.0 + k * 91.7 + i * 2.3);
  s.en = yere_izdusur(s.kamera, s.poz, s.uv);
  return s;
}

}  // namespace

TEST_CASE("ozellik: yaw 2*pi degisimi sonucu etkilemez") {
  const double pi = std::acos(-1.0);
  const Sentetik a = sentetik_uret(0.7), b = sentetik_uret(0.7 + 2.0 * pi);
  const auto ra = konum_coz(a.kamera, a.uv, a.en, a.poz.pitch, a.poz.roll, std::nullopt, std::nullopt);
  const auto rb = konum_coz(b.kamera, b.uv, b.en, b.poz.pitch, b.poz.roll, std::nullopt, std::nullopt);
  REQUIRE(ra.has_value());
  REQUIRE(rb.has_value());
  CHECK(std::abs(ra->e - rb->e) < 1e-6);
  CHECK(std::abs(ra->n - rb->n) < 1e-6);
  CHECK(std::abs(ra->h - rb->h) < 1e-6);
  CHECK(std::abs(std::remainder(ra->yaw - rb->yaw, 2.0 * pi)) < 1e-9);
}

TEST_CASE("ozellik: gurultusuz eslesmelerde hata < 1e-6 m") {
  const Sentetik s = sentetik_uret(-1.9);
  const auto r = konum_coz(s.kamera, s.uv, s.en, s.poz.pitch, s.poz.roll, s.poz.h, s.poz.yaw);
  REQUIRE(r.has_value());
  CHECK(std::hypot(r->e - s.poz.e, r->n - s.poz.n) < 1e-6);
  CHECK(std::abs(r->h - s.poz.h) < 1e-6);
  CHECK(r->ic_sayisi == static_cast<int>(s.uv.size()));
}

TEST_CASE("konum_coz: bozuk girdi ve hiz") {
  const Sentetik s = sentetik_uret(0.3);
  CHECK_FALSE(konum_coz(s.kamera, {}, {}, 0, 0, std::nullopt, std::nullopt).has_value());
  // 2000 nokta, %50 aykiri; 2000 hipotez
  std::mt19937_64 rng(5);
  std::uniform_real_distribution<double> ud(0.0, 1.0);
  Sentetik b = s;
  b.uv.clear();
  b.en.clear();
  for (int i = 0; i < 2000; ++i) b.uv.emplace_back(ud(rng) * 639, ud(rng) * 479);
  b.en = yere_izdusur(b.kamera, b.poz, b.uv);
  for (size_t i = 0; i < b.en.size(); i += 2) b.en[i] += cv::Point2d(ud(rng) * 600 - 300, ud(rng) * 600 - 300);
  konum_coz(b.kamera, b.uv, b.en, b.poz.pitch, b.poz.roll, std::nullopt, std::nullopt);  // isinma
  const auto t0 = std::chrono::steady_clock::now();
  const auto r = konum_coz(b.kamera, b.uv, b.en, b.poz.pitch, b.poz.roll, std::nullopt, std::nullopt);
  const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
  REQUIRE(r.has_value());
  CHECK(std::hypot(r->e - b.poz.e, r->n - b.poz.n) < 0.5);
  MESSAGE("konum_coz 2000 nokta: " << ms << " ms");
}
