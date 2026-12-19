# A GIS and ML-Based Land Parcel Valuation System for Decision Support
## Case study: Silivri, İstanbul

**CME434 Geographic Information Systems – Final Project**
Department of Computer Engineering, Karabük University

| Name | Student number |
|---|---|
| Mohammed Al-Kubaisi | 2210213502 |
| Ahmad Khedar | 2210213600 |
| Ibrahim Lihebi | 2210213535 |

**Supervisor:** Dr. Öğr. Üyesi Sohaib K. M. Abujayyab

GitHub: https://github.com/khdralbalkhi2111-spec/cme434-silivri-land-valuation · Zenodo DOI: 10.5281/zenodo.25432538 · Hosted system: https://cme434-silivri-land-valuation-slgzpu3jf4vhoy5jz3etjm.streamlit.app

Date: December 2026

---

## Abstract

Land prices in Silivri, the westernmost district of İstanbul, vary widely between coastal villa
zones, the town centre and agricultural land inland. This project built a standalone web GIS that
estimates land value per square metre for any location in the district.
- **Listings:** 300 "Satılık Arsa" listings were collected by hand, and every one was located on
  the official TKGM cadastre using its ada/parsel numbers.
- **Features:** each listing was described by 31 features: listing attributes, nine
  remote-sensing layers from Google Earth Engine (Sentinel-2, VIIRS, Copernicus DEM, ESA WorldCover,
  JRC GHSL) and distances to OpenStreetMap features.
- **Spatial pattern:** asking prices are strongly clustered in space (Global Moran's I = 0.581,
  p = 0.001).
- **Models:** Random Forest, XGBoost and LightGBM were tuned and compared with 2 km spatial block
  cross-validation. The best model, Random Forest, reached R² = 0.796 and RMSE =
  3,136 TL/m².
- **Drivers of value:** SHAP analysis shows that zoning (farmland vs. building land), night-time
  lights (a proxy for urbanisation), plot size and distance to the coast are the main drivers.
- **Outputs:** the model was used to draw a 100 m land value map and a price index. The Streamlit
  decision support system offers valuation, a fair-price check, search, scenarios and retraining.

---

## 1. Introduction

Land value information is needed by buyers and sellers, municipalities (property tax, expropriation),
banks and planners. In Türkiye official appraisals are made by licensed valuation experts, which is
slow and expensive. Many people therefore judge prices only from online listings. Listing prices are
noisy, though, and they depend strongly on location.

This project combines GIS and machine learning to give a quick, transparent, location-based
estimate of land value. The work had four objectives:

1. Build a geocoded dataset of land listings in Silivri with location features from remote sensing
   and OpenStreetMap.
2. Test whether land prices are spatially clustered (Moran's I, LISA).
3. Train and compare three tree-based machine-learning models with spatial cross-validation, and
   explain them with SHAP.
4. Turn the best model into a land value map and a web GIS decision support system that is
   independent of external services at run time.

The results are guidance only. They are **not** an official appraisal (SPK lisanslı değerleme).

## 2. Study area

Silivri lies on the Marmara Sea coast at the western edge of İstanbul Province, about 65 km from the
historic centre. It covers about 860 km² (computed from the OpenStreetMap district boundary in EPSG:32635). The district combines:

* **coastal settlements:** Silivri centre, Selimpaşa, Kavaklı, Gümüşyaka and Çanta, with many
  summer houses and villa zones;
* **inland villages:** Değirmenköy, Çanta Balaban, Sancaktepe, Kurfallı, Seymen and others, where
  most land is still agricultural ("tarla");
* **growth pressure** from the D-100 and TEM (O-3) motorways and from the expansion of İstanbul
  towards Thrace.

**Figure 1** shows a true-colour Sentinel-2 Level-2A image of the district taken on
**20 July 2026**, with 0.0016 % cloud cover. All tiles from the same satellite pass were mosaicked
in Google Earth Engine (file `data/layers/imagery/silivri_s2_rgb.tif`, 10 m).

*Figure 1 – Sentinel-2 true-colour image of Silivri, 2026-07-20 (`outputs/sentinel2_rgb.png`).*

## 3. Data collection

### 3.1 Listings

* **Collection:** 300 "Satılık Arsa" listings in Silivri were recorded by hand from publicly
  visible listing pages, published between **5 and 18 December 2026**. No scraping or automation
  tools were used.
* **Fields recorded:** İlan No, İlan Tarihi, URL, İmar Durumu, m², Fiyat (TL), Emsal, Gabari,
  Tapu Durumu, Kimden, plus mahalle, ada and parsel.
* **Privacy:** no seller or agent names, phone numbers or office addresses were recorded. İlan No
  and URL are kept only in a private, git-ignored file. They are not in the public dataset,
  GitHub or Zenodo, and appear only in the private Appendix A.
* **Cleaning:** duplicates were removed with `tools/clean_listings.py`. Rare zoning labels were
  merged into the project classes:
  * Arazi and Tarla + Bağ → Tarla
  * Ticari + Konut → Konut + Ticari
  * Belirtilmemiş, Muhtelif and Özel Kullanım → Diğer

**Table 1 – Listings by zoning class (asking price per m²)**

| İmar class | n | Min TL/m² | Median TL/m² | Max TL/m² |
|---|---:|---:|---:|---:|
| Tarla | 177 | 569 | 2,157 | 10,730 |
| Villa | 72 | 2,971 | 11,966 | 27,385 |
| Konut | 36 | 2,758 | 12,260 | 35,714 |
| Bağ & Bahçe | 7 | 2,151 | 4,255 | 9,444 |
| Diğer | 3 | 4,768 | 6,886 | 13,500 |
| Konut + Ticari | 3 | 13,118 | 20,074 | 27,778 |
| Sanayi | 2 | 2,377 | 8,688 | 15,000 |
| **All** | **300** | **569** | **3,542** | **35,714** |

Plot sizes range from 113 m² to 76,747 m² (median 844 m²).
- **Title:** 181 listings have a full title (müstakil tapu), 118 a shared title (hisseli tapu) and
  1 a tahsis title.
- **Seller:** 260 were posted by estate agents, 39 by owners and 1 by a construction company.
- **Emsal:** only 75 listings state an emsal (floor-area ratio), mostly building plots.

### 3.2 Coordinates from the cadastre

Listing pages show only an approximate map, so each listing was located from its **mahalle, ada and
parsel** using the official TKGM Parsel Sorgu web application (parselsorgu.tkgm.gov.tr):
1. Each parcel was queried by hand through the normal web interface.
2. The coordinate of the parcel centre was read from the map.
3. When a parcel was not found under the mahalle given in the listing, the neighbouring mahalle
   was checked. Three listings turned out to belong to a different mahalle than stated (e.g. Fener
   instead of Akören or Çanta Balaban, and Sancaktepe instead of Çanta Balaban).
4. Two Selimpaşa listings (ada 50 parsel 6 and ada 106 parsel 6) returned "Kayıt Bulunamadı"
   (no record) in repeated queries, probably because they carry pre-renewal cadastral numbers.
   They were removed rather than placed by guess, and replaced by two new listings, so all
   **300** listings in the dataset are located on the cadastre.
5. Where a listing's ada/parsel was in doubt, the TKGM parcel area (tapu alanı) was compared
   with the listed m². In one Çayırdere listing the details table gave ada 4174 parsel 3
   (21,733 m² in TKGM), while the description gave ada 4166 parsel 2 (7,107.50 m², matching the
   listed 7,107 m²); the matching parcel was used.
6. Every coordinate was audited with `tools/audit_coordinates.py`. Each one matches its TKGM
   reading. There are no duplicate coordinates and none outside the district. All points lie inside the
   OpenStreetMap boundary of their mahalle, except two that lie 14 m and 81 m over the edge, which is
   within the expected difference between OSM and cadastral boundaries.

TKGM limits the number of queries per day, so the lookups were spread over several sessions.

## 4. Feature engineering

Each listing point was described by **31 features** in three groups. Distances and buffers were
computed in WGS 84 / UTM zone 35N (EPSG:32635). Raster values are the mean within a 100 m radius
of the point; land cover is the class at the point. The complete table with sources and
resolutions is in `data/processed/data_dictionary.md`.

**Table 2 – Feature groups**

| Group | Features | Source |
|---|---|---|
| Listing attributes (14) | log plot area, emsal, gabari, hisseli tapu (0/1), sahibinden (0/1), 9 one-hot İmar classes | listings |
| Remote sensing (9) | NDVI, NDBI, MNDWI, night lights, elevation, slope, built-up share, built-up change 2015–2020, land-cover class | GEE (below) |
| Accessibility (8) | distance to city centre, main roads, transit stops, schools, hospitals, parks, coastline, rivers | OpenStreetMap |

**Remote-sensing layers.** All layers were produced with one Google Earth Engine script
(`gee/silivri_features.js`) and exported as GeoTIFF (30 m, EPSG:32635) clipped to the district:

* **NDVI, NDBI and MNDWI:** from a Sentinel-2 SR Harmonized median composite of
  1 June – 30 November 2026. Images have < 20 % cloud, and clouds and shadows were masked with
  the SCL band.
* **Night lights:** VIIRS DNB monthly radiance.
* **Elevation and slope:** from the Copernicus DEM GLO-30.
* **Built-up share and land cover:** from ESA WorldCover 2021.
* **Built-up change 2015–2020:** from JRC GHSL P2023A.

Over the district, mean NDVI is 0.45 (mostly cropland), elevation ranges from 0 to 260 m, and slope
reaches 49°. The export area is the current OpenStreetMap district boundary plus a 3 km margin. An earlier export clipped to the outdated FAO GAUL 2015 outline left 37 listings without values, so it was replaced. All 955,411 district cells and every listing now have values.

**OpenStreetMap layers.** Roads, transit stops, schools, hospitals, parks, coastline and rivers
were downloaded on 19 December 2026 with OSMnx (© OpenStreetMap contributors, ODbL).

**Target variable.** The target is the asking price per m² (TL/m²). Models were trained on
log(TL/m²) because the distribution is strongly right-skewed. Predictions are transformed back.

## 5. Spatial regression dataset and spatial autocorrelation

**Outputs.** The pipeline (`scripts/02_build_dataset.py`) writes:
* `data/processed/value_points` in GPKG, SHP, GeoJSON and CSV formats;
* `data/processed/regression_dataset.csv`: one row per listing with listing_id, latitude,
  longitude, x and y (EPSG:32635), unit_tl_m2 (label) and the 31 features. As the brief requires,
  İlan No is **not** published. The public file uses an anonymous listing_id. A private copy with
  ilan_no (`data/raw/private/regression_dataset_private.csv`) links each row to Appendix A;
* `data/processed/data_dictionary.md`.

**Global test.** Spatial autocorrelation of log(TL/m²) was tested with Global Moran's I using
k-nearest-neighbour weights (k = 8, row-standardised) and 999 permutations.

* Global Moran's I = **0.581**, E[I] = −0.003, z = 21.8 (permutation), p = **0.001** (n = 300).
* LISA clusters (p < 0.05): High-High **80**, Low-Low **65**, High-Low **7**, Low-High **6**,
  not significant **142**.

*Figure 2 – LISA cluster map (`outputs/lisa_map.png`).*

**Interpretation.** Prices are clearly not random in space.
- **High-High clusters** follow the Marmara coast. They are densest in the south-west around
  Gümüşyaka and Çanta, and continue east through Silivri centre to Selimpaşa, Kavaklı and Ortaköy,
  where land is zoned for housing and villas.
- **Low-Low clusters** cover the inland agricultural belt: Değirmenköy in the west, the
  Çanta Balaban – Sancaktepe – Küçük Kılıçlı area in the centre, and the northern villages around
  Çayırdere.
- **Outliers:** the few High-Low points are building plots inside farmland areas. The Low-High
  points are farmland plots next to the coastal villa zones.
- **Implication:** the positive autocorrelation means that a random train/test split would
  overstate model accuracy. This is why spatial block cross-validation is used in Section 6.

## 6. Model development and evaluation

**Models.** Random Forest (Breiman, 2001), XGBoost (Chen & Guestrin, 2016) and LightGBM (Ke et al.,
2017). All three handle non-linear effects and mixed feature types without scaling.

**Tuning.** Three hyper-parameter configurations per model, covering tree depth, number of trees,
learning rate and leaf size (`outputs/model_tuning_all.csv`).

**Validation.** Spatial block cross-validation was used:
1. Listings were assigned to 2 km × 2 km blocks.
2. The blocks were split into 5 folds with GroupKFold, so that test points are never next to
   training points from the same block (Roberts et al., 2017).
3. Metrics were computed on TL/m² after back-transformation.

**Table 3 – Model comparison (spatial 5-fold CV, n = 300, 128 blocks)**

| Model | Best config | R² | RMSE (TL/m²) | R² (log scale) |
|---|---|---:|---:|---:|
| **Random Forest** | 300 trees, unlimited depth, min leaf 1 | **0.796** | **3,136** | 0.828 |
| LightGBM | 300 trees, 15 leaves, learning rate 0.05 | 0.793 | 3,155 | 0.825 |
| XGBoost | 300 trees, depth 4, learning rate 0.05 | 0.793 | 3,156 | 0.833 |

The three models perform very similarly: R² differs by only 0.003 on the TL/m² scale and by
0.008 on the log scale (where XGBoost is marginally ahead). Random Forest, the best on the
original TL/m² scale used for valuation, was refitted on all 300 listings and saved as version
**v001** (20 December 2026) in `models/registry.json`.

*Figure 3 – Observed vs. predicted TL/m² (`outputs/observed_vs_predicted.png`).*
*Figure 4 – SHAP summary (`outputs/shap_summary.png`).*

**Explanation with SHAP.** SHAP values (Lundberg & Lee, 2017) show which features drive the
predictions (mean |SHAP| on log TL/m², `outputs/shap_importance.csv`):
- **Zoning (0.55):** the strongest effect is whether the land is farmland (İmar = Tarla). Tarla
  lowers the predicted value sharply.
- **Night-time lights (0.27):** brighter VIIRS radiance, i.e. more urbanised surroundings, raises
  the value. This remote-sensing layer is the strongest location signal.
- **Plot size (0.15):** larger plots have a lower price per m².
- **Built-up change 2015–2020 and distance to the coast (0.05 each):** areas that were built up
  recently, and plots close to the sea, are valued higher.
- **Other features:** NDBI, distances to rivers and parks, slope and NDVI add small corrections
  (≤ 0.02 each).

## 7. Land value mapping

**Method.** The district was covered with a 100 m grid of **86,104** cells:
1. For each cell the same 31 features were computed.
2. The best model predicted TL/m² for a *typical parcel*: Konut zoning, the median plot area and
   the median emsal.
3. A **price index** was derived from these predictions, with the district median = 100.

*Figure 5 – Predicted land value, TL/m² (`outputs/land_value_map.png`).*
*Figure 6 – Land price index (`outputs/price_index_map.png`).*

**Results.** The map's median value is **4,748** TL/m², and values range from **2,646** to
**30,261** TL/m² (index 56–637).
- **Highest values:** the coastal strip, above all Silivri centre and Selimpaşa (about 28.20–28.30 E)
  and the Kavaklı – Ortaköy coast in the east. Gümüşyaka on the south-west coast is also high.
- **Middle values:** a belt of about 7,000–13,000 TL/m² a few kilometres behind the coast, with a
  few isolated high spots inland.
- **Lowest values:** the forested north and the agricultural interior, at about 3,000–5,000 TL/m².
  Village centres appear as brighter patches because of their night lights and built-up area.
- **Caution:** the map is for a *typical Konut parcel* everywhere. Most inland land is zoned Tarla
  and would be valued far lower, as Table 1 shows.

## 8. Decision support system

**Architecture.** The system is a Streamlit web application (`app/streamlit_app.py`) with
Folium/Leaflet maps. It is **standalone**: all raster and vector layers, the trained models and all
processing are stored and run on the backend. There are no calls to Google Earth Engine or Google
Maps at run time, and the online basemap is optional. Models are versioned, so a newly trained
model can be compared with the current one before it is accepted.

**Functions** (one tab each; screenshots in Figures 7 onwards):

1. **Value map:** click anywhere to get the predicted TL/m² and see nearby listings.
2. **Fair-price check:** enter a parcel and its asking price. The system labels it underpriced,
   fair (±15 %) or overpriced.
3. **Search:** find listings by budget, area and zoning, ranked by best value
   (asking ÷ predicted).
4. **Filter:** show listings and predictions by zoning and value class.
5. **Scenarios:** change the emsal, or add a transit station or park, and see the value change.
6. **Price index map:** predicted TL/m² per grid cell as an index (study-area median = 100), with
   a legend.
7. **Upload and update:** upload new listings or feature data (CSV or GeoJSON) following the
   template. Columns and coordinates are validated and errors are explained. The model is
   retrained, and the new maps, price index and accuracy are shown before and after, with the
   model version and date.
8. **Download:** valuation results as CSV, GeoJSON and GeoTIFF.
9. **About:** data, features, model, the standalone backend, the model comparison table and the
   SHAP and LISA figures.

<!-- SCREENSHOTS -->

The project title, the names of all group members and the supervisor, and the "guidance only"
note are shown at the top of every page.

## 9. Findings and limitations

**Findings**
* Land value in Silivri is dominated by **zoning**. Building land (Konut, Villa, Konut + Ticari)
  has a median asking price five to six times higher than agricultural land (Tarla).
* After zoning, the strongest location factors are **urbanisation**, measured by night-time lights
  and recent built-up growth, and **proximity to the coast**. This matches the summer-house and
  villa market along the Marmara shore.
* Prices are **spatially clustered**, which justifies both the spatial features and the spatial
  cross-validation.

**Limitations**
* **Asking prices are not transaction prices.** They are usually higher and can be speculative.
* **Short time window.** All listings come from two weeks in December 2026. There is no time trend.
* **Coordinates are approximate.** A coordinate is the visible centre of the parcel on the TKGM map,
  and a few listings had to be reassigned to a neighbouring mahalle.
* **Hisseli listings.** Shared-title (hisseli) listings may advertise a share of a larger parcel,
  which adds noise to the price per m².
* **Imbalanced sample.** Some zoning classes are very small (Sanayi 2, Diğer 3, Konut + Ticari 3),
  so predictions for them are uncertain.
* **Remote-sensing layers** describe 2021–2026 conditions at 30 m–463 m resolution.

## 10. Conclusion

This project combined hand-collected land listings, the official cadastre, Google Earth Engine
remote sensing and OpenStreetMap in one reproducible GIS and machine-learning pipeline for
Silivri.
- **Accuracy:** the best model, Random Forest, explains about **80 %** of the variation in
  asking prices (R² = 0.796, RMSE = 3,136 TL/m²) under strict spatial cross-validation.
- **Drivers:** zoning, urbanisation (night lights), plot size and coastal location are the key
  drivers of value.
- **System:** the resulting web GIS gives quick, explainable estimates and a fair-price check for
  any location in the district. It can be updated with new listings without changing the code.
- **Future work:** use transaction prices (e.g. from TKGM or municipal records), collect over a
  longer period, and add zoning-plan layers.

## References

* Anselin, L. (1995). Local indicators of spatial association – LISA. *Geographical Analysis*, 27(2), 93–115.
* Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139.
* Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5–32.
* Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proc. 22nd ACM SIGKDD*, 785–794.
* Drusch, M., et al. (2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. *Remote Sensing of Environment*, 120, 25–36.
* Elvidge, C. D., Baugh, K., Zhizhin, M., Hsu, F. C., & Ghosh, T. (2017). VIIRS night-time lights. *International Journal of Remote Sensing*, 38(21), 5860–5879.
* Gorelick, N., et al. (2017). Google Earth Engine: Planetary-scale geospatial analysis for everyone. *Remote Sensing of Environment*, 202, 18–27.
* Ke, G., et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems*, 30.
* Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems*, 30.
* Moran, P. A. P. (1950). Notes on continuous stochastic phenomena. *Biometrika*, 37(1/2), 17–23.
* Rey, S. J., & Anselin, L. (2007). PySAL: A Python library of spatial analytical methods. *The Review of Regional Studies*, 37(1), 5–27.
* Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929.
* Zanaga, D., et al. (2022). ESA WorldCover 10 m 2021 v200. Zenodo. https://doi.org/10.5281/zenodo.7254221
* OpenStreetMap contributors (2026). Planet dump, retrieved 19 December 2026. ODbL.
* TKGM – Tapu ve Kadastro Genel Müdürlüğü. Parsel Sorgu Uygulaması. https://parselsorgu.tkgm.gov.tr

## Appendix A (PRIVATE – not on GitHub or Zenodo): listing references

Submitted to the supervisor only. Table of listing_id, İlan No and URL, generated from the private
file `data/raw/listings_collected.csv`.

## Appendix B: Contribution of group members

See `report/contributions.md`.
