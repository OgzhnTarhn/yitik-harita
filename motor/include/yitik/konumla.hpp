#pragma once
// Harita, ONNX modelleri ve tek kare konumlama. Python karsiligi: src/yitik/aday.py, src/yitik/konumla.py
#include <cstdint>
#include <fstream>
#include <functional>
#include <list>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <vector>

#include "yitik/geometri.hpp"
#include "yitik/guven.hpp"
#include "yitik/yerlesim.hpp"

namespace yitik {

// Klasor: harita.png (RGB; gecersiz piksel siyah), maske.png (0/255), harita.json
// {"x0","y0","gsd","parca_m","dizin_gsd"}, merkezler.bin (float64 n*2), tanimlar.bin (float32 n*768)
// Istege bagli: hucreler.bin (int8 satir*sutun*384, bos hucre sifir) ve harita.json "hucre" {"x0","y0","hucre_m","satir",
// "sutun","olcek"}; varsa yerlesimli arama kullanilir ve tanimlar.bin gerekmez (ADR 0023)
struct Harita {
  cv::Mat rgb;    // CV_8UC3, RGB sirasi
  cv::Mat maske;  // CV_8UC1
  double x0 = 0, y0 = 0, gsd = 0, parca_m = 130, dizin_gsd = 0.6;
  std::vector<cv::Point2d> merkezler;
  cv::Mat tanimlar;    // CV_32F, n x 768
  cv::Mat hucreler;  // CV_8S, (satir*sutun) x 384; kopyalari ayni bellegi paylasir
  int hucre_satir = 0, hucre_sutun = 0;
  double hucre_x0 = 0, hucre_y0 = 0, hucre_m = 0, hucre_olcek = 0;
  bool yerlesimli() const { return !hucreler.empty(); }
  std::string klasor;  // okundugu yer; bellekte kurulan haritada bos
  static Harita oku(const std::string& klasor);
};

struct Parca {
  cv::Mat rgb;
  double x0 = 0, y0 = 0;
};
Parca parca_kes(const Harita&, cv::Point2d merkez, double parca_m, double gsd);
// donen H: kare pikseli -> parca pikseli
cv::Mat kuzeye_cevir(const cv::Mat& kare_rgb, const Kamera&, double yaw, double pitch, double roll, double h, double gsd,
                     double kenar_m, cv::Matx33d& H);

struct AdayMerkez {
  cv::Point2d merkez;
  double skor;
};
std::vector<AdayMerkez> ara(const Harita&, const cv::Mat& tanim, cv::Point2d on_konum, double yaricap_m, int k);

struct Ozellik {
  std::vector<cv::Point2f> nokta;
  cv::Mat tanim;  // CV_32F, n x 128
  int kenar_px = 0;
};
struct HaritaOzelligi {
  Ozellik oz;
  double x0 = 0, y0 = 0;
};

// Harita parcalarinin ucustan once hesaplanmis ozellikleri. Diskte durur, istenen parca okunur (bellek siniri 2 GB).
// Harita degismisse (ornegin onarilmissa) parmak izi tutmaz ve ac() bos doner.
class OzellikDeposu {
 public:
  static std::uint64_t parmak_izi(const Harita&);
  static void olustur(const std::string& yol, const Harita&, double parca_m, double gsd,
                      const std::function<HaritaOzelligi(cv::Point2d)>& hesapla);
  static std::optional<OzellikDeposu> ac(const std::string& yol, const Harita&, double parca_m, double gsd);
  HaritaOzelligi oku_sira(size_t i);

 private:
  std::ifstream akis_;
  std::vector<std::uint64_t> yerler_;
};

struct Eslesme {
  std::vector<cv::Point2d> a, b;
  std::vector<float> guven;
};

class Modeller {
 public:
  // klasor: aliked_kare.onnx (640 px), aliked_harita.onnx (880 px), lightglue.onnx, dino.onnx
  Modeller(const std::string& klasor, bool ekran_karti, int is_parcacigi = 4);
  ~Modeller();
  Ozellik ozellik(const cv::Mat& rgb);              // kenari 640 ya da 880 olan kare goruntu
  Eslesme esle(const Ozellik& a, const Ozellik& b);  // guven > 0.1
  cv::Mat tanimla(const cv::Mat& rgb);               // 1 x 768
  cv::Mat hucrele(const cv::Mat& rgb);               // 256 x 384, satirlar birim uzunlukta (bos hucreler de)
  // Karenin butun yerlerdeki benzerligi, on_konum cevresindeki yaricapta; harita o bolgede yoksa bos
  SkorHaritasi skorla(const Harita&, const cv::Mat& hucreler, const cv::Mat& maske, cv::Point2d on_konum,
                      double yaricap_m);
  bool ekran_karti() const;
  bool yerlesim_var() const;  // model klasorunde yerlesim.onnx var mi

 private:
  struct Ic;
  std::unique_ptr<Ic> ic_;
};

struct Olcum {
  double yaw = 0, pitch = 0, roll = 0, h = 0;
  cv::Point2d on_konum;
};

struct KonumlamaSonucu {
  std::vector<Aday> adaylar;
  std::optional<SkorHaritasi> skor;  // yalniz yerlesimli aramada
  double sure_ms = 0;
  // kare: cevirme + aday arama + kare ozelligi; harita: parca ozellikleri; esleme: LightGlue; cozum: konum
  double kare_ms = 0, harita_ms = 0, esleme_ms = 0, cozum_ms = 0;
};

class KareKonumlayici {
 public:
  KareKonumlayici(Kamera kamera, Modeller& modeller, Harita harita);
  void depo_yaz(const std::string& yol);  // butun harita parcalarinin ozelligini hesaplar
  bool depo_ac(const std::string& yol);   // dosya yoksa ya da harita degismisse false; ozellikler ucusta hesaplanir
  bool depo_var() const { return depo_.has_value(); }
  // artim: onceki kareden bu yana olculen (dogu, kuzey) yol; dort karelik gorus icin. Bos: eski kareler birakilir
  KonumlamaSonucu konumla(const cv::Mat& kare_rgb, const Olcum& olcum, std::optional<cv::Point2d> artim = {});
  void kaydir(std::optional<cv::Point2d> artim) { genis_.kaydir(artim); }  // goruntusuz adim
  const Harita& harita() const { return harita_; }
  cv::Size kare_boyutu() const { return {kamera_.genislik, kamera_.yukseklik}; }

  double gsd = 0.25, parca_m = 220.0, yaricap_m = 300.0, esik_m = 3.0;
  int k = 5, en_az_ic = 8;

 private:
  Kamera kamera_;
  Modeller& modeller_;
  Harita harita_;
  GenisParca genis_;
  using Anahtar = std::pair<long long, long long>;
  using Kayit = HaritaOzelligi;
  static Anahtar anahtar(cv::Point2d merkez);
  Kayit hesapla(cv::Point2d merkez);
  std::optional<OzellikDeposu> depo_;
  std::map<Anahtar, size_t> depo_sirasi_;
  std::list<std::pair<Anahtar, Kayit>> sira_;
  std::map<Anahtar, std::list<std::pair<Anahtar, Kayit>>::iterator> onbellek_;
  const Kayit& harita_ozelligi(cv::Point2d merkez);
};

}  // namespace yitik
