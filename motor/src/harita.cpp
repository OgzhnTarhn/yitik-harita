#include "yitik/konumla.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include <nlohmann/json.hpp>
#include <opencv2/core/utility.hpp>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

namespace yitik {
namespace {

constexpr int kDinoBoyut = 768;

void satir_l2_normla(cv::Mat& mat) {
  for (int r = 0; r < mat.rows; ++r) {
    float* satir = mat.ptr<float>(r);
    double kare_toplam = 0.0;
    for (int c = 0; c < mat.cols; ++c) {
      kare_toplam += static_cast<double>(satir[c]) * static_cast<double>(satir[c]);
    }
    double norm = std::sqrt(kare_toplam);
    if (norm > 1e-12) {
      float olcek = static_cast<float>(1.0 / norm);
      for (int c = 0; c < mat.cols; ++c) {
        satir[c] *= olcek;
      }
    } else {
      for (int c = 0; c < mat.cols; ++c) {
        satir[c] = 0.0f;
      }
    }
  }
}

std::vector<float> vektor_l2_normla(const cv::Mat& tanim, int beklenen_boyut) {
  if (tanim.empty() || tanim.type() != CV_32F || static_cast<int>(tanim.total()) != beklenen_boyut) {
    throw std::runtime_error("Sorgu tanimlayicisi CV_32F ve harita boyutuyla uyumlu olmalidir");
  }
  cv::Mat surekli = tanim.isContinuous() ? tanim : tanim.clone();
  const float* veri = surekli.ptr<float>();
  std::vector<float> sonuc(static_cast<size_t>(beklenen_boyut), 0.0f);
  double kare_toplam = 0.0;
  for (int i = 0; i < beklenen_boyut; ++i) {
    kare_toplam += static_cast<double>(veri[i]) * static_cast<double>(veri[i]);
  }
  double norm = std::sqrt(kare_toplam);
  if (norm > 1e-12) {
    float olcek = static_cast<float>(1.0 / norm);
    for (int i = 0; i < beklenen_boyut; ++i) {
      sonuc[static_cast<size_t>(i)] = veri[i] * olcek;
    }
  }
  return sonuc;
}

// Ters donusumle ikili dogrusal ornekleme; disarisi siyah. OpenCV 4 bu isi 1/32 piksele yuvarlayarak yapar, Python
// tarafindaki OpenCV 5 yuvarlamaz; ayni karede eslesme sayilari bu yuzden ayriliyordu (ADR 0014).
cv::Mat ornekle(const cv::Mat& kaynak, const cv::Matx33d& ters, int s) {
  cv::Mat cikti(s, s, CV_8UC3);
  const int en = kaynak.cols, boy = kaynak.rows;
  cv::parallel_for_(cv::Range(0, s), [&](const cv::Range& aralik) {
    for (int r = aralik.start; r < aralik.end; ++r) {
      cv::Vec3b* yaz = cikti.ptr<cv::Vec3b>(r);
      for (int c = 0; c < s; ++c) {
        const double w = ters(2, 0) * c + ters(2, 1) * r + ters(2, 2);
        const double x = (ters(0, 0) * c + ters(0, 1) * r + ters(0, 2)) / w;
        const double y = (ters(1, 0) * c + ters(1, 1) * r + ters(1, 2)) / w;
        if (!(x > -1.0 && y > -1.0 && x < en && y < boy)) {  // nan da buraya duser
          yaz[c] = cv::Vec3b(0, 0, 0);
          continue;
        }
        const int x0 = static_cast<int>(std::floor(x)), y0 = static_cast<int>(std::floor(y));
        const float a = static_cast<float>(x - x0), b = static_cast<float>(y - y0);
        const float agirlik[4] = {(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b};
        float t[3] = {0.0f, 0.0f, 0.0f};
        for (int q = 0; q < 4; ++q) {
          const int xq = x0 + (q & 1), yq = y0 + (q >> 1);
          if (xq < 0 || yq < 0 || xq >= en || yq >= boy) continue;
          const cv::Vec3b& p = kaynak.ptr<cv::Vec3b>(yq)[xq];
          for (int k = 0; k < 3; ++k) t[k] += agirlik[q] * p[k];
        }
        for (int k = 0; k < 3; ++k) yaz[c][k] = cv::saturate_cast<uchar>(t[k]);
      }
    }
  });
  return cikti;
}

double json_sayi(const nlohmann::json& j, const char* anahtar, const std::string& yol) {
  if (!j.contains(anahtar) || !j.at(anahtar).is_number()) {
    throw std::runtime_error("harita.json icinde gecersiz veya eksik alan: " + std::string(anahtar) + " (" + yol + ")");
  }
  return j.at(anahtar).get<double>();
}

}  // namespace

Harita Harita::oku(const std::string& klasor) {
  namespace fs = std::filesystem;
  const fs::path kok(klasor);
  if (!fs::exists(kok) || !fs::is_directory(kok)) {
    throw std::runtime_error("Harita klasoru bulunamadi: " + klasor);
  }

  Harita h;
  h.klasor = klasor;

  const fs::path json_yolu = kok / "harita.json";
  std::ifstream json_akisi(json_yolu);
  if (!json_akisi) {
    throw std::runtime_error("harita.json acilamadi: " + json_yolu.string());
  }
  nlohmann::json j;
  try {
    json_akisi >> j;
  } catch (const std::exception& e) {
    throw std::runtime_error("harita.json cozumlenemedi: " + std::string(e.what()));
  }

  h.x0 = json_sayi(j, "x0", json_yolu.string());
  h.y0 = json_sayi(j, "y0", json_yolu.string());
  h.gsd = json_sayi(j, "gsd", json_yolu.string());
  h.parca_m = json_sayi(j, "parca_m", json_yolu.string());
  h.dizin_gsd = json_sayi(j, "dizin_gsd", json_yolu.string());
  if (h.gsd <= 0.0 || h.parca_m <= 0.0 || h.dizin_gsd <= 0.0) {
    throw std::runtime_error("harita.json icinde gsd, parca_m ve dizin_gsd pozitif olmalidir");
  }

  const fs::path rgb_yolu = kok / "harita.png";
  cv::Mat bgr = cv::imread(rgb_yolu.string(), cv::IMREAD_COLOR);
  if (bgr.empty()) {
    throw std::runtime_error("harita.png okunamadi: " + rgb_yolu.string());
  }
  cv::cvtColor(bgr, h.rgb, cv::COLOR_BGR2RGB);

  const fs::path maske_yolu = kok / "maske.png";
  h.maske = cv::imread(maske_yolu.string(), cv::IMREAD_GRAYSCALE);
  if (h.maske.empty()) {
    throw std::runtime_error("maske.png okunamadi: " + maske_yolu.string());
  }
  if (h.maske.rows != h.rgb.rows || h.maske.cols != h.rgb.cols) {
    throw std::runtime_error("harita.png ve maske.png boyutlari uyusmuyor");
  }

  const fs::path merkez_yolu = kok / "merkezler.bin";
  std::ifstream merkez_akisi(merkez_yolu, std::ios::binary | std::ios::ate);
  if (!merkez_akisi) {
    throw std::runtime_error("merkezler.bin acilamadi: " + merkez_yolu.string());
  }
  const std::streamsize merkez_bayt = merkez_akisi.tellg();
  if (merkez_bayt < 0 || merkez_bayt % static_cast<std::streamsize>(2 * sizeof(double)) != 0) {
    throw std::runtime_error("merkezler.bin boyutu gecersiz: " + merkez_yolu.string());
  }
  const size_t n = static_cast<size_t>(merkez_bayt) / (2 * sizeof(double));
  merkez_akisi.seekg(0, std::ios::beg);
  std::vector<double> ham_merkez(n * 2);
  if (merkez_bayt > 0 && !merkez_akisi.read(reinterpret_cast<char*>(ham_merkez.data()), merkez_bayt)) {
    throw std::runtime_error("merkezler.bin okunamadi: " + merkez_yolu.string());
  }
  h.merkezler.resize(n);
  for (size_t i = 0; i < n; ++i) {
    h.merkezler[i] = cv::Point2d(ham_merkez[2 * i], ham_merkez[2 * i + 1]);
  }

  const fs::path hucre_yolu = kok / "hucreler.bin";
  if (j.contains("hucre")) {
    if (!fs::exists(hucre_yolu)) throw std::runtime_error("hucreler.bin bulunamadi: " + hucre_yolu.string());
    const auto& hj = j.at("hucre");
    h.hucre_x0 = json_sayi(hj, "x0", json_yolu.string());
    h.hucre_y0 = json_sayi(hj, "y0", json_yolu.string());
    h.hucre_m = json_sayi(hj, "hucre_m", json_yolu.string());
    h.hucre_olcek = json_sayi(hj, "olcek", json_yolu.string());
    h.hucre_satir = static_cast<int>(json_sayi(hj, "satir", json_yolu.string()));
    h.hucre_sutun = static_cast<int>(json_sayi(hj, "sutun", json_yolu.string()));
    if (h.hucre_satir < 1 || h.hucre_sutun < 1 || h.hucre_m <= 0.0) {
      throw std::runtime_error("harita.json icinde gecersiz hucre alani");
    }
    const size_t bayt = static_cast<size_t>(h.hucre_satir) * static_cast<size_t>(h.hucre_sutun) * kHucreBoyut;
    if (fs::file_size(hucre_yolu) != bayt) {
      throw std::runtime_error("hucreler.bin boyutu harita.json ile uyusmuyor");
    }
    h.hucreler.create(h.hucre_satir * h.hucre_sutun, kHucreBoyut, CV_8S);
    std::ifstream akis(hucre_yolu, std::ios::binary);
    if (!akis.read(reinterpret_cast<char*>(h.hucreler.data), static_cast<std::streamsize>(bayt))) {
      throw std::runtime_error("hucreler.bin okunamadi: " + hucre_yolu.string());
    }
    return h;
  }

  const fs::path tanim_yolu = kok / "tanimlar.bin";
  std::ifstream tanim_akisi(tanim_yolu, std::ios::binary | std::ios::ate);
  if (!tanim_akisi) {
    throw std::runtime_error("tanimlar.bin acilamadi: " + tanim_yolu.string());
  }
  const std::streamsize tanim_bayt = tanim_akisi.tellg();
  const std::streamsize beklenen_bayt =
      static_cast<std::streamsize>(n) * kDinoBoyut * static_cast<std::streamsize>(sizeof(float));
  if (tanim_bayt != beklenen_bayt) {
    throw std::runtime_error("tanimlar.bin boyutu merkezler.bin ile uyusmuyor: " + tanim_yolu.string());
  }
  h.tanimlar = cv::Mat(static_cast<int>(n), kDinoBoyut, CV_32F);
  tanim_akisi.seekg(0, std::ios::beg);
  if (tanim_bayt > 0 && !tanim_akisi.read(reinterpret_cast<char*>(h.tanimlar.data), tanim_bayt)) {
    throw std::runtime_error("tanimlar.bin okunamadi: " + tanim_yolu.string());
  }
  satir_l2_normla(h.tanimlar);

  return h;
}

Parca parca_kes(const Harita& harita, cv::Point2d merkez, double parca_m, double gsd_cikti) {
  const int s = std::max(1, static_cast<int>(std::nearbyint(parca_m / gsd_cikti)));
  const double kenar_gercek = static_cast<double>(s) * gsd_cikti;
  const double x0 = merkez.x - kenar_gercek / 2.0;
  const double y0 = merkez.y + kenar_gercek / 2.0;

  const int h = harita.rgb.rows;
  const int w = harita.rgb.cols;
  const int pay = std::max(2, static_cast<int>(std::ceil(gsd_cikti / harita.gsd)) + 1);

  const int c0 = std::clamp(static_cast<int>(std::floor((x0 - harita.x0) / harita.gsd)) - pay, 0, w);
  const int c1 = std::clamp(static_cast<int>(std::ceil((x0 + kenar_gercek - harita.x0) / harita.gsd)) + pay, c0, w);
  const int r0 = std::clamp(static_cast<int>(std::floor((harita.y0 - y0) / harita.gsd)) - pay, 0, h);
  const int r1 = std::clamp(static_cast<int>(std::ceil((harita.y0 - (y0 - kenar_gercek)) / harita.gsd)) + pay, r0, h);

  if (c0 >= c1 || r0 >= r1) {
    return Parca{cv::Mat::zeros(s, s, CV_8UC3), x0, y0};
  }

  const cv::Rect bolge(c0, r0, c1 - c0, r1 - r0);
  cv::Mat alt_rgb = harita.rgb(bolge).clone();
  if (!harita.maske.empty()) {
    cv::Mat alt_maske = harita.maske(bolge);
    alt_rgb.setTo(cv::Scalar(0, 0, 0), alt_maske == 0);
  }

  const int alt_h = alt_rgb.rows;
  const int alt_w = alt_rgb.cols;
  const double alt_x0 = harita.x0 + static_cast<double>(c0) * harita.gsd;
  const double alt_y0 = harita.y0 - static_cast<double>(r0) * harita.gsd;

  double gsd_x = harita.gsd;
  double gsd_y = harita.gsd;
  const double oran = gsd_cikti / harita.gsd;
  if (oran > 1.0) {
    const int yeni_w = std::max(1, static_cast<int>(std::nearbyint(static_cast<double>(alt_w) / oran)));
    const int yeni_h = std::max(1, static_cast<int>(std::nearbyint(static_cast<double>(alt_h) / oran)));
    if (yeni_w < alt_w || yeni_h < alt_h) {
      cv::resize(alt_rgb, alt_rgb, cv::Size(yeni_w, yeni_h), 0.0, 0.0, cv::INTER_AREA);
    }
    gsd_x = static_cast<double>(alt_w) * harita.gsd / static_cast<double>(alt_rgb.cols);
    gsd_y = static_cast<double>(alt_h) * harita.gsd / static_cast<double>(alt_rgb.rows);
  }

  const double sx = gsd_cikti / gsd_x;
  const double sy = gsd_cikti / gsd_y;
  const double tx = (x0 + 0.5 * gsd_cikti - alt_x0) / gsd_x - 0.5;
  const double ty = (alt_y0 - (y0 - 0.5 * gsd_cikti)) / gsd_y - 0.5;
  return Parca{ornekle(alt_rgb, cv::Matx33d(sx, 0.0, tx, 0.0, sy, ty, 0.0, 0.0, 1.0), s), x0, y0};
}

cv::Mat kuzeye_cevir(const cv::Mat& kare_rgb, const Kamera& kamera, double yaw, double pitch, double roll, double h,
                     double gsd, double kenar_m, cv::Matx33d& H) {
  const int s = std::max(1, static_cast<int>(std::nearbyint(kenar_m / gsd)));
  const Poz poz{0.0, 0.0, h, yaw, pitch, roll};
  const cv::Matx33d h_yer_kare = yer_homografisi(kamera, poz);

  const double yari_px = static_cast<double>(s - 1) / 2.0;
  const cv::Matx33d m_parca_yer(gsd, 0.0, -yari_px * gsd, 0.0, -gsd, yari_px * gsd, 0.0, 0.0, 1.0);
  const cv::Matx33d h_parca_kare = h_yer_kare * m_parca_yer;
  cv::Matx33d h_mat = h_parca_kare.inv();
  if (std::abs(h_mat(2, 2)) > 1e-12) {
    h_mat = h_mat * (1.0 / h_mat(2, 2));
  }
  H = h_mat;

  return ornekle(kare_rgb, H.inv(), s);
}

std::vector<AdayMerkez> ara(const Harita& harita, const cv::Mat& tanim, cv::Point2d on_konum, double yaricap_m, int k) {
  if (k <= 0 || harita.merkezler.empty() || harita.tanimlar.rows == 0) {
    return {};
  }
  if (static_cast<int>(harita.merkezler.size()) != harita.tanimlar.rows) {
    throw std::runtime_error("Harita merkezleri ve tanimlayici satirlari uyusmuyor");
  }

  const int d = harita.tanimlar.cols;
  const std::vector<float> sorgu = vektor_l2_normla(tanim, d);

  std::vector<std::pair<size_t, float>> ic_adaylar;
  ic_adaylar.reserve(harita.merkezler.size());
  for (size_t i = 0; i < harita.merkezler.size(); ++i) {
    const double mesafe = std::hypot(harita.merkezler[i].x - on_konum.x, harita.merkezler[i].y - on_konum.y);
    if (mesafe > yaricap_m) {
      continue;
    }
    const float* satir = harita.tanimlar.ptr<float>(static_cast<int>(i));
    float skor = 0.0f;
    for (int c = 0; c < d; ++c) {
      skor += satir[c] * sorgu[static_cast<size_t>(c)];
    }
    ic_adaylar.emplace_back(i, skor);
  }

  if (ic_adaylar.empty()) {
    return {};
  }

  std::stable_sort(ic_adaylar.begin(), ic_adaylar.end(),
                   [](const auto& a, const auto& b) { return a.second > b.second; });

  constexpr double kEnAzAralik2 = 60.0 * 60.0;
  std::vector<AdayMerkez> secilenler;
  secilenler.reserve(static_cast<size_t>(k));
  for (const auto& [idx, skor] : ic_adaylar) {
    const cv::Point2d& m = harita.merkezler[idx];
    bool yakin = false;
    for (const auto& s : secilenler) {
      const double de = m.x - s.merkez.x;
      const double dn = m.y - s.merkez.y;
      if (de * de + dn * dn < kEnAzAralik2) {
        yakin = true;
        break;
      }
    }
    if (yakin) {
      continue;
    }
    secilenler.push_back(AdayMerkez{m, static_cast<double>(skor)});
    if (static_cast<int>(secilenler.size()) >= k) {
      break;
    }
  }
  return secilenler;
}

}  // namespace yitik
