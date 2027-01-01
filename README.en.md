# Yitik Harita (Lost Map)

When GPS is lost, a drone can find its position by looking at a satellite map. But what if the map no longer shows the real ground?

This project measures three things: how much positioning degrades with an old map after a disaster, whether the system knows when it is
wrong, and whether a map repaired with images from a first flight helps a second one.

> **No real flight was made.** Frames were cut with a simulated camera from orthomosaics built from real drone flights; only the
> real frames in sections 6 and 7 come from an aircraft, and those in section 9 from a drone, through existing datasets. The closed-loop
> flight is a computer simulation. The system was not tested in the field or measured on an embedded device.

[Türkçe](README.md)

![Flight replay screen: position error bound and the camera frame beside the same place on the map on the left, flight path on the satellite map on the right](docs/gorsel/kayit.png)

Imagery: OpenAerialMap (CC BY 4.0) and Maxar Open Data (CC BY-NC 4.0). Canoas, Brazil. The interface is in Turkish.

## Results

The development data covers 19 sites in 7 countries, at least 1 km apart. Each experiment used the sites that fit it, and the number is
given. Rates are averages over sites; square brackets are 95% intervals (rough ones, with this few sites).

In short:

- The harm done by an old map varies a lot between sites. At one site in Jamaica, single frames located fell from 78.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-bn40*100--> to 8.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-bn40*100-->;
  in Florida there was almost no difference, and in Brazil the old map did better. Averaged over five sites, frames within 25 m along a flight were 77.0%<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/eski/deger*100--> with the old map and
  97.8%<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/guncel/deger*100--> with the later one; with five sites this gap is not certain.
- In a separate experiment at other places, with satellite images of chosen dates, the loss came from the disaster, not from the age of the map: the disaster's share was seen at three of four sites (12.2<!--=faz14_afet_yas.json#afet_ortalama*100--> points on average), a share of 2-4 years of ageing in none of four cities.
- As the map changes the system goes quiet. On single frames, those it trusts but gets wrong are below 1% of all frames. In the flight
  filter it is 3.7%<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_guvenli/emin_ama_yanlis/deger*100-->, even at sites without a disaster.
- A repaired map helps on single frames of the second flight (62.6%<!--=faz5_onarim.json#onarim/eski/basari/deger*100--> → 83.0%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari/deger*100-->), but this could not be shown to come from repairing change.
- Of 199<!--=faz12_vpair.json#kareler/kare--> frames taken from a real aircraft, 95.5%<!--=faz12_vpair.json#kareler/basari/deger*100--> were located within 25 m on an up-to-date map, with no setting changed. Real frames were not tried
  with an old map.
- With motion measured from images and errors the filter does not know about, the first run missed the target; after one round of fixing it was met on new flights. With a motion source that
  cannot measure wind, frames within 25 m at unchanged sites fall from 94.8%<!--=faz13_hareket_2.json#filtre/taban/roller/kontrol/basari/deger*100--> to 43.5%<!--=faz13_hareket_2.json#filtre/E2/roller/kontrol/basari/deger*100--> (section 7).
- Four targets set beforehand were missed at first: the map alignment check, engine speed, engine agreement with Python, and the filter coping with unknown motion errors. After the methods were
  fixed and measured again, all four were met; the first numbers are kept on this page. The matching target (70%) was met only by the slow RoMa matcher;
  ALIKED, which the system uses, stayed at 55.9%<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100-->.
- Two targets were never met. The flight filter cannot recover by itself from a wrong place: both attempts made the vehicle stop when it should not have, so the feature stays off
  ([ADR 0012](docs/adr/0012-filtre-kurtarma.md), in Turkish). On real frames, flying on motion alone drifts by 4.7%<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100--> of the path; the target was at most 3%.

### 1. How much does an old map hurt?

Same frames, matched against the satellite map from before and after the disaster (9 areas, 5 sites):

| Frames located within 25 m | Old map | New map |
|---|---|---|
| Single frame | 58.9%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/basari_25/deger*100--> | 84.5%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/basari_25/deger*100--> |
| Along a flight (particle filter) | 77.0%<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/eski/deger*100--> | 97.8%<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/guncel/deger*100--> |

The average hides five very different sites. Single frames, site by site:

| Site | Old map from | New map from | With the old map | With the new map |
|---|---|---|---|---|
| 14 km north of Crawford, Jamaica | October 2022 | November 2025 | 8.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-bn40*100--> | 78.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-bn40*100--> |
| Montego Bay, Jamaica | October 2022 | November 2025 | 53.3%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-mobay*100--> | 91.7%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-mobay*100--> |
| Crawford, Jamaica | October 2022 | November 2025 | 61.7%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/jm-crawford*100--> | 95.0%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/jm-crawford*100--> |
| Fort Myers, Florida | January 2022 | October 2022 | 81.5%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/fl-fortmyers*100--> | 82.7%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/fl-fortmyers*100--> |
| Canoas, Brazil | February 2024 | May 2024 | 89.4%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/eski/grup_basari_25/br-canoas*100--> | 75.0%<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/guncel/grup_basari_25/br-canoas*100--> |

The single-frame gap averages 26<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/basari_25_farki_guncel_eksi_eski/deger*100--> points, with a 95% interval of 1<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/basari_25_farki_guncel_eksi_eski/alt*100--> to 50<!--=faz3_tek_kare.json#olgusal_karsit/temiz/aliked-lightglue/basari_25_farki_guncel_eksi_eski/ust*100--> points. Most of the harm is in Jamaica, where the old map was taken
three years before the hurricane, so the age of the map and the effect of the disaster cannot be told apart there; a separate experiment below does it. In Canoas the "new" map was taken
during the flood, on 7 May, and shows the streets under water, while the flights took place on 25-26 May, after most of the water had gone. That is a likely
reason why the old map did better there.

**Is the loss caused by the disaster or by the age of the map? By the disaster.** To be able to choose the dates, the frames in this experiment were also cut from satellite
images, so the rates cannot be compared with those above. For each event, a visibly damaged neighbourhood was compared with an intact one a few kilometres away:

| Event (earlier map taken 3 days to 8 months before) | Damaged area, later map | Damaged area, earlier map | Share of the disaster (points) |
|---|---|---|---|
| Altadena, USA: fire | 98.8%<!--=faz14_afet_yas.json#afet/altadena/hasarli/yakin*100--> | 82.5%<!--=faz14_afet_yas.json#afet/altadena/hasarli/once*100--> | 23.8<!--=faz14_afet_yas.json#afet/altadena/etki/deger*100--> [12.6<!--=faz14_afet_yas.json#afet/altadena/etki/alt*100-->, 35.7<!--=faz14_afet_yas.json#afet/altadena/etki/ust*100-->] |
| Fort Myers Beach, USA: hurricane | 76.2%<!--=faz14_afet_yas.json#afet/fort-myers-beach/hasarli/yakin*100--> | 57.5%<!--=faz14_afet_yas.json#afet/fort-myers-beach/hasarli/once*100--> | 11.2<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/deger*100--> [1.4<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/alt*100-->, 21.1<!--=faz14_afet_yas.json#afet/fort-myers-beach/etki/ust*100-->] |
| Porto Alegre, Brazil: flooding | 92.5%<!--=faz14_afet_yas.json#afet/porto-alegre/hasarli/yakin*100--> | 86.2%<!--=faz14_afet_yas.json#afet/porto-alegre/hasarli/once*100--> | 11.2<!--=faz14_afet_yas.json#afet/porto-alegre/etki/deger*100--> [2.0<!--=faz14_afet_yas.json#afet/porto-alegre/etki/alt*100-->, 21.3<!--=faz14_afet_yas.json#afet/porto-alegre/etki/ust*100-->] |
| Paiporta, Spain: flood | 98.8%<!--=faz14_afet_yas.json#afet/paiporta/hasarli/yakin*100--> | 95.0%<!--=faz14_afet_yas.json#afet/paiporta/hasarli/once*100--> | 2.5<!--=faz14_afet_yas.json#afet/paiporta/etki/deger*100--> [-3.8<!--=faz14_afet_yas.json#afet/paiporta/etki/alt*100-->, 8.8<!--=faz14_afet_yas.json#afet/paiporta/etki/ust*100-->] |

The disaster's share was seen at three of four sites (threshold 10 points); two of them pass only narrowly. In four cities without a disaster, a map 1.9 to 4.2 years away was as good
as one a few weeks away: the difference averages -1.2<!--=faz14_afet_yas.json#yas_ortalama*100--> points and no city lost 10 points. What matters is change visible from above: in the Mandalay earthquake buildings collapsed, but
the pattern of roofs and roads remained and no loss was seen. Heavily damaged areas were picked on purpose, so this does not describe an average disaster ([ADR 0017](docs/adr/0017-afet-mi-yas-mi.md)).

The gap along a flight averages 21<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/fark_guncel_eksi_eski/deger*100--> points, with an interval of -1<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/fark_guncel_eksi_eski/alt*100--> to 44<!--=faz3_ucus.json#degismis_eslenik/filtre_guvenli/fark_guncel_eksi_eski/ust*100--> points: large, but not certain with five sites. These flights start with about
110 m of position uncertainty; at disaster sites, the motion estimate alone kept 0.0%<!--=faz3_ucus.json#sonuclar/degismis/eski/yalniz_odometri/basari_25/deger*100--> of frames within 25 m.
Flights are 800 m long and the first 200 m, where the filter is still finding the position, are left out; with them included, success with the old map at all eight disaster sites
would be 78.5%<!--=faz3_ucus.json#ilk_adimlar_dahil/degismis/eski/filtre_guvenli/basari_25/deger*100--> instead of 83.3%<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_guvenli/basari_25/deger*100-->.
**These flights are easier than real ones.** The filter assumes the same scale error (2%) and heading drift (0.5° per step) as the model that generates
the motion noise. In a real flight the noise is not known in advance, so success could be lower; section 7 measures unknown noise.

### 2. Does the system know when it is wrong?

An answer is accepted only if its error bound is below 25 m. How much of the map still matches the ground?

| Matching part | Frames accepted | Trusted but wrong (of all frames) | Trusted but wrong (of accepted frames) | Sites / frames |
|---|---|---|---|---|
| Above 60% | 78.3%<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/kabul/deger*100--> | 0.25%<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/yanlis_guven/deger*100--> | 0.29%<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/kosullu_yanlis_guven/deger*100--> | 11<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/grup--> / 1312<!--=faz3_degisim.json#uyuma_gore/0.60-1.00/kare--> |
| 25-60% | 64.0%<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/kabul/deger*100--> | 0.68%<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/yanlis_guven/deger*100--> | 1.30%<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/kosullu_yanlis_guven/deger*100--> | 11<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/grup--> / 1080<!--=faz3_degisim.json#uyuma_gore/0.25-0.60/kare--> |
| Below 25% | 37.2%<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/kabul/deger*100--> | 0.50%<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/yanlis_guven/deger*100--> | 1.90%<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/kosullu_yanlis_guven/deger*100--> | 5<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/grup--> / 360<!--=faz3_degisim.json#uyuma_gore/0.00-0.25/kare--> |

As the map ages the system accepts fewer answers. Wrong answers it trusts stay below 1% of all frames, but their share among accepted
answers grows. The method was chosen on these same sites, so this is somewhat optimistic.
**In flight, the filter that weighs answers by confidence was not better than the plain filter.** With the old map, frames within 25 m were 92.8%<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_guvenli/basari_25/deger*100--> at sites without a disaster
(plain filter 92.7%<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_saf/basari_25/deger*100-->) and 83.3%<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_guvenli/basari_25/deger*100--> at disaster sites (plain 79.9%<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_saf/basari_25/deger*100-->); the intervals overlap. It was sure of a wrong
position in 3.7%<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_guvenli/emin_ama_yanlis/deger*100--> of frames at sites without a disaster (plain 0.6%<!--=faz3_ucus.json#sonuclar/kontrol/eski/filtre_saf/emin_ama_yanlis/deger*100-->) and 1.8%<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_guvenli/emin_ama_yanlis/deger*100--> at disaster sites (plain 2.1%<!--=faz3_ucus.json#sonuclar/degismis/eski/filtre_saf/emin_ama_yanlis/deger*100-->); these intervals overlap too. It can only partly say why it is unsure:
it cannot separate "the map changed" from "matched the wrong place" (AUC 0.54<!--=faz4_neden.json#degisim_ayrimi_auc/deger-->, a coin toss is 0.50). The interface shows them as one
reason.

### 3. Does a repaired map help the second flight?

Two flights on different dates, 6 pairs, 4 sites (four of ten candidates were dropped for too little overlap). The first flight repairs the map, the second is measured on it.

| | Not repaired | Repaired, three gates |
|---|---|---|
| Frames located within 25 m | 62.6%<!--=faz5_onarim.json#onarim/eski/basari/deger*100--> | 83.0%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari/deger*100--> |
| Trusted but wrong | 1.3%<!--=faz5_onarim.json#onarim/eski/yanlis/deger*100--> | 1.2%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/yanlis/deger*100--> |
| Frames accepted | 59.2%<!--=faz5_onarim.json#onarim/eski/kabul/deger*100--> | 83.9%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/kabul/deger*100--> |
| Wrong among accepted | 3.4%<!--=faz5_onarim.json#onarim/eski/kosullu_yanlis/deger*100--> | 2.0%<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/kosullu_yanlis/deger*100--> |

Pair by pair, frames located within 25 m:

| Pair | Not repaired | Repaired |
|---|---|---|
| Asheville (disaster) | 38.3%<!--=faz5_onarim.json#onarim/ciftler/asheville/eski/basari*100--> | 51.7%<!--=faz5_onarim.json#onarim/ciftler/asheville/politikalar/uc_kapi/basari*100--> |
| Canoas 1 (disaster) | 89.7%<!--=faz5_onarim.json#onarim/ciftler/canoas-25-28/eski/basari*100--> | 100.0%<!--=faz5_onarim.json#onarim/ciftler/canoas-25-28/politikalar/uc_kapi/basari*100--> |
| Canoas 2 (disaster) | 86.7%<!--=faz5_onarim.json#onarim/ciftler/canoas-dogu-28/eski/basari*100--> | 98.3%<!--=faz5_onarim.json#onarim/ciftler/canoas-dogu-28/politikalar/uc_kapi/basari*100--> |
| Dandora (control) | 61.7%<!--=faz5_onarim.json#onarim/ciftler/dandora/eski/basari*100--> | 93.3%<!--=faz5_onarim.json#onarim/ciftler/dandora/politikalar/uc_kapi/basari*100--> |
| Ruai 1 (control) | 100.0%<!--=faz5_onarim.json#onarim/ciftler/ruai-ward-chokka/eski/basari*100--> | 100.0%<!--=faz5_onarim.json#onarim/ciftler/ruai-ward-chokka/politikalar/uc_kapi/basari*100--> |
| Ruai 2 (control) | 26.7%<!--=faz5_onarim.json#onarim/ciftler/ruai-yeni-dandora3/eski/basari*100--> | 76.7%<!--=faz5_onarim.json#onarim/ciftler/ruai-yeni-dandora3/politikalar/uc_kapi/basari*100--> |

**The gain may not come from repairing change.** Control sites where nothing changed gained 0.29<!--=faz5_onarim.json#onarim/role_gore/kontrol/uc_kapi/basari_artisi/deger-->, disaster sites 0.12<!--=faz5_onarim.json#onarim/role_gore/degismis/uc_kapi/basari_artisi/deger-->. The patch is the
same kind of drone imagery, so matching gets easier anyway.

A flight with a wrong position can poison the map. The table gives the share of frames that were not wrongly accepted before the repair but
were afterwards. The position errors are synthetic and 30 frames per pair were measured; 0.0% does not mean "never". The gates also cost
something: with no errors, success rises by 0.27<!--=faz5_onarim.json#onarim/politikalar/yalniz_sinir/basari_artisi/deger--> with the error bound alone and by 0.20<!--=faz5_onarim.json#onarim/politikalar/uc_kapi/basari_artisi/deger--> with three gates.

| Wrong position | Error bound only | Three gates |
|---|---|---|
| 20% of frames in a row, 25 m | 20.8%<!--=faz5_onarim.json#zehir/9/yalniz_sinir/zarar/deger*100--> | 0.0%<!--=faz5_onarim.json#zehir/9/uc_kapi/zarar/deger*100--> |
| Whole flight, 25 m | 43.1%<!--=faz5_onarim.json#zehir/12/yalniz_sinir/zarar/deger*100--> | 6.7%<!--=faz5_onarim.json#zehir/12/uc_kapi/zarar/deger*100--> |
| Whole flight, 50 m | 88.3%<!--=faz5_onarim.json#zehir/13/yalniz_sinir/zarar/deger*100--> | 28.4%<!--=faz5_onarim.json#zehir/13/uc_kapi/zarar/deger*100--> |

### 4. Does it hold over a whole flight?

In our own simulation the C++ engine steered the flight: it sees only its own estimate, not the wind or the drift. 6 pairs, 4 sites,
30<!--=faz6_kapali.json#haritalar/eski/ucus--> flights per setting, 200-1200 m. "Arrived" means the system thought it had arrived and really was within 25 m of the goal.

| | Arrived | Thought so, but had not | Distance from route (median) |
|---|---|---|---|
| Motion estimate only | 67.5%<!--=faz6_kapali.json#haritalar/odometri/vardi/deger*100--> | 25.0%<!--=faz6_kapali.json#haritalar/odometri/yanlis_vardi/deger*100--> | 6.3<!--=faz6_kapali.json#haritalar/odometri/yol_uzakligi_m/deger--> m |
| Old map | 100%<!--=faz6_kapali.json#haritalar/eski/vardi/deger*100--> | 0%<!--=faz6_kapali.json#haritalar/eski/yanlis_vardi/deger*100--> | 3.2<!--=faz6_kapali.json#haritalar/eski/yol_uzakligi_m/deger--> m |
| Repaired map | 100%<!--=faz6_kapali.json#haritalar/onarilmis/vardi/deger*100--> | 0%<!--=faz6_kapali.json#haritalar/onarilmis/yanlis_vardi/deger*100--> | 3.0<!--=faz6_kapali.json#haritalar/onarilmis/yol_uzakligi_m/deger--> m |

Flights start from an almost known point and are only about 200 m long at Asheville, which is why motion estimate alone looks better here than
in section 1. Asheville is also the only disaster site where the old map is weak, so no long and hard disaster flight was
tested. The vehicle is simulated as a point mass and routes stay inside the first flight's area. 0% false arrivals in 30 flights does
not mean "never".

**Repair made no difference here.** A few correct frames are enough over a whole flight, so the old map also completed every flight.

The C++ engine was measured twice on the laptop GPU. Time is the value that 95% of frames stay under (p95).

| | Target | First run (4 sites, 160<!--=faz6_motor.json#ekran-karti/kare--> frames) | Second run (8 sites, 320<!--=faz6_motor_2.json#sekiz/kare--> frames) | Only the 4 new sites of the second run |
|---|---|---|---|---|
| Time per frame | at most 500 ms | 829<!--=faz6_motor.json#ekran-karti/sure_p95_ms--> ms, missed | 366<!--=faz6_motor_2.json#sekiz/sure_p95_ms--> ms | 361<!--=faz6_motor_2.json#yeni_dort/sure_p95_ms--> ms |
| Frames more than 2 m from Python | at most 5% | 7.1%<!--=faz6_motor.json#ekran-karti/fark_2m_ustu_orani*100-->, missed | 3.1%<!--=faz6_motor_2.json#sekiz/fark_2m_ustu_orani*100--> | 2.5%<!--=faz6_motor_2.json#yeni_dort/fark_2m_ustu_orani*100--> |
| Median difference from Python | at most half a metre | 0.16<!--=faz6_motor.json#ekran-karti/medyan_fark_m--> m | 0.02<!--=faz6_motor_2.json#sekiz/medyan_fark_m--> m | 0.02<!--=faz6_motor_2.json#yeni_dort/medyan_fark_m--> m |
| Process memory | at most 2048 MB | 1791<!--=faz6_motor.json#ekran-karti/bellek_mb--> MB | 2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB | 2014<!--=faz6_motor_2.json#yeni_dort/bellek_mb--> MB |

- The speed comes from computing map features before the flight and from running the matcher in half precision. Preparation takes 1 to 3.5 minutes per site
  and at most 1337<!--=faz6_motor_2.json#hazirlik/us-asheville-cap/boyut_mb--> MB of disk.
- **The agreement comparison changed too.** The second run compares against Python in the same setting as the engine. With the speed-up setting that Python
  used in the first run, 7.2%<!--=faz6_motor_2.json#sekiz/budamali_pythona_gore/fark_2m_ustu_orani*100--> of frames still differ. Taken one by one, three of the eight sites are above 5% in the same setting, and five with the speed-up setting.
- These shares cover only frames that both answered. Frames that only one answered: 13<!--=faz6_motor.json#ekran-karti/biri_cevapli--> in the first run, 4<!--=faz6_motor_2.json#sekiz/biri_cevapli--> in the second, 26<!--=faz6_motor_2.json#sekiz/budamali_pythona_gore/biri_cevapli--> with the speed-up setting.
- Of the 227<!--=faz6_motor_2.json#sekiz/guven/motor/kabul--> frames the engine accepted, 1<!--=faz6_motor_2.json#sekiz/guven/motor/yanlis--> was wrong (37<!--=faz6_motor_2.json#sekiz/guven/motor/en_buyuk_yanlis_m--> m).
- The CPU was measured only in the first run: a median of about 40 seconds per frame. No embedded device was measured.

### 5. Türkiye test

Measured **once**, after the code was tagged: 7 drone mosaics taken after the 6 February 2023 earthquakes, 4 sites, with the satellite map from
before the earthquakes. The system never saw this data in training or tuning.

| Site | Frames located within 25 m | Frames accepted | Accepted / all frames | Trusted but wrong (of all frames) | Trusted but wrong (of accepted) | Within 25 m along a flight |
|---|---|---|---|---|---|---|
| Antakya area | 76.6%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/basari/deger*100--> | 76.6%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kabul/deger*100--> | 151<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kabul_sayisi--> / 197<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kare--> | 0.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/yanlis_guven/deger*100--> | 0.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-antakya/kosullu_yanlis_guven/deger*100--> | 100.0%<!--=faz8_turkiye.json#ucus/gruplar/tr-antakya/filtre_guvenli/basari_25/deger*100--> |
| İslahiye | 75.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/basari/deger*100--> | 75.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kabul/deger*100--> | 45<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kare--> | 0.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/yanlis_guven/deger*100--> | 0.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-islahiye/kosullu_yanlis_guven/deger*100--> | 100.0%<!--=faz8_turkiye.json#ucus/gruplar/tr-islahiye/filtre_guvenli/basari_25/deger*100--> |
| Kahramanmaraş | 31.7%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/basari/deger*100--> | 25.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kabul/deger*100--> | 15<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kare--> | 0.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/yanlis_guven/deger*100--> | 0.0%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-maras/kosullu_yanlis_guven/deger*100--> | 92.5%<!--=faz8_turkiye.json#ucus/gruplar/tr-maras/filtre_guvenli/basari_25/deger*100--> |
| Osmaniye | 76.7%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/basari/deger*100--> | 78.3%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kabul/deger*100--> | 47<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kabul_sayisi--> / 60<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kare--> | 1.7%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/yanlis_guven/deger*100--> | 2.1%<!--=faz8_turkiye.json#tek_kare/eski/gruplar/tr-osmaniye/kosullu_yanlis_guven/deger*100--> | 100.0%<!--=faz8_turkiye.json#ucus/gruplar/tr-osmaniye/filtre_guvenli/basari_25/deger*100--> |
| **Mean of four sites** | 65.0%<!--=faz8_turkiye.json#tek_kare/eski/tum/basari/deger*100--> | 63.7%<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul/deger*100--> | 258<!--=faz8_turkiye.json#tek_kare/eski/tum/kabul_sayisi--> / 377<!--=faz8_turkiye.json#tek_kare/eski/tum/kare--> | 0.42%<!--=faz8_turkiye.json#tek_kare/eski/tum/yanlis_guven/deger*100--> | 0.53%<!--=faz8_turkiye.json#tek_kare/eski/tum/kosullu_yanlis_guven/deger*100--> | 98.1%<!--=faz8_turkiye.json#ucus/tum/filtre_guvenli/basari_25/deger*100--> |

An eighth mosaic was dropped because the satellite image did not cover 90% of it. For Osmaniye the central 2×2 km was used. The Antakya area is
four mosaics that differ a lot: from 43.3%<!--=faz8_turkiye.json#tek_kare/eski/bolgeler/defne-elektrik/basari/deger*100--> (Defne) to 98.3%<!--=faz8_turkiye.json#tek_kare/eski/bolgeler/turunclu-armutlu/basari/deger*100--> (Turunçlu). The smallest mosaic gave 17<!--=faz8_turkiye.json#tek_kare/eski/bolgeler/narlica-ortaokul/kare--> frames and was too small for a flight.

**The expectation written beforehand was not confirmed.** It was that the system would accept fewer answers, and be wrong more often, than at
the development sites without a disaster. The accepted share there was 52.4%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/kontrol/25/kullanilabilirlik*100-->, and here it was higher. One reason may be that the maps had aged less than assumed: at five of
seven mosaics at least two thirds of the map still matched the ground. In flight, weighing answers by confidence did no better than the plain
filter. The wrong answer it trusted is a single
frame, too few to say "better" or "worse". At Kahramanmaraş the system could not locate most frames, but was not wrong on those it accepted.
There was no comparison with a post-earthquake satellite map, so this test does not show how much the change itself matters. Four sites are
too few to generalise.

### 6. Real camera frames

All frames so far were cut from mosaics. The system was also tried once, with no setting changed, on frames taken from a real aircraft: the
[VPAIR sample package](https://zenodo.org/records/6473989), south of Bonn, 13 October 2020, about 300 m above ground, a single flight.

| Measure | Result |
|---|---|
| Frames located within 25 m | 190<!--=faz12_vpair.json#bulunan--> / 199<!--=faz12_vpair.json#kareler/kare--> (95.5%<!--=faz12_vpair.json#kareler/basari/deger*100-->) |
| Median position error | 4.9<!--=faz12_vpair.json#kareler/medyan_m--> m |
| Accepted frames | 186<!--=faz12_vpair.json#kabul_sayisi--> |
| Frames it trusted but got wrong | 0<!--=faz12_vpair.json#yanlis_guven_sayisi--> |

Of the nine frames not found, five are over water (the Rhine) and four over fields. All 160<!--=faz12_vpair.json#ortu/yerlesim/kare--> mostly built-up frames were found.

**This does not mean that old maps are harmless or that the simulation was pessimistic.** The map was built from aerial photos taken in 2019-2021, not from satellite images, so it was up
to date. The aircraft flew higher, so each frame shows a wider area. The map is only a strip about 300 m wide around the flight path, which leaves fewer wrong candidates. The share of
each was not measured. The expectation written beforehand was 30-50%, and it was wrong. What the result shows is that the method held up with a real lens, terrain height and bank angles
up to 16<!--=faz12_vpair.json#en_buyuk_yatis_derece--> degrees. The starting guess and the compass, height and tilt errors were still added artificially. Neighbouring frames overlap, so this is not 199 independent pieces of evidence.

### 7. Measuring motion from the images

In the simulated flights above, the motion between two frames was generated, and the filter knew its noise in advance. Here motion is measured from points shared by two
consecutive frames. This is a Python experiment; the C++ engine does not have it yet.

**Flying on this motion alone, without a map**, how far off is the position after about 800 m? Median, as a share of the path:

| | Simulation (77<!--=faz13_hareket.json#benzetim/tam/ucus--> flights) | Real frames (11<!--=faz13_hareket.json#gercek_kare/tam/ucus--> pieces) |
|---|---|---|
| If the sensors had no error | 0.0%<!--=faz13_hareket.json#benzetim/hatasiz/ortanca*100--> | 1.7%<!--=faz13_hareket.json#gercek_kare/hatasiz/ortanca*100--> |
| With compass, height and tilt errors | 2.6%<!--=faz13_hareket.json#benzetim/tam/ortanca*100--> | 4.7%<!--=faz13_hareket.json#gercek_kare/tam/ortanca*100--> |

The sensor errors were added artificially in both columns. The target was at most 3%. It was met in simulation and **missed on real frames**. The simulation is optimistic because two consecutive frames are cut from the same mosaic.

**Together with the map**, under disturbances the filter does not know about (152<!--=faz13_hareket_2.json#benzetim/tam/ucus--> new flights, old map, unchanged sites first, then changed ones):

| Source of motion | Frames within 25 m | Frames where it was sure but wrong |
|---|---|---|
| Generated, noise known (as in the earlier sections) | 94.8%<!--=faz13_hareket_2.json#filtre/taban/roller/kontrol/basari/deger*100--> / 91.4%<!--=faz13_hareket_2.json#filtre/taban/roller/degismis/basari/deger*100--> | 0.1%<!--=faz13_hareket_2.json#filtre/taban/roller/kontrol/emin_ama_yanlis/deger*100--> / 1.1%<!--=faz13_hareket_2.json#filtre/taban/roller/degismis/emin_ama_yanlis/deger*100--> |
| Images | 92.8%<!--=faz13_hareket_2.json#filtre/G1/roller/kontrol/basari/deger*100--> / 90.8%<!--=faz13_hareket_2.json#filtre/G1/roller/degismis/basari/deger*100--> | 1.1%<!--=faz13_hareket_2.json#filtre/G1/roller/kontrol/emin_ama_yanlis/deger*100--> / 1.2%<!--=faz13_hareket_2.json#filtre/G1/roller/degismis/emin_ama_yanlis/deger*100--> |
| Images, sensor errors doubled | 88.7%<!--=faz13_hareket_2.json#filtre/G2/roller/kontrol/basari/deger*100--> / 84.0%<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/basari/deger*100--> | 4.4%<!--=faz13_hareket_2.json#filtre/G2/roller/kontrol/emin_ama_yanlis/deger*100--> / 4.6%<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100--> |
| Images, camera out for 6 seconds | 90.2%<!--=faz13_hareket_2.json#filtre/G3/roller/kontrol/basari/deger*100--> / 88.6%<!--=faz13_hareket_2.json#filtre/G3/roller/degismis/basari/deger*100--> | 1.4%<!--=faz13_hareket_2.json#filtre/G3/roller/kontrol/emin_ama_yanlis/deger*100--> / 1.2%<!--=faz13_hareket_2.json#filtre/G3/roller/degismis/emin_ama_yanlis/deger*100--> |
| Images, camera out for 6 seconds with a 6 m/s wind | 86.7%<!--=faz13_hareket_2.json#filtre/G4/roller/kontrol/basari/deger*100--> / 85.2%<!--=faz13_hareket_2.json#filtre/G4/roller/degismis/basari/deger*100--> | 2.9%<!--=faz13_hareket_2.json#filtre/G4/roller/kontrol/emin_ama_yanlis/deger*100--> / 2.5%<!--=faz13_hareket_2.json#filtre/G4/roller/degismis/emin_ama_yanlis/deger*100--> |
| Generated, 10 seconds of wind it cannot measure | 43.5%<!--=faz13_hareket_2.json#filtre/E2/roller/kontrol/basari/deger*100--> / 52.6%<!--=faz13_hareket_2.json#filtre/E2/roller/degismis/basari/deger*100--> | 46.2%<!--=faz13_hareket_2.json#filtre/E2/roller/kontrol/emin_ama_yanlis/deger*100--> / 35.5%<!--=faz13_hareket_2.json#filtre/E2/roller/degismis/emin_ama_yanlis/deger*100--> |

- The target for the four image rows was a drop of at most 10 points from the first row and at most 5% sure but wrong. **Three of the four missed it in the first run.** With doubled errors the filter was
  sure but wrong on 20.5%<!--=faz13_hareket.json#filtre/G2/roller/kontrol/emin_ama_yanlis/deger*100--> of frames at unchanged sites and 14.9%<!--=faz13_hareket.json#filtre/G2/roller/degismis/emin_ama_yanlis/deger*100--> at changed ones, because it did not know how uncertain the motion was.
- The fix changed two things: the filter is given the uncertainty of each motion step, and the compass and height error it assumes was raised to that of the simulated sensors (from 2° and 2% to 4° and 3%).
  This setting was picked from five candidates on the first flights, then tested once on new flights, and all four rows met the target. The old setting misses two rows on the same flights: doubled errors, and the gap with wind.
- **The cost:** the filter says "not sure" more often. During a gap, the frames it is sure about at unchanged sites fell from 91.4%<!--=faz13_hareket_2.json#onceki_ayar/G3/roller/kontrol/emin/deger*100--> to 79.2%<!--=faz13_hareket_2.json#filtre/G3/roller/kontrol/emin/deger*100-->.
- **The margin is thin.** With doubled errors the 95% intervals cross both limits: the sure-but-wrong share reaches 8.3%<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/emin_ama_yanlis/ust*100-->, and the change in success reaches -12.1<!--=faz13_hareket_2.json#filtre/G2/roller/degismis/basari_farki/alt*100--> points. The flights are new, the sites are not.
- **Reality may be harder.** The map was searched around a guess recorded beforehand, not around the place the filter had found. If the filter drifted far, a real search would miss the right place too.
- **The last row is not solved.** With a motion source that cannot measure the vehicle being pushed by wind, the filter becomes sure of a wrong place.
- **One kilometre without a map did not break the flight.** In a 3 km simulation with no map for 1 km, 21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bos1000/ucus--> flights over the development areas and 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bos1000/ucus--> over new areas ended within
  25 m. Starting 200 m off gave 19<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200/basarili_ucus-->/21<!--=faz18_uzun_ucus.json#gelistirme/kosullar/bas200/ucus--> and 3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200/basarili_ucus-->/3<!--=faz18_uzun_ucus.json#yeni/kosullar/bas200/ucus-->. The "the map does not work here" warning was rejected: the locked rule caught 45.0%<!--=faz18_uzun_ucus.json#yeni/uyari/yakalama/oran/deger*100--> of the stretches without a map in
  the new areas, and the target was at least 80% ([ADR 0021](docs/adr/0021-uzun-ve-zor-ucus.md)).

When the real frames of section 6 were replayed as one flight with this setting, all of them stayed within 25 m after the first 10 frames (map alone: 95.2%<!--=faz13_hareket_2.json#gercek_ucus/yalniz_harita_basari*100-->). The map was up to date, the compass and
height errors were artificial, the frames had been seen before and it is a single flight, so this is a demonstration, not evidence. Criteria and details: [ADR 0016](docs/adr/0016-goruntuden-hareket.md), in Turkish.

### 8. Does it notice a wrong GPS?

A lost GPS is visible; a **slowly drifting** GPS is not, because positions keep arriving normally. The system also finds its position from the camera, so it compares the two
and says "GPS and map disagree". It does not say which one is wrong, because it cannot know. GPS never enters the position estimate.

In 152<!--=faz15_uyari.json#gps/ucus--> new simulated flights (16<!--=faz15_uyari.json#gps/yer--> places, old map) a drift growing by 0.5-2 m per second was added to GPS. No radio signal was generated.

| | Result | Target |
|---|---|---|
| Warning before the drift reaches 25 m, while the check is active | 97.6<!--=faz15_uyari.json#gps/ortalama/etkinken*100-->% | at least 90% |
| False alarm in clean flights | 2.5<!--=faz15_uyari.json#gps/yanlis_alarm/deger*100-->% [0.0<!--=faz15_uyari.json#gps/yanlis_alarm/alt*100-->; 6.2<!--=faz15_uyari.json#gps/yanlis_alarm/ust*100-->] | at most 5% |
| Drifts during which the check was active | 83.2<!--=faz15_uyari.json#gps/ortalama/etkin_oran*100-->% | at least 70% |

- The check switches off when the position itself is too uncertain, and the screen says so. Counting those moments too, 86.2<!--=faz15_uyari.json#gps/hizlar/2.0/hepsi/deger*100-->% to 92.0<!--=faz15_uyari.json#gps/hizlar/0.5/hepsi/deger*100-->% of drifts are caught, depending on speed.
- **In 60<!--=faz15_uyari.json#gps_motor/ucus--> recorded flights of the C++ engine the false alarm rate is 6.3<!--=faz15_uyari.json#gps_motor/yanlis_alarm/deger*100-->%, above the target.** Most come from one place where the filter is too sure of a wrong position.
- When the map stops helping, the screen also says "about this far without a map". The stated distance was not longer than what was really possible in 99.0<!--=faz15_uyari.json#kalan_yol/filtrenin_bildigi/uzun_degil/deger*100-->% of flights, but
  with a 4° compass error the filter does not know about, that drops to 74.5<!--=faz15_uyari.json#kalan_yol/sabit_yon_4_derece/uzun_degil/deger*100-->%. Details: [ADR 0018](docs/adr/0018-gps-uyarisi-ve-kalan-yol.md).

### 9. Can it come home with neither map nor GPS?

The aircraft keeps the frames it saw on the way out and recognises them on the way back. Tested on real drone frames: RescueNet, Mexico Beach after the hurricane, 7 flights,
45<!--=faz24_donus.json#olcum/temiz/donus--> out-and-back legs, median 916<!--=faz24_donus.json#olcum/temiz/yol_ortanca_m--> m. No map and no GPS were used. Rates are averaged over flights.

| | Home within 25 m, with the trail | Motion only | Median error, with the trail | Motion only |
|---|---|---|---|---|
| All frames arrive | 94.6%<!--=faz24_donus.json#olcum/temiz/iz/evde*100--> | 40.0%<!--=faz24_donus.json#olcum/temiz/yalniz_hareket/evde*100--> | 6.1<!--=faz24_donus.json#olcum/temiz/iz/hata_ortanca_m--> m | 26.1<!--=faz24_donus.json#olcum/temiz/yalniz_hareket/hata_ortanca_m--> m |
| No images for about 180 m on the way back | 94.6%<!--=faz24_donus.json#olcum/kesinti/iz/evde*100--> | 22.6%<!--=faz24_donus.json#olcum/kesinti/yalniz_hareket/evde*100--> | 6.1<!--=faz24_donus.json#olcum/kesinti/iz/hata_ortanca_m--> m | 37.7<!--=faz24_donus.json#olcum/kesinti/yalniz_hareket/hata_ortanca_m--> m |

- The targets were written before measuring (90%, 80%, error at least halved, at most 1% wrong corrections) and were met. All three misses come from the same flight.
- These are survey flights: the way back is about 30 m beside the way out and minutes later. Light hours later and routes of several kilometres were not tried.
- Real frames were replayed on a computer; compass and height errors are artificial. Not in the engine or the screens. Details: [ADR 0026](docs/adr/0026-goruntuyle-donus.md).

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

- **No real flight.** Frames were cut from drone orthomosaics. The ground is treated as flat; there is no vibration, motion blur or real
  lens error. Real camera frames were tried on one flight only, with an up-to-date map (section 6).
- **A rough starting point is assumed.** For a single frame the system searches around a guess at most 200 m from the true place, not
  everywhere. Compass (±10°), height (±5%) and tilt (0.7°) readings are noisy but assumed available.
- **Some of the hardest maps are missing from the main tables.** 49<!--=faz2_referans.json#kapi/kullanilabilir_harita--> of 58<!--=faz2_referans.json#kapi/harita_sayisi--> maps were used. Of the nine left out, the true
  position could not be measured reliably on six, and three failed the accuracy check. Seven of the nine are from disaster sites, so results are optimistic. On those, 37.8%<!--=faz3_degisim.json#olculemeyen/tum/basari/deger*100--> of frames were located within a 50 m limit.
- **Few disaster sites.** The old/new comparison rests on five sites, repair on two disaster sites. In five of the six
  pairs the flights are 1-19 days apart; in one, the repairing flight came a day after the measured one. Only the repaired area was measured.
- **The error bound is not a guarantee.** It can be exceeded more often at a new site, and it does not cover errors in the reference.
  The target was at most 20% of all frames, and it was met (14.6%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/10/asim*100-->); among answered frames alone it was 24.9%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/10/cevapli_asim*100-->. At the worst site it was 38.6%<!--=faz4_sinir.json#yontemler/bolge_risk_dogrusal/tum/10/en_kotu_asim*100--> against a limit of 40%, and
  only this one of the four calculation methods tried met it.
- **The C++ engine's confidence was measured on few frames.** The bound was tuned on Python output. In the second run 1<!--=faz6_motor_2.json#sekiz/guven/motor/yanlis--> of the 227<!--=faz6_motor_2.json#sekiz/guven/motor/kabul--> frames the engine
  accepted was wrong; in the first run it was 317 m off on one frame and accepted the answer. Memory is also just below its limit (2033<!--=faz6_motor_2.json#sekiz/bellek_mb--> MB, limit 2048).
- **The alignment check passed only with a second method.** The satellite map and the drone mosaic are a few metres apart, and this offset has to be measured
  first to know the true position. The check shifts a map on purpose and looks at whether the shift is recovered. With the second method, 93.1%<!--=faz2_hizalama_ortak.json#kapi/gecen_oran*100--> of maps passed (target 90%); when the offsets computed from two separate halves of the same map must also agree,
  84.5%<!--=faz2_hizalama_ortak.json#kapi/gecen_ve_yarilari_uyusan_oran*100-->. The first method had missed the target: 84.6%<!--=faz2_referans.json#kapi/dort_kaymada_da_gecen_oran_olculebilen*100--> of measurable maps, 75.9%<!--=faz2_referans.json#kapi/dort_kaymada_da_gecen_oran_tum*100--> of all maps. The position results
  on this page were computed with the first method's reference and were not changed.
- **Some targets were missed.** Single-frame success at unchanged sites (target 70%) was met only by the slow RoMa matcher: 73.5%<!--=faz3_tek_kare.json#kapi/basari_25/deger*100-->. ALIKED, which the system uses,
  stayed at 55.9%<!--=faz3_tek_kare.json#eslestiriciler/temiz/aliked-lightglue/kontrol/eski/basari_25/deger*100-->. The confidence and repair experiments used the matcher as it was.
- **Motion is measured from images only in section 7.** In the other flight results and in the engine it is the true path plus generated noise, and the filter knows the kind of noise
  in advance. In section 7 the compass, height and tilt errors are still assumed, not real.
- **Telling the reasons apart was tested only on artificially degraded images.** There is no real fog, smoke or night imagery.
- **Settings were chosen on the development sites.** The Türkiye data was measured once, at the very end.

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
