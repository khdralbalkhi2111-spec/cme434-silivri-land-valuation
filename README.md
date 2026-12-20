# A GIS and ML-Based Land Parcel Valuation System for Decision Support

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25432538.svg)](https://doi.org/10.5281/zenodo.25432538)

CME434 Geographic Information Systems, Karabük University. Study area: Silivri district, İstanbul, Türkiye.

| Name | Student number |
|---|---|
| Mohammed Al-Kubaisi | 2210213502 |
| Ahmad Khedar | 2210213600 |
| Ibrahim Lihebi | 2210213535 |

Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab

GitHub: https://github.com/khdralbalkhi2111-spec/cme434-silivri-land-valuation

Hosted system: https://cme434-silivri-land-valuation-slgzpu3jf4vhoy5jz3etjm.streamlit.app

Results are guidance only. They are not an official appraisal by a licensed valuation expert.

## What it does

The system estimates land value (TL/m²) for "Satılık Arsa" parcels in Silivri. It uses 300
hand-collected listings, remote-sensing features from Google Earth Engine and accessibility
features from OpenStreetMap. Random Forest, XGBoost and LightGBM are tuned and compared with
spatial block cross-validation, and the best model produces a land value map and a price index
(median = 100).

In the web GIS a user can:

* click any location to get the predicted TL/m² and see nearby listings
* check whether an asking price is underpriced, fair or overpriced (±15 %)
* search listings by budget, area and imar, ranked by best value
* filter listings and predictions by imar and value class
* run scenarios (change the emsal, add a transit station or park)
* view the land price index map
* upload new listings or feature layers, which are validated, then retrain the model and compare versions
* download the valuation results as CSV, GeoJSON or GeoTIFF

All feature layers (rasters and vectors), the models and the processing live on the backend. The
app makes no calls to Google Earth Engine or Google Maps at run time, and the online basemap is
optional.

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
report/                      report (Markdown and Word), figures, contributions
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

`scripts/00_make_demo_data.py` makes synthetic data for testing the pipeline. The submitted
results do not use it.

## Data and privacy

We copied the listings by hand from publicly visible listing pages published between 5 and
18 December 2026, without scraping tools or bots, and never recorded seller names or phone
numbers. Each parcel was located from its mahalle, ada and parsel in the TKGM Parsel Sorgu web
application. Under the course rules this repository holds only the variables the model needs
(coordinates, price, m², imar, emsal, gabari, tapu, date). Listing URLs and İlan numbers are in the
private report appendix, and `data/raw/` is git-ignored.

| Source | Use | Date / resolution |
|---|---|---|
| Sentinel-2 L2A (Copernicus) via GEE | RGB image, NDVI, NDBI, MNDWI | 1 June to 30 November 2026, 10 to 20 m resampled to 30 m |
| VIIRS DNB monthly (NOAA) via GEE | night lights | 2025 mean, 463 m |
| Copernicus DEM GLO-30 via GEE | elevation, slope | 30 m |
| ESA WorldCover v200 via GEE | land cover, built-up share | 2021, 10 m |
| JRC GHSL P2023A via GEE | built-up change 2015 to 2020 | 100 m |
| OpenStreetMap (ODbL) | roads, transit, schools, hospitals, parks, coast, rivers | downloaded 2026-12-19 |

`data/processed/data_dictionary.md` describes every column.

## Results

The best model is Random Forest (spatial 5-fold CV: R² = 0.796, RMSE = 3,136 TL/m²). See
`outputs/model_comparison.md`, `outputs/shap_importance.png`, `outputs/lisa_map.png`,
`outputs/land_value_map.png` and `outputs/price_index_map.png`.

## Deploy (Streamlit Community Cloud)

On share.streamlit.io choose *New app*, point it at this repository and set the main file to
`app/streamlit_app.py`. The `data/layers`, `data/processed`, `models` and `outputs` folders are
committed, so the hosted app runs without any external data service.

## Zenodo

The repository is archived on Zenodo through its GitHub integration (release `v1.0`), with DOI
10.5281/zenodo.25432538. `.zenodo.json` lists all group members as authors and names the
supervisor in the description.

## License

Code: MIT. OpenStreetMap data © OpenStreetMap contributors (ODbL).
