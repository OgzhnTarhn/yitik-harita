# Yitik Harita (Lost Map)

When GPS is lost, a drone can find its position by looking at a satellite map. This project measures what happens when the map is out of date, and makes the system say so when it is wrong.

![Flight replay screen: position error bound and the camera frame beside the same place on the map on the left, flight path on the satellite map on the right](docs/gorsel/kayit.png)

Imagery: OpenAerialMap (CC BY 4.0) and Maxar Open Data (CC BY-NC 4.0). Canoas, Brazil. [Türkçe](README.md)

| | |
|---|---|
| **65.0%<!--=faz8_turkiye.json#tek_kare/eski/tum/basari/deger*100-->** | Frames cut from drone mosaics of Türkiye (2023 earthquake, 4 sites) and located with a map from before the earthquake; it trusted a wrong place once in 377<!--=faz8_turkiye.json#tek_kare/eski/tum/kare--> frames. This data was measured once, at the very end |
| **100%<!--=faz6_kapali.json#haritalar/eski/vardi/deger*100-->** | Simulated flights that reached their goal with an old map (30<!--=faz6_kapali.json#haritalar/eski/ucus--> flights, 200-1200 m). On the same routes without a map: 67.5%<!--=faz6_kapali.json#haritalar/odometri/vardi/deger*100--> |
| **94.6%<!--=faz24_donus.json#olcum/temiz/iz/evde*100-->** | Real drone frames replayed on a computer: returns that reached home with neither map nor GPS (45<!--=faz24_donus.json#olcum/temiz/donus--> returns, median 916<!--=faz24_donus.json#olcum/temiz/yol_ortanca_m--> m) |

"Located" means the position is at most 25 m from the true one. The targets were written before measuring; the ones that were missed are in the table below too.

## What is real and what is simulated

| | |
|---|---|
| **Real** | Satellite maps, drone mosaics made after disasters; frames from one aircraft flight and nine drone flights, from existing datasets |
| **Simulated** | The camera in the main results (frames were cut from mosaics), compass and height errors, the flights the system steered itself |
| **Not done** | A flight of our own, a field trial, a measurement on an embedded device |

## What was found

- **The harm done by an old map varies a lot between sites.** At one site in Jamaica, single frames located fell from 78.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-bn40*100--> to 8.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-bn40*100-->; in Florida there was almost no difference.
- **In a separate experiment the loss came from the disaster, not from the age of the map.** Heavily damaged places were chosen on purpose; the disaster's share was seen at three of four sites (12.2<!--=faz14_afet_yas.json#afet_ortalama*100--> points on average), a share of 2-4 years of ageing in none of four cities.
- **As the map changes, the system goes quiet.** On single frames, those it trusts but gets wrong are below 1% of all frames.
- **A repaired map located more frames on the second simulated flight.** Success rose from 62.6%<!--=faz5_onarim.json#onarim/eski/basari/deger*100--> to 83.0%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari/deger*100-->. Places where nothing had changed gained more, so it could not be shown that this comes from repairing change.
- **Flights held together across 1 km without a map.** In simulated 3 km flights the end of the route was right at 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus--> development sites and 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus--> new ones. At one of the new sites (Haiti), though, even a 500 m gap broke the flight.
- **The flight filter cannot recover by itself from a wrong place.** Both simulated attempts made the vehicle stop when it should not have, so the feature stays off.

All tables, intervals and per-site results: **[detailed results](docs/rapor/results.en.md)**.

## Targets

All were written before measuring ([decision records](docs/adr), in Turkish).

| Topic | Target | Result | |
|---|---|---|---|
| Aligning map and mosaic | A shift added on purpose must be recovered on at least 90% of maps | 93.1%<!--=faz2_hizalama_ortak.json#kapi/gecen_oran*100--> with the second method; 84.5%<!--=faz2_hizalama_ortak.json#kapi/gecen_ve_yarilari_uyusan_oran*100--> when two independent halves must also agree. The first method missed it with 84.6%<!--=faz2_referans.json#kapi/dort_kaymada_da_gecen_oran_olculebilen*100--> | Met |
| Matching | At unchanged sites, at least 70% of frames within 25 m with the best matcher | 73.5%<!--=faz3_tek_kare.json#kapi/basari_25/deger*100--> with RoMa; 55.9%<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100--> with the faster ALIKED that the system uses | Met |
| Error bound | The true position error may exceed the bound the system gives on at most 20% of frames (40% at the worst site); at least 50% of frames answered at sites without a disaster | 14.6%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/25/asim*100-->, worst site 38.6%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/25/en_kotu_asim*100-->, answers 52.4%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/kontrol/25/kullanilabilirlik*100--> | Met |
| Repair | Success must rise, false trust may rise by at most 2 points, at most 5% of frames made worse | Success rose by 20.4<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari_artisi/deger*100--> points, 1.2%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/zarar/deger*100--> of frames made worse | Met |
| Engine speed (GPU) | 95% of frames in at most 500 ms | 366<!--=faz6_motor_2.json#sekiz/sure_p95_ms--> ms (missed at first with 829<!--=faz6_motor.json#ekran-karti/sure_p95_ms--> ms) | Met |
| Engine memory (GPU) | At most 2 GB | 2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB (limit 2048 MB) | Met |
| Does the engine match Python | Median difference at most 50 cm; above 2 m on at most 5% of frames | Against Python with the same settings, median 0.02<!--=faz6_motor_2.json#sekiz/medyan_fark_m--> m; 3.1%<!--=faz6_motor_2.json#sekiz/fark_2m_ustu_orani*100--> of frames above 2 m (missed at first with 7.1%<!--=faz6_motor.json#ekran-karti/fark_2m_ustu_orani*100-->) | Met |
| Motion errors the filter does not know | Success may drop by at most 10 points, sure but wrong on at most 5% of frames | Worst change -8.1<!--=faz13_hareket_2.json#filtre/G4/roller/kontrol/basari_farki/deger*100--> points, sure but wrong 4.6%<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100--> (three of four conditions missed at first) | Met |
| GPS warning | Warning before a 25 m shift in at least 90%, false alarm on at most 5% of clean flights | Warning 97.6%<!--=faz15_uyari.json#gps/ortalama/etkinken*100-->, false alarm 2.5%<!--=faz15_uyari.json#gps/yanlis_alarm/deger*100--> | Met |
| Long flight, 1 km without a map | At least 80% of 3 km flights end within 25 m | 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus--> flights at development sites, 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus--> in new areas | Met |
| Return by image | At least 90% of returns within 25 m of home, 80% when images are interrupted | 94.6%<!--=faz24_donus.json#olcum/temiz/iz/evde*100--> and 94.6%<!--=faz24_donus.json#olcum/kesinti/iz/evde*100--> on real drone frames | Met |
| Drift when flying on images only | Median drift after about 800 m at most 3% of the path | 2.6%<!--=faz13_hareket.json#benzetim/tam/ortanca*100--> in simulation, 4.7%<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100--> on real frames | **Missed** |
| Filter recovering by itself | At least 29 of 30 flights reach the goal | Both attempts made the vehicle stop when it should not have; the feature stays off | **Missed** |
| Layout search | Single-frame success at unseen places up by at least 5 points | 86.5<!--=faz17_yerlesim.json#tek_kare/yeni/basari/deger*100-->% instead of 82.4<!--=faz17_yerlesim.json#tek_kare/bugunku/basari/deger*100-->%, up 4.1<!--=faz17_yerlesim.json#tek_kare/fark/basari/deger*100--> points; the search was not changed | **Missed** |
| "The map does not hold here" warning | At least 80% of paths without a map caught | 45.0%<!--=faz18_uzun_ucus.json#yeni/uyari/yakalama/oran/deger*100--> in new areas; the warning was not added | **Missed** |
| GPS warning, on 60 recordings of the C++ engine | Same limit: false alarm on at most 5% | 6.3%<!--=faz15_uyari.json#gps_motor/yanlis_alarm/deger*100-->; the criterion was set on the 152-flight set, and the warning stayed on screen | **Missed** |

## Demo

You need Docker.

```sh
docker compose up --build
```

Then open <http://127.0.0.1:8080>. The first build downloads the models from their source and converts them to ONNX. The sample area is
Canoas, Brazil (2024 flood) and the interface is in Turkish. You can do three things in the demo: follow a flight and see how reliable the position is, see why the system is unsure,
and review where the map changed and approve the repair.

The three recorded flights open on any computer. **A live flight needs an NVIDIA GPU**; on the CPU one frame takes about 40 seconds:

```sh
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

The first start computes the map features, which takes 1-2 minutes and about 500 MB. Later starts reuse the stored file.

## Your own area

Two GeoTIFF images of the same place are enough: an old satellite map (pixels up to 1 m) and a new drone mosaic (up to 0.3 m).

```sh
uv sync --group model
uv run python scripts/bolge_ekle.py map.tif mosaic.tif my-package --ad "Area name" --harita-tarihi 2024-05-01 --mozaik-tarihi 2024-06-10
PAKET=./my-package docker compose up --build
```

In PowerShell the last line is `$env:PAKET="./my-package"; docker compose up --build`.

The command aligns the two images, looks for the drone frames in the map and finds the changed areas. If the alignment is not reliable, the images
do not show the same place or the map is cloudy, it writes no package and says why. A new package has no recorded flight; watching a flight needs an NVIDIA GPU.

It was tried on 8<!--=faz23_yeni_bolge.json#bolge--> areas that were never used before: 5<!--=faz23_yeni_bolge.json#acilan--> opened and in 3<!--=faz23_yeni_bolge.json#anlasilir_durma--> the command stopped and said why (one was too small, in two the map did not
cover the mosaic). The longest took 9<!--=faz23_yeni_bolge.json#en_uzun_dk--> minutes. Opening does not mean the map is good: in the area in Haiti only 8<!--=faz23_yeni_bolge.json#bolgeler/3/guvenilir--> of 338<!--=faz23_yeni_bolge.json#bolgeler/3/kare--> frames
were found reliably. Such a package shows a warning on the screen ([ADR 0019](docs/adr/0019-tek-komutla-yeni-bolge.md), in Turkish).

## How it works

1. The frame is rotated to north using the compass and scaled to the map using the barometer.
2. DINOv2 finds the five most similar map tiles, and ALIKED + LightGlue matches points in each of them.
3. Because the tilt is known, the position has four unknowns (east, north, height, heading). Two-point RANSAC solves it.
4. Every answer gets an error bound in metres. For a single frame and for repair, an answer is not accepted if its bound is above 25 m.
5. A particle filter combines the motion estimate with the map measurements and gives less weight to measurements with a wide bound.
6. After the flight, frames that pass three checks are written to the map as patches. The old map is kept, and a patch can be undone.

The research code is in Python, the flight engine in C++ (ONNX Runtime, OpenCV), and the interface in Next.js. CI compares the C++
engine with golden data produced by Python.

| Folder | Contents |
|---|---|
| `src/yitik/` | Geometry, matching, filter, confidence, repair |
| `scripts/` | Data preparation and experiments |
| `motor/` | C++ engine and its tests |
| `arayuz/` | Operator interface |
| `results/` | Source of every reported number |
| `docs/adr/` | Acceptance criteria written before measuring (Turkish) |
| `docs/ogrenme/` | Plain explanations of the maths (Turkish) |

## Development

```sh
uv sync                     # tests and demo
uv sync --group model       # experiments and model export
uv run pytest -q
docker build --target gelistirme -t yitik-motor-dev motor
cd arayuz && npm ci && npm test
```

## Limits

- **No real flight was made.** Frames in the main results were cut from drone mosaics; there is no vibration, motion blur or real lens error. The trials with real frames are small and use
  existing data.
- **A rough starting point is assumed.** The system searches around a guess at most 200 m from the true place, not everywhere; compass, height and tilt are noisy but assumed available.
- **Few disaster sites.** The old/new map comparison rests on five sites and repair on two. Some of the most changed maps could not enter the main tables, so results are optimistic in that respect.
- **The error bound is not a guarantee.** It can be exceeded more often at a new site.
- **No real fog, smoke or night imagery.**

Full list at the [end of the detailed results](docs/rapor/results.en.md#limits).

## Data and licences

Raw data is not in the repository.

- [OpenAerialMap](https://openaerialmap.org): drone mosaics. Mostly CC BY 4.0; list of regions [here](docs/arastirma/05-veri-kontrolu.md).
- [Maxar Open Data](https://registry.opendata.aws/maxar-open-data/): satellite images before and after disasters. CC BY-NC 4.0.
- [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/): only for the question about terrain slope. © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA.
- [VPAIR sample package](https://zenodo.org/records/6473989) (Schleiss, Rouatbi, Cremers): real aircraft frames and their positions. CC BY 4.0. The frames are not in this repository.
- [RescueNet](https://springernature.figshare.com/collections/6647354) (Rahnemoonfar et al. 2023): real drone frames after the hurricane. CC0. The frames are not in this repository.

Because of the Maxar images, the results are for non-commercial use. The demo package (`demo/paket`) contains Maxar imagery, so it is shared under CC BY-NC 4.0 as well.

Models: ALIKED (BSD-3), LightGlue (Apache-2.0), DINOv2 (Apache-2.0), LoFTR (Apache-2.0), RoMa (MIT).

## Related work

- [GeoAnchor / Knowing When You Do Not Know](https://arxiv.org/abs/2612.00042): positioning with DINOv2, LoFTR and a particle filter.
  The overall pipeline here is close to it; its code was not used.
- [Localization Is Sufficient for GPS-Denied Aerial Navigation](https://arxiv.org/abs/2611.37888): reaching a goal using satellite
  images from before and after a disaster.
- [OrthoSLAM](https://arxiv.org/abs/2612.04261): positioning in real flights with orthophotos from different years.
- [CRASAR-U-DROIDs](https://arxiv.org/abs/2407.17673): dataset of drone images from disasters.

Full list (Turkish): [docs/arastirma/01-yakin-calismalar.md](docs/arastirma/01-yakin-calismalar.md).
