#pragma once
// Komut satiri ve sunucunun ortak JSON ciktisi
#include <cmath>
#include <vector>

#include <nlohmann/json.hpp>

#include "yitik/guven.hpp"

namespace yitik {

inline nlohmann::json adaylar_json(const std::vector<Aday>& adaylar) {
  auto dizi = nlohmann::json::array();
  for (const auto& a : adaylar) {
    nlohmann::json konum = nullptr;
    if (a.konum) {
      const auto& k = *a.konum;
      konum = {{"e", k.e},          {"n", k.n},           {"h", k.h},       {"yaw", k.yaw},
               {"ic", k.ic_sayisi}, {"ic_orani", k.ic_orani}, {"rms", k.rms_m}, {"yayilim", k.yayilim}};
    }
    dizi.push_back({{"e", a.merkez.x}, {"n", a.merkez.y}, {"skor", a.skor}, {"eslesme", a.eslesme}, {"konum", konum}});
  }
  return dizi;
}

// {"konum", "p", "pl_m" (sinir verilemiyorsa null), "sure_ms", "adaylar"}
inline nlohmann::json olcum_json(const Karar& karar, const std::vector<Aday>& adaylar, double sure_ms) {
  nlohmann::json konum = nullptr;
  if (karar.konum_var)
    konum = {{"e", karar.konum.e}, {"n", karar.konum.n}, {"h", karar.konum.h}, {"yaw", karar.konum.yaw}};
  return {{"konum", konum},
          {"p", karar.p},
          {"pl_m", std::isfinite(karar.pl_m) ? nlohmann::json(karar.pl_m) : nlohmann::json(nullptr)},
          {"sure_ms", sure_ms},
          {"adaylar", adaylar_json(adaylar)}};
}

}  // namespace yitik
