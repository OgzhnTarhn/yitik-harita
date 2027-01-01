#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>

#include "json_yaz.hpp"
#include "yitik/guven.hpp"
#include "yitik/konumla.hpp"

namespace {

using json = nlohmann::json;

void kullanim_yaz(std::ostream& os) {
  os << "Kullanim: yitik_motor --harita KLASOR --modeller KLASOR --guven DOSYA "
     << "--kareler DOSYA.json --cikti DOSYA.json [--ekran-karti] [--is N] [--ozellik-yaz]\n"
     << "--ozellik-yaz: harita parcalarinin ozelliklerini harita klasorune yazar ve cikar\n";
}

double tepe_bellek_mb() {
  std::ifstream f("/proc/self/status");
  std::string satir;
  while (std::getline(f, satir)) {
    if (satir.rfind("VmHWM:", 0) == 0) {
      std::istringstream ss(satir.substr(6));
      double kb = 0.0;
      if (ss >> kb) {
        return kb / 1024.0;
      }
    }
  }
  return 0.0;
}

std::string deger_al(int& i, int argc, char** argv, const std::string& bayrak) {
  if (i + 1 >= argc) {
    throw std::invalid_argument("Eksik parametre degeri: " + bayrak);
  }
  return argv[++i];
}

double json_sayi(const json& j, const char* ad) {
  if (!j.contains(ad) || !j.at(ad).is_number()) {
    throw std::runtime_error("JSON icinde eksik veya gecersiz sayi alani: " + std::string(ad));
  }
  return j.at(ad).get<double>();
}

}  // namespace

int main(int argc, char** argv) {
  std::string harita_dir;
  std::string modeller_dir;
  std::string guven_dosya;
  std::string kareler_dosya;
  std::string cikti_dosya;
  bool ekran_karti = false;
  bool ozellik_yaz = false;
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
      } else if (arg == "--kareler") {
        kareler_dosya = deger_al(i, argc, argv, arg);
      } else if (arg == "--cikti") {
        cikti_dosya = deger_al(i, argc, argv, arg);
      } else if (arg == "--ekran-karti") {
        ekran_karti = true;
      } else if (arg == "--ozellik-yaz") {
        ozellik_yaz = true;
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

  if (harita_dir.empty() || modeller_dir.empty() || guven_dosya.empty() || kareler_dosya.empty() ||
      cikti_dosya.empty()) {
    std::cerr << "Zorunlu argumanlar eksik.\n";
    kullanim_yaz(std::cerr);
    return 2;
  }

  try {
    namespace fs = std::filesystem;
    std::ifstream kare_akisi(kareler_dosya);
    if (!kare_akisi) {
      throw std::runtime_error("Kareler JSON dosyasi acilamadi: " + kareler_dosya);
    }
    json girdi;
    kare_akisi >> girdi;

    if (!girdi.contains("kamera") || !girdi.at("kamera").is_object()) {
      throw std::runtime_error("Kareler JSON icinde kamera nesnesi yok");
    }
    if (!girdi.contains("kareler") || !girdi.at("kareler").is_array()) {
      throw std::runtime_error("Kareler JSON icinde kareler dizisi yok");
    }

    const auto& kj = girdi.at("kamera");
    yitik::Kamera kamera;
    kamera.genislik = kj.at("genislik").get<int>();
    kamera.yukseklik = kj.at("yukseklik").get<int>();
    kamera.yatay_fov = json_sayi(kj, "yatay_fov");

    yitik::Harita harita = yitik::Harita::oku(harita_dir);
    yitik::Modeller modeller(modeller_dir, ekran_karti, is_parcacigi);
    yitik::GuvenPaketi guven = yitik::GuvenPaketi::oku(guven_dosya);
    const bool yerlesimli = harita.yerlesimli();
    yitik::KareKonumlayici konumlayici(kamera, modeller, std::move(harita));
    if (ozellik_yaz) {
      konumlayici.depo_yaz((fs::path(harita_dir) / "ozellikler.bin").string());
      return 0;
    }
    guven.denetle(yerlesimli);

    const fs::path taban_klasor = fs::path(kareler_dosya).parent_path();
    json kare_ciktilar = json::array();

    for (const auto& k : girdi.at("kareler")) {
      const std::string dosya_adi = k.at("dosya").get<std::string>();
      const fs::path tam_yol = taban_klasor / dosya_adi;
      cv::Mat bgr = cv::imread(tam_yol.string(), cv::IMREAD_COLOR);
      if (bgr.empty()) {
        throw std::runtime_error("Kare goruntusu okunamadi: " + tam_yol.string());
      }
      cv::Mat rgb;
      cv::cvtColor(bgr, rgb, cv::COLOR_BGR2RGB);

      yitik::Olcum olcum;
      olcum.yaw = json_sayi(k, "yaw");
      olcum.pitch = json_sayi(k, "pitch");
      olcum.roll = json_sayi(k, "roll");
      olcum.h = json_sayi(k, "h");
      olcum.on_konum = cv::Point2d(json_sayi(k, "on_e"), json_sayi(k, "on_n"));

      const yitik::KonumlamaSonucu sonuc = konumlayici.konumla(rgb, olcum);
      const yitik::Karar karar = guven.karar(sonuc.adaylar, olcum.yaw, olcum.h);

      json satir = yitik::olcum_json(karar, sonuc.adaylar, sonuc.sure_ms);
      satir["dosya"] = dosya_adi;
      satir["asama_ms"] = {{"kare", sonuc.kare_ms}, {"harita", sonuc.harita_ms}, {"esleme", sonuc.esleme_ms},
                           {"cozum", sonuc.cozum_ms}};
      kare_ciktilar.push_back(std::move(satir));
    }

    const json cikti = {
        {"ekran_karti", modeller.ekran_karti()},
        {"hazir_ozellik", konumlayici.depo_var()},
        {"bellek_mb", tepe_bellek_mb()},
        {"kareler", kare_ciktilar},
    };

    const fs::path cikti_yolu(cikti_dosya);
    if (cikti_yolu.has_parent_path()) {
      fs::create_directories(cikti_yolu.parent_path());
    }
    std::ofstream cikti_akisi(cikti_yolu);
    if (!cikti_akisi) {
      throw std::runtime_error("Cikti dosyasi yazilamadi: " + cikti_dosya);
    }
    cikti_akisi << cikti.dump(2) << "\n";
    return 0;
  } catch (const std::exception& e) {
    std::cerr << "Hata: " << e.what() << "\n";
    return 1;
  }
}
