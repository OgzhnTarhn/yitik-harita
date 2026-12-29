#include <bit>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include "yitik/konumla.hpp"

namespace yitik {
namespace {

static_assert(std::endian::native == std::endian::little);

constexpr std::uint64_t kImza = 0x314C454F4B495459ULL;  // "YTIKOEL1"
constexpr int kTanimBoyut = 128;
constexpr int kEnCokNokta = 1 << 16;

struct Baslik {
  std::uint64_t imza = kImza, parmak_izi = 0, adet = 0;
  double parca_m = 0.0, gsd = 0.0;
};

std::uint64_t karistir(std::uint64_t h, const uchar* veri, size_t bayt) {
  constexpr std::uint64_t kAsal = 1099511628211ULL;
  size_t i = 0;
  for (; i + 8 <= bayt; i += 8) {
    std::uint64_t v = 0;
    std::memcpy(&v, veri + i, 8);
    h = (h ^ v) * kAsal;
    h ^= h >> 32;
  }
  for (; i < bayt; ++i) h = (h ^ veri[i]) * kAsal;
  return h;
}

template <class T>
void yaz(std::ofstream& f, const T* veri, size_t adet) {
  f.write(reinterpret_cast<const char*>(veri), static_cast<std::streamsize>(adet * sizeof(T)));
}

template <class T>
bool oku(std::ifstream& f, T* veri, size_t adet) {
  return static_cast<bool>(
      f.read(reinterpret_cast<char*>(veri), static_cast<std::streamsize>(adet * sizeof(T))));
}

}  // namespace

std::uint64_t OzellikDeposu::parmak_izi(const Harita& h) {
  std::uint64_t iz = 14695981039346656037ULL;
  for (const cv::Mat* m : {&h.rgb, &h.maske}) {
    for (int r = 0; r < m->rows; ++r) iz = karistir(iz, m->ptr<uchar>(r), static_cast<size_t>(m->cols) * m->elemSize());
  }
  const double konum[] = {h.x0, h.y0, h.gsd};
  iz = karistir(iz, reinterpret_cast<const uchar*>(konum), sizeof(konum));
  if (!h.merkezler.empty()) {
    iz = karistir(iz, reinterpret_cast<const uchar*>(h.merkezler.data()), h.merkezler.size() * sizeof(cv::Point2d));
  }
  return iz;
}

void OzellikDeposu::olustur(const std::string& yol, const Harita& harita, double parca_m, double gsd,
                            const std::function<HaritaOzelligi(cv::Point2d)>& hesapla) {
  const std::string gecici = yol + ".yarim";
  {
    std::ofstream f(gecici, std::ios::binary | std::ios::trunc);
    if (!f) throw std::runtime_error("Ozellik deposu yazilamadi: " + gecici);
    Baslik b;
    b.parmak_izi = parmak_izi(harita);
    b.adet = harita.merkezler.size();
    b.parca_m = parca_m;
    b.gsd = gsd;
    yaz(f, &b, 1);
    std::vector<std::uint64_t> yerler(b.adet, 0);
    yaz(f, yerler.data(), yerler.size());
    for (size_t i = 0; i < harita.merkezler.size(); ++i) {
      const HaritaOzelligi k = hesapla(harita.merkezler[i]);
      yerler[i] = static_cast<std::uint64_t>(f.tellp());
      const std::int32_t sayilar[2] = {static_cast<std::int32_t>(k.oz.nokta.size()), k.oz.kenar_px};
      const double kose[2] = {k.x0, k.y0};
      yaz(f, sayilar, 2);
      yaz(f, kose, 2);
      if (k.oz.nokta.empty()) continue;
      cv::Mat yarim;  // 16 bit: en buyuk haritada dosya yarilanir
      k.oz.tanim.convertTo(yarim, CV_16F);
      yaz(f, k.oz.nokta.data(), k.oz.nokta.size());
      yaz(f, yarim.ptr<uchar>(), yarim.total() * yarim.elemSize());
    }
    f.seekp(sizeof(Baslik));
    yaz(f, yerler.data(), yerler.size());
    f.flush();
    if (!f) throw std::runtime_error("Ozellik deposu yazilamadi: " + gecici);
  }
  std::filesystem::rename(gecici, yol);
}

std::optional<OzellikDeposu> OzellikDeposu::ac(const std::string& yol, const Harita& harita, double parca_m,
                                               double gsd) {
  OzellikDeposu d;
  d.akis_.open(yol, std::ios::binary);
  Baslik b;
  if (!d.akis_ || !oku(d.akis_, &b, 1) || b.imza != kImza) return std::nullopt;
  if (b.adet != harita.merkezler.size() || b.parca_m != parca_m || b.gsd != gsd) return std::nullopt;
  if (b.parmak_izi != parmak_izi(harita)) return std::nullopt;
  d.yerler_.resize(b.adet);
  if (!oku(d.akis_, d.yerler_.data(), d.yerler_.size())) return std::nullopt;
  return d;
}

HaritaOzelligi OzellikDeposu::oku_sira(size_t i) {
  HaritaOzelligi k;
  std::int32_t sayilar[2] = {0, 0};
  double kose[2] = {0.0, 0.0};
  akis_.clear();
  akis_.seekg(static_cast<std::streamoff>(yerler_.at(i)));
  bool tamam = oku(akis_, sayilar, 2) && oku(akis_, kose, 2) && sayilar[0] >= 0 && sayilar[0] <= kEnCokNokta;
  if (tamam) {
    k.x0 = kose[0];
    k.y0 = kose[1];
    k.oz.kenar_px = sayilar[1];
    k.oz.nokta.resize(static_cast<size_t>(sayilar[0]));
    k.oz.tanim = cv::Mat(sayilar[0], kTanimBoyut, CV_32F);
    if (sayilar[0] > 0) {
      cv::Mat yarim(sayilar[0], kTanimBoyut, CV_16F);
      tamam = oku(akis_, k.oz.nokta.data(), k.oz.nokta.size()) &&
              oku(akis_, yarim.ptr<uchar>(), yarim.total() * yarim.elemSize());
      if (tamam) yarim.convertTo(k.oz.tanim, CV_32F);
    }
  }
  if (!tamam) throw std::runtime_error("Ozellik deposu bozuk: kayit " + std::to_string(i));
  return k;
}

}  // namespace yitik
