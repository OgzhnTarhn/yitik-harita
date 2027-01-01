#include <algorithm>
#include <cmath>
#include <filesystem>
#include <iostream>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>

#include <httplib.h>
#include <nlohmann/json.hpp>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include "json_yaz.hpp"
#include "yitik/filtre.hpp"
#include "yitik/guven.hpp"
#include "yitik/konumla.hpp"

namespace {

using json = nlohmann::json;

constexpr size_t kAzamiGovde = 8 * 1024 * 1024;
constexpr int kAzamiKenar = 8192;
constexpr double kAzamiStdM = 10000.0;
constexpr double kAzamiArtimM = 10000.0;  // iki kare arasi
constexpr double kAzamiKonumM = 1e8;      // UTM koordinatlari bunun cok altinda
constexpr double kAzamiEgim = 1.0;  // radyan; ufka yakin bakista yer izdusumu bozulur
constexpr const char* kJsonTipi = "application/json; charset=utf-8";

void kullanim_yaz(std::ostream& os) {
  os << "Kullanim: yitik_sunucu --harita KLASOR --modeller KLASOR --guven DOSYA "
     << "[--ekran-karti] [--port 8090] [--adres 127.0.0.1] [--is N]\n";
}

std::string deger_al(int& i, int argc, char** argv, const std::string& bayrak) {
  if (i + 1 >= argc) {
    throw std::invalid_argument("Eksik parametre degeri: " + bayrak);
  }
  return argv[++i];
}

void json_yanit(httplib::Response& res, int durum, const json& govde) {
  res.status = durum;
  res.set_content(govde.dump(), kJsonTipi);
}

void hata_yanit(httplib::Response& res, int durum, const std::string& mesaj) {
  json_yanit(res, durum, json{{"hata", mesaj}});
}

double sonlu_sayi(const json& j, const char* ad) {
  if (!j.contains(ad) || !j.at(ad).is_number()) {
    throw std::invalid_argument("Eksik veya gecersiz sayi alani: " + std::string(ad));
  }
  const double v = j.at(ad).get<double>();
  if (!std::isfinite(v)) {
    throw std::invalid_argument("Sonlu olmayan sayi alani: " + std::string(ad));
  }
  return v;
}

json filtre_json(const yitik::ParcacikFiltresi& filtre, double yaw) {
  const auto d = filtre.kestirim();
  return {{"e", d.e}, {"n", d.n}, {"std_m", d.std_m}, {"kalan_yol_m", filtre.kalan_yol(yaw)}};
}

// Harita adi yalniz --harita klasorunun yanindaki klasorleri secer; yol ayraci ve nokta kabul edilmez
std::string kardes_harita(const std::string& harita_dir, const std::string& ad) {
  const bool uygun = !ad.empty() && ad.size() <= 40 && std::all_of(ad.begin(), ad.end(), [](unsigned char c) {
    return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-';
  });
  if (!uygun) {
    throw std::invalid_argument("Gecersiz harita adi");
  }
  auto klasor = std::filesystem::absolute(harita_dir).lexically_normal();
  if (!klasor.has_filename()) {
    klasor = klasor.parent_path();  // sondaki yol ayraci
  }
  return (klasor.parent_path() / ad).string();
}

struct UcusDurumu {
  std::mutex kilit;
  std::string harita_dir;
  yitik::Harita harita;
  yitik::Modeller modeller;
  yitik::GuvenPaketi guven;
  std::unique_ptr<yitik::ParcacikFiltresi> filtre;
  std::unique_ptr<yitik::KareKonumlayici> konumlayici;

  UcusDurumu(const std::string& harita_dir, const std::string& modeller_dir, const std::string& guven_dosya,
             bool ekran_karti, int is_parcacigi)
      : harita_dir(harita_dir),
        harita(yitik::Harita::oku(harita_dir)),
        modeller(modeller_dir, ekran_karti, is_parcacigi),
        guven(yitik::GuvenPaketi::oku(guven_dosya)) {
    guven.denetle(harita.yerlesimli());
  }
};

}  // namespace

int main(int argc, char** argv) {
  std::string harita_dir;
  std::string modeller_dir;
  std::string guven_dosya;
  std::string adres = "127.0.0.1";
  bool ekran_karti = false;
  int port = 8090;
  int is_parcacigi = 4;

  try {
    for (int i = 1; i < argc; ++i) {
      const std::string arg = argv[i];
      if (arg == "--help" || arg == "-h") {
        kullanim_yaz(std::cout);
        return 0;
      } else if (arg == "--harita") {
        harita_dir = deger_al(i, argc, argv, arg);
      } else if (arg == "--modeller") {
        modeller_dir = deger_al(i, argc, argv, arg);
      } else if (arg == "--guven") {
        guven_dosya = deger_al(i, argc, argv, arg);
      } else if (arg == "--ekran-karti") {
        ekran_karti = true;
      } else if (arg == "--port") {
        port = std::stoi(deger_al(i, argc, argv, arg));
        if (port <= 0 || port > 65535) {
          throw std::invalid_argument("--port 1-65535 araliginda olmalidir");
        }
      } else if (arg == "--adres") {
        adres = deger_al(i, argc, argv, arg);
      } else if (arg == "--is") {
        is_parcacigi = std::stoi(deger_al(i, argc, argv, arg));
        if (is_parcacigi <= 0) {
          throw std::invalid_argument("--is pozitif bir tamsayi olmalidir");
        }
      } else {
        std::cerr << "Bilinmeyen arguman: " << arg << "\n";
        kullanim_yaz(std::cerr);
        return 2;
      }
    }
  } catch (const std::exception& e) {
    std::cerr << "Arguman hatasi: " << e.what() << "\n";
    kullanim_yaz(std::cerr);
    return 2;
  }

  if (harita_dir.empty() || modeller_dir.empty() || guven_dosya.empty()) {
    std::cerr << "Zorunlu argumanlar eksik.\n";
    kullanim_yaz(std::cerr);
    return 2;
  }

  try {
    UcusDurumu durum(harita_dir, modeller_dir, guven_dosya, ekran_karti, is_parcacigi);
    httplib::Server sunucu;
    sunucu.set_payload_max_length(kAzamiGovde);

    sunucu.Get("/saglik", [&durum](const httplib::Request&, httplib::Response& res) {
      std::lock_guard<std::mutex> lk(durum.kilit);
      json_yanit(res, 200,
                 {
                     {"durum", durum.filtre ? "ucus" : "hazir"},
                     {"ekran_karti", durum.modeller.ekran_karti()},
                 });
    });

    sunucu.Post("/ucus", [&durum](const httplib::Request& req, httplib::Response& res) {
      try {
        const json j = json::parse(req.body);
        const double e = sonlu_sayi(j, "e");
        const double n = sonlu_sayi(j, "n");
        const double std_m = sonlu_sayi(j, "std_m");
        if (std_m <= 0.0 || std_m > kAzamiStdM) {
          throw std::invalid_argument("std_m 0 ile 10000 m arasinda olmalidir");
        }
        if (std::abs(e) > kAzamiKonumM || std::abs(n) > kAzamiKonumM) {
          throw std::invalid_argument("e ve n metre cinsinden UTM koordinati olmalidir");
        }
        if (!j.contains("kamera") || !j.at("kamera").is_object()) {
          throw std::invalid_argument("kamera nesnesi eksik");
        }
        const auto& kj = j.at("kamera");
        if (!kj.contains("genislik") || !kj.at("genislik").is_number_integer() || !kj.contains("yukseklik") ||
            !kj.at("yukseklik").is_number_integer()) {
          throw std::invalid_argument("kamera genislik ve yukseklik tamsayi olmalidir");
        }
        yitik::Kamera kamera;
        kamera.genislik = kj.at("genislik").get<int>();
        kamera.yukseklik = kj.at("yukseklik").get<int>();
        kamera.yatay_fov = sonlu_sayi(kj, "yatay_fov");
        if (kamera.genislik <= 0 || kamera.yukseklik <= 0 || kamera.genislik > kAzamiKenar ||
            kamera.yukseklik > kAzamiKenar || kamera.yatay_fov < 0.05 || kamera.yatay_fov > 3.0) {
          throw std::invalid_argument("Gecersiz kamera parametreleri");
        }

        std::lock_guard<std::mutex> lk(durum.kilit);
        // Once yenisi kurulur: bir adim hata verirse suren ucus oldugu gibi kalir
        yitik::Harita harita =
            j.contains("harita")
                ? yitik::Harita::oku(kardes_harita(durum.harita_dir, j.at("harita").get<std::string>()))
                : durum.harita;
        durum.guven.denetle(harita.yerlesimli());
        auto filtre = std::make_unique<yitik::ParcacikFiltresi>(cv::Point2d(e, n), std_m);
        durum.konumlayici = std::make_unique<yitik::KareKonumlayici>(kamera, durum.modeller, harita);
        durum.harita = std::move(harita);
        durum.filtre = std::move(filtre);
        const auto k = durum.filtre->kestirim();
        json_yanit(res, 200,
                   {
                       {"durum", "ucus"},
                       {"filtre", {{"e", k.e}, {"n", k.n}, {"std_m", k.std_m}}},
                   });
      } catch (const std::exception& e) {
        hata_yanit(res, 400, e.what());
      }
    });

    sunucu.Post("/kare", [&durum](const httplib::Request& req, httplib::Response& res) {
      std::lock_guard<std::mutex> lk(durum.kilit);
      if (!durum.filtre || !durum.konumlayici) {
        hata_yanit(res, 409, "Aktif ucus yok");
        return;
      }
      if (!req.is_multipart_form_data() || !req.has_file("olcum")) {
        hata_yanit(res, 400, "Multipart form icinde olcum alani gereklidir");
        return;
      }

      double yaw = 0.0, pitch = 0.0, roll = 0.0, h = 0.0, artim_e = 0.0, artim_n = 0.0;
      double artim_std = 0.0;
      bool yalniz_odometri = false, artim_olculdu = true;
      cv::Mat rgb;

      try {
        const json oj = json::parse(req.get_file_value("olcum").content);
        yaw = sonlu_sayi(oj, "yaw");
        pitch = sonlu_sayi(oj, "pitch");
        roll = sonlu_sayi(oj, "roll");
        h = sonlu_sayi(oj, "h");
        artim_e = sonlu_sayi(oj, "artim_e");
        artim_n = sonlu_sayi(oj, "artim_n");
        if (h < 1.0 || std::abs(pitch) > kAzamiEgim || std::abs(roll) > kAzamiEgim) {
          throw std::invalid_argument("h en az 1 m, pitch ve roll en cok 1 radyan olmalidir");
        }
        if (std::abs(artim_e) > kAzamiArtimM || std::abs(artim_n) > kAzamiArtimM) {
          throw std::invalid_argument("artim_e ve artim_n en cok 10000 m olmalidir");
        }
        // Istege bagli: hareketin bildirilen belirsizligi ve goruntuden gercekten olculup olculmedigi (ADR 0023)
        if (oj.contains("artim_std_m")) {
          artim_std = sonlu_sayi(oj, "artim_std_m");
          if (artim_std < 0.0 || artim_std > kAzamiStdM) {
            throw std::invalid_argument("artim_std_m 0 ile 10000 m arasinda olmalidir");
          }
        }
        if (oj.contains("artim_olculdu")) {
          if (!oj.at("artim_olculdu").is_boolean()) {
            throw std::invalid_argument("artim_olculdu mantiksal deger olmalidir");
          }
          artim_olculdu = oj.at("artim_olculdu").get<bool>();
        }
        if (oj.contains("yalniz_odometri")) {
          if (!oj.at("yalniz_odometri").is_boolean()) {
            throw std::invalid_argument("yalniz_odometri mantiksal deger olmalidir");
          }
          yalniz_odometri = oj.at("yalniz_odometri").get<bool>();
        }

        if (!yalniz_odometri) {
          if (!req.has_file("kare")) {
            throw std::invalid_argument("Multipart form icinde kare dosyasi gereklidir");
          }
          const std::string& icerik = req.get_file_value("kare").content;
          if (icerik.empty()) {
            throw std::invalid_argument("Kare dosyasi bos");
          }
          std::vector<unsigned char> tampon(icerik.begin(), icerik.end());
          cv::Mat bgr = cv::imdecode(tampon, cv::IMREAD_COLOR);
          if (bgr.empty()) {
            throw std::invalid_argument("Kare goruntusu cozulemedi");
          }
          const cv::Size beklenen = durum.konumlayici->kare_boyutu();
          if (bgr.size() != beklenen) {
            throw std::invalid_argument("Kare boyutu ucusun kamerasiyla uyusmuyor");
          }
          cv::cvtColor(bgr, rgb, cv::COLOR_BGR2RGB);
        }
      } catch (const std::exception& e) {
        hata_yanit(res, 400, e.what());
        return;
      }

      try {
        // Artim, bir onceki kareden (ilk karede ucusun basindan) bu yana olan harekettir
        const cv::Point2d artim(artim_e, artim_n);
        durum.filtre->ilerle(artim, artim_std);

        if (yalniz_odometri) {
          durum.konumlayici->kaydir(artim_olculdu ? std::optional<cv::Point2d>(artim) : std::nullopt);
          json_yanit(res, 200,
                     {
                         {"olcum", {{"konum", nullptr}, {"p", 0.0}, {"pl_m", nullptr}, {"sure_ms", 0.0}, {"adaylar", json::array()}}},
                         {"filtre", filtre_json(*durum.filtre, yaw)},
                     });
          return;
        }

        const auto on = durum.filtre->kestirim();
        yitik::Olcum olcum{yaw, pitch, roll, h, cv::Point2d(on.e, on.n)};
        const yitik::KonumlamaSonucu sonuc = durum.konumlayici->konumla(
            rgb, olcum, artim_olculdu ? std::optional<cv::Point2d>(artim) : std::nullopt);
        const yitik::Karar karar = durum.guven.karar(sonuc.adaylar, olcum.yaw, olcum.h);

        if (sonuc.skor) yitik::kanit_uygula(*durum.filtre, *sonuc.skor);
        if (!karar.konumlar.empty()) {
          double toplam = 0.0;
          for (double p_i : karar.olasiliklar) {
            toplam += p_i;
          }
          const double bolen = std::max(1.0, toplam / 0.98);
          std::vector<double> olasiliklar(karar.olasiliklar.size());
          for (size_t i = 0; i < olasiliklar.size(); ++i) {
            olasiliklar[i] = karar.olasiliklar[i] / bolen;
          }
          const std::vector<double> std_m(karar.konumlar.size(), 5.0);
          durum.filtre->guncelle(karar.konumlar, olasiliklar, std_m);
        }

        json_yanit(res, 200,
                   {
                       {"olcum", yitik::olcum_json(karar, sonuc.adaylar, sonuc.sure_ms)},
                       {"filtre", filtre_json(*durum.filtre, yaw)},
                   });
      } catch (const std::exception& e) {
        hata_yanit(res, 500, e.what());
      }
    });

    if (!sunucu.listen(adres, port)) {
      std::cerr << "Sunucu baslatilamadi: " << adres << ":" << port << "\n";
      return 1;
    }
    return 0;
  } catch (const std::exception& e) {
    std::cerr << "Hata: " << e.what() << "\n";
    return 1;
  }
}
