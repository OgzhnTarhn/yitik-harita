#include "yitik/konumla.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <stdexcept>
#include <utility>
#include <vector>

#include <opencv2/imgproc.hpp>

namespace yitik {
namespace {

constexpr size_t kOnbellekKapasite = 64;
constexpr double kKareKenarM = 160.0;

cv::Mat tanim_parcasi(const cv::Mat& kare_rgb, const cv::Mat& kuzey_parca, const Kamera& kamera, const Harita& harita,
                      const Olcum& olcum, double gsd, double kenar_m) {
  const int hedef_boyut = std::max(1, static_cast<int>(std::nearbyint(harita.parca_m / harita.dizin_gsd)));
  if (harita.parca_m <= kenar_m + 1e-6) {
    const int s = kuzey_parca.rows;
    const int kirp_px = std::min(s, std::max(1, static_cast<int>(std::nearbyint(harita.parca_m / gsd))));
    const int bas = (s - kirp_px) / 2;
    cv::Mat merkez_parca = kuzey_parca(cv::Rect(bas, bas, kirp_px, kirp_px));
    if (kirp_px == hedef_boyut) {
      return merkez_parca.clone();
    }
    const int interp = (hedef_boyut < kirp_px) ? cv::INTER_AREA : cv::INTER_LINEAR;
    cv::Mat sonuc;
    cv::resize(merkez_parca, sonuc, cv::Size(hedef_boyut, hedef_boyut), 0.0, 0.0, interp);
    return sonuc;
  }

  cv::Matx33d h_gecici;
  return kuzeye_cevir(kare_rgb, kamera, olcum.yaw, olcum.pitch, olcum.roll, olcum.h, harita.dizin_gsd, harita.parca_m,
                      h_gecici);
}

}  // namespace

KareKonumlayici::KareKonumlayici(Kamera kamera, Modeller& modeller, Harita harita)
    : kamera_(kamera), modeller_(modeller), harita_(std::move(harita)), genis_(harita_.dizin_gsd) {
  if (harita_.yerlesimli() && !modeller_.yerlesim_var()) {
    throw std::runtime_error("Harita yerlesimli arama istiyor ama model klasorunde yerlesim.onnx yok");
  }
  if (!harita_.klasor.empty()) depo_ac(harita_.klasor + "/ozellikler.bin");
}

KareKonumlayici::Anahtar KareKonumlayici::anahtar(cv::Point2d merkez) {
  return {static_cast<long long>(std::nearbyint(merkez.x * 1000.0)),
          static_cast<long long>(std::nearbyint(merkez.y * 1000.0))};
}

KareKonumlayici::Kayit KareKonumlayici::hesapla(cv::Point2d merkez) {
  const Parca p = parca_kes(harita_, merkez, parca_m, gsd);
  return Kayit{modeller_.ozellik(p.rgb), p.x0, p.y0};
}

void KareKonumlayici::depo_yaz(const std::string& yol) {
  OzellikDeposu::olustur(yol, harita_, parca_m, gsd, [this](cv::Point2d m) { return hesapla(m); });
}

bool KareKonumlayici::depo_ac(const std::string& yol) {
  depo_ = OzellikDeposu::ac(yol, harita_, parca_m, gsd);
  depo_sirasi_.clear();
  if (!depo_) return false;
  for (size_t i = 0; i < harita_.merkezler.size(); ++i) depo_sirasi_[anahtar(harita_.merkezler[i])] = i;
  return true;
}

const KareKonumlayici::Kayit& KareKonumlayici::harita_ozelligi(cv::Point2d merkez) {
  const Anahtar a = anahtar(merkez);
  auto it = onbellek_.find(a);
  if (it != onbellek_.end()) {
    sira_.splice(sira_.end(), sira_, it->second);
    return it->second->second;
  }

  const auto yer = depo_sirasi_.find(a);
  sira_.emplace_back(a, yer != depo_sirasi_.end() ? depo_->oku_sira(yer->second) : hesapla(merkez));
  auto son = std::prev(sira_.end());
  onbellek_[a] = son;
  if (sira_.size() > kOnbellekKapasite) {
    onbellek_.erase(sira_.front().first);
    sira_.pop_front();
  }
  return son->second;
}

KonumlamaSonucu KareKonumlayici::konumla(const cv::Mat& kare_rgb, const Olcum& olcum,
                                         std::optional<cv::Point2d> artim) {
  const auto bas = std::chrono::steady_clock::now();

  cv::Matx33d h_mat;
  cv::Mat kuzey_parca =
      kuzeye_cevir(kare_rgb, kamera_, olcum.yaw, olcum.pitch, olcum.roll, olcum.h, gsd, kKareKenarM, h_mat);
  const cv::Matx33d h_ters = h_mat.inv();

  cv::Mat tanim_parca = tanim_parcasi(kare_rgb, kuzey_parca, kamera_, harita_, olcum, gsd, kKareKenarM);
  KonumlamaSonucu cikti;
  std::vector<AdayMerkez> aday_listesi;
  if (harita_.yerlesimli()) {
    const cv::Mat genis = genis_.ekle(tanim_parca, artim);
    cikti.skor = modeller_.skorla(harita_, modeller_.hucrele(genis), hucre_maskesi(genis), olcum.on_konum, yaricap_m);
    for (const Tepe& t : yasla(tepeler(*cikti.skor, olcum.on_konum, yaricap_m, k), harita_.merkezler)) {
      aday_listesi.push_back({t.yer, t.skor});
    }
  } else {
    aday_listesi = ara(harita_, modeller_.tanimla(tanim_parca), olcum.on_konum, yaricap_m, k);
  }

  const Ozellik oz_kare = modeller_.ozellik(kuzey_parca);
  auto onceki = bas;
  const auto gecen = [&onceki] {  // son cagridan bu yana, ms
    const auto simdi = std::chrono::steady_clock::now();
    const double ms = std::chrono::duration<double, std::milli>(simdi - onceki).count();
    onceki = simdi;
    return ms;
  };
  cikti.kare_ms = gecen();
  std::vector<Aday>& sonuclar = cikti.adaylar;
  sonuclar.reserve(aday_listesi.size());

  KonumAyari ayar;
  ayar.esik_m = esik_m;
  ayar.en_az_ic = en_az_ic;

  const double genislik = static_cast<double>(kamera_.genislik);
  const double yukseklik = static_cast<double>(kamera_.yukseklik);

  for (const auto& aday_m : aday_listesi) {
    const Kayit& kayit = harita_ozelligi(aday_m.merkez);
    cikti.harita_ms += gecen();
    const Eslesme es = modeller_.esle(oz_kare, kayit.oz);
    cikti.esleme_ms += gecen();
    if (es.a.empty()) {
      sonuclar.push_back(Aday{aday_m.merkez, aday_m.skor, 0, std::nullopt});
      continue;
    }

    std::vector<cv::Point2d> uv_kare;
    std::vector<cv::Point2d> en_harita;
    uv_kare.reserve(es.a.size());
    en_harita.reserve(es.a.size());

    for (size_t i = 0; i < es.a.size(); ++i) {
      const double u = es.a[i].x;
      const double v = es.a[i].y;
      const double w = h_ters(2, 0) * u + h_ters(2, 1) * v + h_ters(2, 2);
      if (std::abs(w) <= 1e-9) {
        continue;
      }
      const double uk = (h_ters(0, 0) * u + h_ters(0, 1) * v + h_ters(0, 2)) / w;
      const double vk = (h_ters(1, 0) * u + h_ters(1, 1) * v + h_ters(1, 2)) / w;
      if (uk >= 0.0 && uk < genislik && vk >= 0.0 && vk < yukseklik) {
        uv_kare.emplace_back(uk, vk);
        en_harita.emplace_back(kayit.x0 + (es.b[i].x + 0.5) * gsd, kayit.y0 - (es.b[i].y + 0.5) * gsd);
      }
    }

    if (uv_kare.empty()) {
      sonuclar.push_back(Aday{aday_m.merkez, aday_m.skor, 0, std::nullopt});
      continue;
    }

    auto konum = konum_coz(kamera_, uv_kare, en_harita, olcum.pitch, olcum.roll, olcum.h, olcum.yaw, ayar);
    sonuclar.push_back(Aday{aday_m.merkez, aday_m.skor, static_cast<int>(uv_kare.size()), std::move(konum)});
    cikti.cozum_ms += gecen();
  }

  cikti.sure_ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - bas).count();
  return cikti;
}

}  // namespace yitik
