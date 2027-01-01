#include <doctest/doctest.h>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>
#include <opencv2/core.hpp>
#include <opencv2/imgcodecs.hpp>

#include "yitik/geometri.hpp"
#include "yitik/konumla.hpp"

namespace {

cv::Point2d parlak_merkez(const cv::Mat& rgb) {
  double toplam_w = 0.0;
  double toplam_x = 0.0;
  double toplam_y = 0.0;
  for (int r = 0; r < rgb.rows; ++r) {
    const cv::Vec3b* satir = rgb.ptr<cv::Vec3b>(r);
    for (int c = 0; c < rgb.cols; ++c) {
      const double parlaklik =
          (static_cast<double>(satir[c][0]) + static_cast<double>(satir[c][1]) + static_cast<double>(satir[c][2])) /
          3.0;
      if (parlaklik > 20.0) {
        toplam_w += parlaklik;
        toplam_x += parlaklik * static_cast<double>(c);
        toplam_y += parlaklik * static_cast<double>(r);
      }
    }
  }
  REQUIRE(toplam_w > 0.0);
  return cv::Point2d(toplam_x / toplam_w, toplam_y / toplam_w);
}

yitik::Harita sentetik_harita(int boyut, double x0, double y0, double gsd) {
  yitik::Harita h;
  h.rgb = cv::Mat::zeros(boyut, boyut, CV_8UC3);
  h.maske = cv::Mat(boyut, boyut, CV_8UC1, cv::Scalar(255));
  h.x0 = x0;
  h.y0 = y0;
  h.gsd = gsd;
  return h;
}

void isaret_ciz(cv::Mat& rgb, int sutun, int satir, int yari = 2) {
  for (int dr = -yari; dr <= yari; ++dr) {
    for (int dc = -yari; dc <= yari; ++dc) {
      const int r = satir + dr;
      const int c = sutun + dc;
      if (r >= 0 && r < rgb.rows && c >= 0 && c < rgb.cols) {
        rgb.at<cv::Vec3b>(r, c) = cv::Vec3b(255, 255, 255);
      }
    }
  }
}

}  // namespace

TEST_CASE("parca_kes isaret konumunu esit gsd, kucultme ve kenar durumlarinda korur") {
  constexpr double kX0 = 500000.0;
  constexpr double kY0 = 4500000.0;
  constexpr double kGsd = 0.25;
  yitik::Harita h = sentetik_harita(400, kX0, kY0, kGsd);

  const int isaret_c = 150;
  const int isaret_r = 120;
  isaret_ciz(h.rgb, isaret_c, isaret_r, 2);
  const double hedef_e = kX0 + (static_cast<double>(isaret_c) + 0.5) * kGsd;
  const double hedef_n = kY0 - (static_cast<double>(isaret_r) + 0.5) * kGsd;

  SUBCASE("esit gsd") {
    const cv::Point2d merkez(hedef_e + 5.0, hedef_n - 4.0);
    const yitik::Parca p = yitik::parca_kes(h, merkez, 40.0, kGsd);
    CHECK(p.rgb.rows == 160);
    CHECK(p.rgb.cols == 160);
    const cv::Point2d px = parlak_merkez(p.rgb);
    const double bulunan_e = p.x0 + (px.x + 0.5) * kGsd;
    const double bulunan_n = p.y0 - (px.y + 0.5) * kGsd;
    CHECK(std::abs(bulunan_e - hedef_e) < kGsd);
    CHECK(std::abs(bulunan_n - hedef_n) < kGsd);
  }

  SUBCASE("kucultme (buyuk cikti gsd)") {
    constexpr double kCiktiGsd = 1.0;
    const cv::Point2d merkez(hedef_e - 6.0, hedef_n + 3.0);
    const yitik::Parca p = yitik::parca_kes(h, merkez, 60.0, kCiktiGsd);
    CHECK(p.rgb.rows == 60);
    CHECK(p.rgb.cols == 60);
    const cv::Point2d px = parlak_merkez(p.rgb);
    const double bulunan_e = p.x0 + (px.x + 0.5) * kCiktiGsd;
    const double bulunan_n = p.y0 - (px.y + 0.5) * kCiktiGsd;
    CHECK(std::abs(bulunan_e - hedef_e) < kCiktiGsd);
    CHECK(std::abs(bulunan_n - hedef_n) < kCiktiGsd);
  }

  SUBCASE("harita kenari") {
    const int kenar_c = 12;
    const int kenar_r = 14;
    yitik::Harita h2 = sentetik_harita(200, kX0, kY0, kGsd);
    isaret_ciz(h2.rgb, kenar_c, kenar_r, 2);
    const double e_k = kX0 + (static_cast<double>(kenar_c) + 0.5) * kGsd;
    const double n_k = kY0 - (static_cast<double>(kenar_r) + 0.5) * kGsd;

    const cv::Point2d merkez(kX0, kY0);
    const yitik::Parca p = yitik::parca_kes(h2, merkez, 20.0, kGsd);
    const cv::Point2d px = parlak_merkez(p.rgb);
    const double bulunan_e = p.x0 + (px.x + 0.5) * kGsd;
    const double bulunan_n = p.y0 - (px.y + 0.5) * kGsd;
    CHECK(std::abs(bulunan_e - e_k) < kGsd);
    CHECK(std::abs(bulunan_n - n_k) < kGsd);
    // Harita disi ust-sol kose siyah olmalidir
    CHECK(p.rgb.at<cv::Vec3b>(0, 0) == cv::Vec3b(0, 0, 0));
  }
}

TEST_CASE("kuzeye_cevir isaret konumu yere_izdusur ile uyusur") {
  yitik::Kamera kam{640, 480, 1.0};
  const double yaw = 0.6;
  const double pitch = 0.12;
  const double roll = -0.08;
  const double h = 100.0;
  const double gsd = 0.25;
  const double kenar_m = 160.0;

  cv::Mat kare = cv::Mat::zeros(kam.yukseklik, kam.genislik, CV_8UC3);
  const int u0 = 410;
  const int v0 = 190;
  isaret_ciz(kare, u0, v0, 3);

  cv::Matx33d H;
  const cv::Mat parca = yitik::kuzeye_cevir(kare, kam, yaw, pitch, roll, h, gsd, kenar_m, H);
  const int s = parca.rows;
  REQUIRE(s == 640);

  const cv::Point2d px = parlak_merkez(parca);
  const double yari = static_cast<double>(s - 1) / 2.0;
  const double parca_e = (px.x - yari) * gsd;
  const double parca_n = (yari - px.y) * gsd;

  const yitik::Poz poz{0.0, 0.0, h, yaw, pitch, roll};
  const auto beklenen = yitik::yere_izdusur(kam, poz, {cv::Point2d(u0, v0)})[0];

  CHECK(std::abs(parca_e - beklenen.x) < 2.0 * gsd);
  CHECK(std::abs(parca_n - beklenen.y) < 2.0 * gsd);

  // H matrisi de (u0, v0) pikselini ayni parca pikseline eslemelidir
  const cv::Vec3d p_h = H * cv::Vec3d(static_cast<double>(u0), static_cast<double>(v0), 1.0);
  CHECK(std::abs(p_h[0] / p_h[2] - px.x) < 1.5);
  CHECK(std::abs(p_h[1] / p_h[2] - px.y) < 1.5);
}

TEST_CASE("ara yaricap, 60 m NMS araligi ve azalan skor sirasini korur") {
  yitik::Harita h;
  h.merkezler = {
      {0.0, 0.0},      // 0: skor 0.95 (secilmeli)
      {30.0, 20.0},    // 1: skor 0.90 (0'a < 60 m, elenmeli)
      {80.0, 0.0},     // 2: skor 0.85 (secilmeli)
      {90.0, 30.0},    // 3: skor 0.80 (2'ye < 60 m, elenmeli)
      {0.0, 100.0},    // 4: skor 0.70 (secilmeli)
      {250.0, 0.0},    // 5: skor 0.99 (yaricap 150 m disinda, elenmeli)
      {-90.0, -90.0},  // 6: skor 0.60 (secilebilir ama k=3 sinirinda elenmeli)
  };

  const std::vector<float> hedefler = {0.95f, 0.90f, 0.85f, 0.80f, 0.70f, 0.99f, 0.60f};
  h.tanimlar = cv::Mat::zeros(static_cast<int>(h.merkezler.size()), 768, CV_32F);
  for (size_t i = 0; i < hedefler.size(); ++i) {
    const float c = hedefler[i];
    const float s = std::sqrt(1.0f - c * c);
    h.tanimlar.at<float>(static_cast<int>(i), 0) = c;
    h.tanimlar.at<float>(static_cast<int>(i), 1) = s;
  }

  cv::Mat sorgu = cv::Mat::zeros(1, 768, CV_32F);
  sorgu.at<float>(0, 0) = 1.0f;

  const auto sonuc = yitik::ara(h, sorgu, cv::Point2d(0.0, 0.0), 150.0, 3);
  REQUIRE(sonuc.size() == 3);
  CHECK(sonuc[0].merkez == cv::Point2d(0.0, 0.0));
  CHECK(sonuc[1].merkez == cv::Point2d(80.0, 0.0));
  CHECK(sonuc[2].merkez == cv::Point2d(0.0, 100.0));
  CHECK(sonuc[0].skor > sonuc[1].skor);
  CHECK(sonuc[1].skor > sonuc[2].skor);

  for (size_t i = 0; i < sonuc.size(); ++i) {
    CHECK(std::hypot(sonuc[i].merkez.x, sonuc[i].merkez.y) <= 150.0);
    for (size_t j = i + 1; j < sonuc.size(); ++j) {
      CHECK(std::hypot(sonuc[i].merkez.x - sonuc[j].merkez.x, sonuc[i].merkez.y - sonuc[j].merkez.y) >= 60.0);
    }
  }
}

TEST_CASE("ozellik deposu ayni degerleri verir, harita degisince acilmaz") {
  const std::string yol = (std::filesystem::temp_directory_path() / "yitik_depo.bin").string();
  yitik::Harita h = sentetik_harita(200, 1000.0, 2000.0, 0.5);
  h.merkezler = {{1010.0, 1990.0}, {1050.0, 1950.0}, {1080.0, 1920.0}};
  const auto uret = [](cv::Point2d m) {
    yitik::HaritaOzelligi k;
    const int n = m.x > 1060.0 ? 0 : static_cast<int>(m.x) - 1000;  // sonuncusu bos parca
    k.x0 = m.x - 1.25;
    k.y0 = m.y + 1.25;
    k.oz.kenar_px = 880;
    k.oz.tanim = cv::Mat(n, 128, CV_32F);
    for (int i = 0; i < n; ++i) {
      k.oz.nokta.emplace_back(static_cast<float>(i) + 0.125f, static_cast<float>(m.y));
      for (int j = 0; j < 128; ++j) k.oz.tanim.at<float>(i, j) = std::sin(static_cast<float>(i * 128 + j)) * 0.1f;
    }
    return k;
  };
  yitik::OzellikDeposu::olustur(yol, h, 220.0, 0.25, uret);

  auto d = yitik::OzellikDeposu::ac(yol, h, 220.0, 0.25);
  REQUIRE(d.has_value());
  for (const size_t i : {size_t{1}, size_t{0}, size_t{2}}) {  // sirasiz okuma
    const auto beklenen = uret(h.merkezler[i]);
    const auto k = d->oku_sira(i);
    CHECK(k.x0 == beklenen.x0);
    CHECK(k.y0 == beklenen.y0);
    CHECK(k.oz.kenar_px == 880);
    REQUIRE(k.oz.nokta.size() == beklenen.oz.nokta.size());
    for (size_t t = 0; t < k.oz.nokta.size(); ++t) CHECK(k.oz.nokta[t] == beklenen.oz.nokta[t]);
    if (!k.oz.nokta.empty()) CHECK(cv::norm(k.oz.tanim, beklenen.oz.tanim, cv::NORM_INF) < 1e-4);
  }

  CHECK_FALSE(yitik::OzellikDeposu::ac(yol, h, 200.0, 0.25).has_value());
  CHECK_FALSE(yitik::OzellikDeposu::ac(yol + ".yok", h, 220.0, 0.25).has_value());
  h.rgb.at<cv::Vec3b>(150, 60)[1] = 7;  // onarilmis harita
  CHECK_FALSE(yitik::OzellikDeposu::ac(yol, h, 220.0, 0.25).has_value());
  h.rgb.at<cv::Vec3b>(150, 60)[1] = 0;

  std::filesystem::resize_file(yol, std::filesystem::file_size(yol) - 200);  // yarim kalmis kopya
  auto kesik = yitik::OzellikDeposu::ac(yol, h, 220.0, 0.25);
  REQUIRE(kesik.has_value());
  CHECK_THROWS((void)(kesik->oku_sira(1).oz.nokta.size() + kesik->oku_sira(2).oz.nokta.size()));
  std::filesystem::remove(yol);
}

namespace {

cv::Mat desen(int boy, int en) {  // scripts/motor_altin.py icindeki desen ile ayni
  cv::Mat m(boy, en, CV_8UC3);
  for (int r = 0; r < boy; ++r) {
    for (int c = 0; c < en; ++c) {
      for (int k = 0; k < 3; ++k) m.at<cv::Vec3b>(r, c)[k] = static_cast<uchar>((r * 7 + c * 13 + k * 31 + r * c) % 256);
    }
  }
  return m;
}

void ayni_goruntu(const cv::Mat& m, const nlohmann::json& beklenen) {
  REQUIRE(beklenen.size() == m.total() * 3);
  int en_buyuk = 0;
  size_t i = 0;
  for (int r = 0; r < m.rows; ++r) {
    for (int c = 0; c < m.cols; ++c) {
      for (int k = 0; k < 3; ++k) {
        en_buyuk = std::max(en_buyuk, std::abs(static_cast<int>(m.at<cv::Vec3b>(r, c)[k]) - beklenen[i++].get<int>()));
      }
    }
  }
  CHECK(en_buyuk <= 1);
}

}  // namespace

TEST_CASE("goruntu hazirlama Python ile ayni pikselleri verir") {
  const char* ortam = std::getenv("YITIK_ALTIN");
  std::ifstream dosya(ortam ? ortam : YITIK_ALTIN_VARSAYILAN);
  REQUIRE(dosya);
  const nlohmann::json altin = nlohmann::json::parse(dosya).at("e");

  const auto& a = altin.at("kuzey");
  yitik::Kamera kamera;
  kamera.genislik = 640;
  kamera.yukseklik = 480;
  kamera.yatay_fov = 78.0 * CV_PI / 180.0;
  cv::Matx33d h_mat;
  ayni_goruntu(yitik::kuzeye_cevir(desen(480, 640), kamera, a.at("yaw"), a.at("pitch"), a.at("roll"), a.at("h"),
                                   a.at("gsd"), a.at("kenar_m"), h_mat),
               a.at("rgb"));

  yitik::Harita h;
  h.rgb = desen(90, 110);
  h.maske = cv::Mat(90, 110, CV_8UC1, cv::Scalar(255));
  h.maske(cv::Rect(50, 30, 20, 10)) = 0;
  h.x0 = 1000.0;
  h.y0 = 2000.0;
  h.gsd = 0.3;
  for (const auto& p : altin.at("parcalar")) {
    const auto k = yitik::parca_kes(h, {p.at("merkez")[0], p.at("merkez")[1]}, p.at("parca_m"), p.at("gsd"));
    CHECK(k.x0 == doctest::Approx(p.at("x0").get<double>()));
    CHECK(k.y0 == doctest::Approx(p.at("y0").get<double>()));
    ayni_goruntu(k.rgb, p.at("rgb"));
  }
}

TEST_CASE("yerlesimli harita klasorden okunur, eksik dosya acik hata verir") {
  namespace fs = std::filesystem;
  const fs::path k = fs::temp_directory_path() / "yitik_yerlesimli";
  fs::create_directories(k);
  cv::imwrite((k / "harita.png").string(), cv::Mat(20, 20, CV_8UC3, cv::Scalar::all(90)));
  cv::imwrite((k / "maske.png").string(), cv::Mat(20, 20, CV_8UC1, cv::Scalar(255)));
  std::ofstream(k / "harita.json") << R"({"x0":10,"y0":50,"gsd":1,"parca_m":130,"dizin_gsd":0.6,)"
                                      R"("hucre":{"x0":10,"y0":50,"hucre_m":10,"satir":2,"sutun":3,"olcek":0.01}})";
  std::ofstream(k / "merkezler.bin", std::ios::binary);
  CHECK_THROWS_WITH_AS(yitik::Harita::oku(k.string()), doctest::Contains("hucreler.bin"), std::runtime_error);

  std::vector<signed char> veri(2 * 3 * 384);
  for (size_t i = 0; i < veri.size(); ++i) veri[i] = static_cast<signed char>(static_cast<int>(i % 251) - 125);
  std::ofstream(k / "hucreler.bin", std::ios::binary).write(reinterpret_cast<const char*>(veri.data()), 2 * 3 * 384);
  const yitik::Harita h = yitik::Harita::oku(k.string());
  CHECK(h.yerlesimli());
  CHECK(h.hucre_satir == 2);
  CHECK(h.hucre_sutun == 3);
  REQUIRE(h.hucreler.total() == veri.size());
  CHECK(std::equal(veri.begin(), veri.end(), h.hucreler.ptr<signed char>()));

  fs::resize_file(k / "hucreler.bin", 100);
  CHECK_THROWS_AS(yitik::Harita::oku(k.string()), std::runtime_error);
  fs::remove_all(k);
}
