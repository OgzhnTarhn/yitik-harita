#include "yitik/konumla.hpp"

#include <array>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

#include <onnxruntime_cxx_api.h>
#include <opencv2/imgproc.hpp>

namespace yitik {
namespace {

constexpr int kAlikedKarePx = 640;
constexpr int kAlikedHaritaPx = 880;
constexpr int kDinoPx = 224;
constexpr int kDinoBoyut = 768;
constexpr int kTanimBoyut = 128;
constexpr float kAlikedSkorEsik = 0.01f;
constexpr float kLightGlueGuvenEsik = 0.1f;

Ort::Session oturum_yukle(Ort::Env& ortam, const Ort::SessionOptions& ayar, const std::filesystem::path& yol) {
  if (!std::filesystem::exists(yol)) {
    throw std::runtime_error("Model dosyasi bulunamadi: " + yol.string());
  }
  try {
    return Ort::Session(ortam, yol.c_str(), ayar);
  } catch (const Ort::Exception& e) {
    throw std::runtime_error("ONNX modeli yuklenemedi (" + yol.string() + "): " + e.what());
  }
}

void rgb_chw_01(const cv::Mat& rgb, std::vector<float>& cikti) {
  const int h = rgb.rows;
  const int w = rgb.cols;
  const size_t duzlem = static_cast<size_t>(h) * static_cast<size_t>(w);
  cikti.resize(3 * duzlem);
  float* c0 = cikti.data();
  float* c1 = c0 + duzlem;
  float* c2 = c1 + duzlem;
  constexpr float kOlcek = 1.0f / 255.0f;

  for (int r = 0; r < h; ++r) {
    const cv::Vec3b* satir = rgb.ptr<cv::Vec3b>(r);
    const size_t taban = static_cast<size_t>(r) * static_cast<size_t>(w);
    for (int c = 0; c < w; ++c) {
      const size_t idx = taban + static_cast<size_t>(c);
      c0[idx] = static_cast<float>(satir[c][0]) * kOlcek;
      c1[idx] = static_cast<float>(satir[c][1]) * kOlcek;
      c2[idx] = static_cast<float>(satir[c][2]) * kOlcek;
    }
  }
}

void rgb_dino_chw(const cv::Mat& rgb, std::vector<float>& cikti) {
  cv::Mat kucuk;
  cv::resize(rgb, kucuk, cv::Size(kDinoPx, kDinoPx), 0.0, 0.0, cv::INTER_AREA);
  constexpr float kOrt[3] = {0.485f, 0.456f, 0.406f};
  constexpr float kStd[3] = {0.229f, 0.224f, 0.225f};
  const size_t duzlem = static_cast<size_t>(kDinoPx) * static_cast<size_t>(kDinoPx);
  cikti.resize(3 * duzlem);
  float* c0 = cikti.data();
  float* c1 = c0 + duzlem;
  float* c2 = c1 + duzlem;
  constexpr float kOlcek = 1.0f / 255.0f;

  for (int r = 0; r < kDinoPx; ++r) {
    const cv::Vec3b* satir = kucuk.ptr<cv::Vec3b>(r);
    const size_t taban = static_cast<size_t>(r) * static_cast<size_t>(kDinoPx);
    for (int c = 0; c < kDinoPx; ++c) {
      const size_t idx = taban + static_cast<size_t>(c);
      c0[idx] = (static_cast<float>(satir[c][0]) * kOlcek - kOrt[0]) / kStd[0];
      c1[idx] = (static_cast<float>(satir[c][1]) * kOlcek - kOrt[1]) / kStd[1];
      c2[idx] = (static_cast<float>(satir[c][2]) * kOlcek - kOrt[2]) / kStd[2];
    }
  }
}

}  // namespace

struct Modeller::Ic {
  Ort::Env ortam{ORT_LOGGING_LEVEL_WARNING, "yitik"};
  Ort::MemoryInfo bellek{Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault)};
  std::unique_ptr<Ort::Session> aliked_kare;
  std::unique_ptr<Ort::Session> aliked_harita;
  std::unique_ptr<Ort::Session> lightglue;
  std::unique_ptr<Ort::Session> dino;
  bool ekran_karti = false;
};

Modeller::Modeller(const std::string& klasor, bool ekran_karti, int is_parcacigi) : ic_(std::make_unique<Ic>()) {
  namespace fs = std::filesystem;
  const fs::path kok(klasor);
  if (!fs::exists(kok) || !fs::is_directory(kok)) {
    throw std::runtime_error("Model klasoru bulunamadi: " + klasor);
  }

  Ort::SessionOptions ayar;
  ayar.SetGraphOptimizationLevel(GraphOptimizationLevel::ORT_ENABLE_ALL);
  ayar.SetIntraOpNumThreads(is_parcacigi > 0 ? is_parcacigi : 1);

  // Bellek havuzu, ALIKED'in ara haritalarini oturum basina saklayip islemcide 5 GB'i asiyordu
  ayar.DisableCpuMemArena();
  ayar.DisableMemPattern();

  if (ekran_karti) {
    try {
      OrtCUDAProviderOptions cuda_ayar{};
      ayar.AppendExecutionProvider_CUDA(cuda_ayar);
    } catch (const Ort::Exception& e) {
      throw std::runtime_error("CUDA saglayicisi baslatilamadi: " + std::string(e.what()));
    }
  }
  ic_->ekran_karti = ekran_karti;

  ic_->aliked_kare = std::make_unique<Ort::Session>(oturum_yukle(ic_->ortam, ayar, kok / "aliked_kare.onnx"));
  ic_->aliked_harita = std::make_unique<Ort::Session>(oturum_yukle(ic_->ortam, ayar, kok / "aliked_harita.onnx"));
  // Ekran kartinda 16 bit katmanli surum: eslesme en pahali adim, yari hassasiyet onu hizlandiriyor (ADR 0014)
  const char* lightglue = ekran_karti ? "lightglue_yarim.onnx" : "lightglue.onnx";
  ic_->lightglue = std::make_unique<Ort::Session>(oturum_yukle(ic_->ortam, ayar, kok / lightglue));
  ic_->dino = std::make_unique<Ort::Session>(oturum_yukle(ic_->ortam, ayar, kok / "dino.onnx"));

  // Isitma: her model icin tek bir bos calistirma
  (void)ozellik(cv::Mat::zeros(kAlikedKarePx, kAlikedKarePx, CV_8UC3));
  (void)ozellik(cv::Mat::zeros(kAlikedHaritaPx, kAlikedHaritaPx, CV_8UC3));
  {
    Ozellik bos_a;
    bos_a.kenar_px = kAlikedKarePx;
    bos_a.nokta.assign(4, cv::Point2f(0.0f, 0.0f));
    bos_a.tanim = cv::Mat::zeros(4, kTanimBoyut, CV_32F);
    Ozellik bos_b = bos_a;
    bos_b.kenar_px = kAlikedHaritaPx;
    (void)esle(bos_a, bos_b);
  }
  (void)tanimla(cv::Mat::zeros(kDinoPx, kDinoPx, CV_8UC3));
}

Modeller::~Modeller() = default;

bool Modeller::ekran_karti() const { return ic_->ekran_karti; }

Ozellik Modeller::ozellik(const cv::Mat& rgb) {
  if (rgb.empty() || rgb.type() != CV_8UC3 || rgb.rows != rgb.cols) {
    throw std::runtime_error("ALIKED girdisi bos olmayan kare CV_8UC3 RGB goruntu olmalidir");
  }
  Ort::Session* oturum = nullptr;
  if (rgb.rows == kAlikedKarePx) {
    oturum = ic_->aliked_kare.get();
  } else if (rgb.rows == kAlikedHaritaPx) {
    oturum = ic_->aliked_harita.get();
  } else {
    throw std::runtime_error("ALIKED sadece 640 veya 880 px kare goruntu kabul eder, gelen: " +
                             std::to_string(rgb.rows));
  }

  std::vector<float> girdi_veri;
  rgb_chw_01(rgb, girdi_veri);
  const std::array<int64_t, 4> sekil = {1, 3, rgb.rows, rgb.cols};
  Ort::Value girdi_tensor =
      Ort::Value::CreateTensor<float>(ic_->bellek, girdi_veri.data(), girdi_veri.size(), sekil.data(), sekil.size());

  const char* girdi_adlari[] = {"goruntu"};
  const char* cikti_adlari[] = {"nokta", "tanim", "skor"};
  auto ciktilar = oturum->Run(Ort::RunOptions{nullptr}, girdi_adlari, &girdi_tensor, 1, cikti_adlari, 3);

  const auto skor_sekil = ciktilar[2].GetTensorTypeAndShapeInfo().GetShape();
  const int64_t n = skor_sekil.size() >= 2 ? skor_sekil[1] : 0;
  const float* nokta_veri = ciktilar[0].GetTensorData<float>();
  const float* tanim_veri = ciktilar[1].GetTensorData<float>();
  const float* skor_veri = ciktilar[2].GetTensorData<float>();

  int gecerli = 0;
  for (int64_t i = 0; i < n; ++i) {
    if (skor_veri[i] > kAlikedSkorEsik) {
      ++gecerli;
    }
  }

  Ozellik oz;
  oz.kenar_px = rgb.rows;
  oz.nokta.reserve(static_cast<size_t>(gecerli));
  oz.tanim = cv::Mat(gecerli, kTanimBoyut, CV_32F);
  int yaz = 0;
  for (int64_t i = 0; i < n; ++i) {
    if (skor_veri[i] <= kAlikedSkorEsik) {
      continue;
    }
    oz.nokta.emplace_back(nokta_veri[2 * i], nokta_veri[2 * i + 1]);
    std::memcpy(oz.tanim.ptr<float>(yaz), tanim_veri + i * kTanimBoyut, kTanimBoyut * sizeof(float));
    ++yaz;
  }
  return oz;
}

Eslesme Modeller::esle(const Ozellik& a, const Ozellik& b) {
  Eslesme sonuc;
  if (a.nokta.empty() || b.nokta.empty()) {
    return sonuc;
  }
  if (a.kenar_px <= 0 || b.kenar_px <= 0) {
    throw std::runtime_error("LightGlue icin gecersiz goruntu kenar boyutu");
  }

  const int64_t n0 = static_cast<int64_t>(a.nokta.size());
  const int64_t n1 = static_cast<int64_t>(b.nokta.size());

  std::vector<float> kp0(static_cast<size_t>(n0) * 2);
  const float yari0 = static_cast<float>(a.kenar_px) * 0.5f;
  for (int64_t i = 0; i < n0; ++i) {
    kp0[static_cast<size_t>(2 * i)] = (a.nokta[static_cast<size_t>(i)].x - yari0) / yari0;
    kp0[static_cast<size_t>(2 * i + 1)] = (a.nokta[static_cast<size_t>(i)].y - yari0) / yari0;
  }

  std::vector<float> kp1(static_cast<size_t>(n1) * 2);
  const float yari1 = static_cast<float>(b.kenar_px) * 0.5f;
  for (int64_t i = 0; i < n1; ++i) {
    kp1[static_cast<size_t>(2 * i)] = (b.nokta[static_cast<size_t>(i)].x - yari1) / yari1;
    kp1[static_cast<size_t>(2 * i + 1)] = (b.nokta[static_cast<size_t>(i)].y - yari1) / yari1;
  }

  cv::Mat t0 = a.tanim.isContinuous() ? a.tanim : a.tanim.clone();
  cv::Mat t1 = b.tanim.isContinuous() ? b.tanim : b.tanim.clone();

  const std::array<int64_t, 3> kp0_sekil = {1, n0, 2};
  const std::array<int64_t, 3> kp1_sekil = {1, n1, 2};
  const std::array<int64_t, 3> t0_sekil = {1, n0, kTanimBoyut};
  const std::array<int64_t, 3> t1_sekil = {1, n1, kTanimBoyut};

  std::vector<Ort::Value> girdiler;
  girdiler.reserve(4);
  girdiler.push_back(
      Ort::Value::CreateTensor<float>(ic_->bellek, kp0.data(), kp0.size(), kp0_sekil.data(), kp0_sekil.size()));
  girdiler.push_back(
      Ort::Value::CreateTensor<float>(ic_->bellek, kp1.data(), kp1.size(), kp1_sekil.data(), kp1_sekil.size()));
  girdiler.push_back(Ort::Value::CreateTensor<float>(ic_->bellek, t0.ptr<float>(),
                                                     static_cast<size_t>(n0 * kTanimBoyut), t0_sekil.data(),
                                                     t0_sekil.size()));
  girdiler.push_back(Ort::Value::CreateTensor<float>(ic_->bellek, t1.ptr<float>(),
                                                     static_cast<size_t>(n1 * kTanimBoyut), t1_sekil.data(),
                                                     t1_sekil.size()));

  const char* girdi_adlari[] = {"nokta0", "nokta1", "tanim0", "tanim1"};
  const char* cikti_adlari[] = {"es", "guven"};
  auto ciktilar = ic_->lightglue->Run(Ort::RunOptions{nullptr}, girdi_adlari, girdiler.data(), 4, cikti_adlari, 2);

  const int64_t* es_veri = ciktilar[0].GetTensorData<int64_t>();
  const float* guven_veri = ciktilar[1].GetTensorData<float>();

  for (int64_t i = 0; i < n0; ++i) {
    const float g = guven_veri[i];
    const int64_t j = es_veri[i];
    if (g > kLightGlueGuvenEsik && j >= 0 && j < n1) {
      const auto& pa = a.nokta[static_cast<size_t>(i)];
      const auto& pb = b.nokta[static_cast<size_t>(j)];
      sonuc.a.emplace_back(static_cast<double>(pa.x), static_cast<double>(pa.y));
      sonuc.b.emplace_back(static_cast<double>(pb.x), static_cast<double>(pb.y));
      sonuc.guven.push_back(g);
    }
  }
  return sonuc;
}

cv::Mat Modeller::tanimla(const cv::Mat& rgb) {
  if (rgb.empty() || rgb.type() != CV_8UC3) {
    throw std::runtime_error("DINO girdisi bos olmayan CV_8UC3 RGB goruntu olmalidir");
  }
  std::vector<float> girdi_veri;
  rgb_dino_chw(rgb, girdi_veri);
  const std::array<int64_t, 4> sekil = {1, 3, kDinoPx, kDinoPx};
  Ort::Value girdi_tensor =
      Ort::Value::CreateTensor<float>(ic_->bellek, girdi_veri.data(), girdi_veri.size(), sekil.data(), sekil.size());

  const char* girdi_adlari[] = {"goruntu"};
  const char* cikti_adlari[] = {"tanim"};
  auto ciktilar = ic_->dino->Run(Ort::RunOptions{nullptr}, girdi_adlari, &girdi_tensor, 1, cikti_adlari, 1);

  const float* cikti_veri = ciktilar[0].GetTensorData<float>();
  cv::Mat tanim(1, kDinoBoyut, CV_32F);
  std::memcpy(tanim.ptr<float>(0), cikti_veri, kDinoBoyut * sizeof(float));
  return tanim;
}

}  // namespace yitik
