# A GIS and ML-Based Land Parcel Valuation System for Decision Support

<!-- After the Zenodo release, replace XXXXXXX with your DOI number -->
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)

**Course:** CME434 Geographic Information Systems, Karabük University
**Study area:** Silivri district, İstanbul, Türkiye

**Group members**

| Name | Student number |
|---|---|
| Mohammed Al-Kubaisi | 2210213502 |
| Ahmad Khedar | 2210213600 |
| Ibrahim Lihebi | 2210213535 |

**Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab**

📦 **GitHub:** https://github.com/khdralbalkhi2111-spec/cme434-silivri-land-valuation

🌐 **Hosted system:** https://YOUR-APP.streamlit.app  *(replace after deployment)*

> ⚠️ Results are guidance only. They are **not** an official appraisal by a licensed valuation expert.

---

## What it does

Estimates land value (TL/m²) for "Satılık Arsa" parcels in Silivri from hand-collected listings,
remote-sensing features (Google Earth Engine) and accessibility features (OpenStreetMap). Random
Forest, XGBoost and LightGBM are tuned and compared with spatial block cross-validation. The best
model produces a land value map and a price index (median = 100). The web GIS lets users:

* click any location to get the predicted TL/m² and see listing details
* check whether an asking price is underpriced / fair / overpriced (±15 %)
* search listings by budget, area and imar, ranked by best value
* filter listings and predictions by imar and value class
* run scenarios (change emsal, add a metro/transit station or park)
* view the land price index map
* upload new listings and feature layers (validated), retrain the model and compare versions
* download the valuation results (CSV, GeoJSON, GeoTIFF)

The app is **standalone**: every feature layer (rasters and vectors), the model and all processing
are stored and run on the backend. No GEE or Google Maps calls at run time; the online basemap is optional.

## Repository layout

```
config.py                    names, study area, paths, feature list
gee/silivri_features.js      GEE script: Sentinel-2 RGB with date + export of feature rasters
data/templates/              listing template (CSV) + column guide
data/layers/rasters/         GeoTIFF features exported from GEE (EPSG:32635, 30 m)
data/layers/osm/             OpenStreetMap layers (GPKG)
data/processed/              value_points.(gpkg|shp|geojson|csv), regression_dataset.csv, data_dictionary.md
scripts/01..05_*.py          pipeline (OSM download, dataset, Moran's I/LISA, models, grid map)
src/                         features, dataset, modelling and grid code shared by scripts and app
app/streamlit_app.py         web GIS decision support system
models/                      versioned models + registry.json
outputs/                     maps, LISA, SHAP, model comparison tables
report/                      report template
```

## Reproduce

```bash
python -m venv .venv && .venv\Scripts\activate        # Windows
pip install -r requirements.txt -r requirements-prep.txt

# 1. Run gee/silivri_features.js in the GEE Code Editor, download the GeoTIFFs to data/layers/rasters/
# 2. Put the hand-collected listings in data/raw/listings.csv (template in data/templates/)
python scripts/01_download_osm.py           # boundary + OSM layers (once, needs internet)
python scripts/02_build_dataset.py          # validation, features, value_points, regression_dataset
python scripts/03_spatial_autocorrelation.py  # Global Moran's I + LISA map
python scripts/04_train_models.py           # RF / XGBoost / LightGBM, spatial CV, SHAP
python scripts/05_predict_grid.py           # land value + price index maps
streamlit run app/streamlit_app.py
```

`scripts/00_make_demo_data.py` creates **synthetic** test data only, to try the pipeline. It must
not be used for the submission.

## Data and privacy

Listings were collected **manually** from publicly visible listing pages between
**YYYY-MM-DD and YYYY-MM-DD**. No scraping tools or bots were used. Seller names and
phone numbers were never recorded. Following the course rules, this public repository contains only
the variables the model needs (coordinates, price, m², imar, emsal, gabari, tapu, date). Listing
URLs and İlan numbers are kept in the private report appendix (`data/raw/` is git-ignored).

| Source | Use | Date / resolution |
|---|---|---|
| Sentinel-2 L2A (Copernicus) via GEE | RGB image, NDVI, NDBI, MNDWI | YYYY, 10–20 m → 30 m |
| VIIRS DNB monthly (NOAA) via GEE | night lights | 2025 mean, 463 m |
| Copernicus DEM GLO-30 via GEE | elevation, slope | 30 m |
| ESA WorldCover v200 via GEE | land cover, built-up share | 2021, 10 m |
| JRC GHSL P2023A via GEE | built-up change 2015–2020 | 100 m |
| OpenStreetMap (ODbL) | roads, transit, schools, hospitals, parks, coast, rivers | downloaded YYYY-MM-DD |

See `data/processed/data_dictionary.md` for every column.

## Results

See `outputs/model_comparison.md`, `outputs/shap_importance.png`, `outputs/lisa_map.png`,
`outputs/land_value_map.png` and `outputs/price_index_map.png`.

## Deploy (Streamlit Community Cloud)

Push the repo to GitHub → share.streamlit.io → *New app* → main file `app/streamlit_app.py`.
The `data/layers`, `data/processed`, `models` and `outputs` folders must be committed so that the
hosted app runs without any external data service.

## Zenodo

zenodo.org → log in with GitHub → *GitHub* → switch the repository ON → create a GitHub
release (e.g. `v1.0`). Zenodo archives it and gives a DOI. In the Zenodo record, list all group
members as authors and add "Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab" to the description
(the `.zenodo.json` file does this automatically). Put the DOI in the badge above.

## License

Code: MIT. OpenStreetMap data © OpenStreetMap contributors (ODbL).
