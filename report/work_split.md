# Work split – CME434 Final Project (Silivri land valuation)

> **Proposal for the group to confirm.** Each member owns one part of the project and its report
> sections. Each member must be able to explain their own part in the presentation and in
> questions from the supervisor. If the course asks you to declare AI-tool use, add one line
> saying which parts used an AI assistant.

## Mohammed Al-Kubaisi (2210213502) – Remote sensing and Google Earth Engine

**Work**
* Created the Google Earth Engine project (`cme434-silivri-518201`) and ran the script
  `gee/silivri_features.js`.
* Selected the Sentinel-2 true-colour image (20 July 2026, 0.0016 % cloud) and mosaicked the
  same-pass tiles.
* Produced the nine feature rasters (NDVI, NDBI, MNDWI, VIIRS, elevation, slope, built-up share,
  built-up change, land cover) and exported them to Drive.
* Checked that the rasters have the correct projection (EPSG:32635), 30 m resolution and
  plausible values.

**Report sections**
* §2 Study area (with Figure 1)
* §4 Feature engineering: the remote-sensing part

**Presentation:** what each satellite index means and how the GEE script works.

## Ahmad Khedar (2210213600) – Data collection, georeferencing and spatial statistics

**Work**
* Collected the 300 "Satılık Arsa" listings by hand, following the privacy rules (no names or
  phone numbers; İlan No and URL kept private).
* Cleaned the data: duplicates removed, zoning classes harmonised.
* Located every listing on the TKGM cadastre from its mahalle, ada and parsel, including the
  parcels that turned out to be in a neighbouring mahalle.
* Downloaded the OpenStreetMap layers and computed the distance features.
* Built the spatial regression dataset (`value_points`, `regression_dataset.csv`,
  `data_dictionary.md`).
* Ran Global Moran's I and the LISA cluster analysis.

**Report sections**
* §3 Data collection
* §4 Feature engineering: the OSM / distance part
* §5 Spatial regression dataset and spatial autocorrelation
* Appendix A (private)

**Presentation:** the data pipeline, the TKGM lookup, and the Moran's I and LISA results.

## Ibrahim Lihebi (2210213535) – Machine learning, value map and web GIS

**Work**
* Trained and tuned Random Forest, XGBoost and LightGBM (3 configurations each).
* Set up the 2 km spatial block cross-validation (GroupKFold, 5 folds) and compared the models.
* Produced the SHAP analysis and its interpretation.
* Produced the 100 m prediction grid, the land value map and the price index map.
* Built and tested the Streamlit decision support system: value map, fair-price check, search,
  filter, scenarios, price index, upload and retrain, download.
* Deployed the app.

**Report sections**
* §6 Model development and evaluation
* §7 Land value mapping
* §8 Decision support system (with screenshots)

**Presentation:** the model comparison and SHAP results, and a live demo of the web app.

## GitHub commits (required by the brief)

The brief asks for "a commit history showing the contribution of every member". Each member must
therefore commit their own part from their own GitHub account:
* **Mohammed:** `gee/`, `data/layers/rasters/`, `data/layers/imagery/`, and report §2 and §4 (RS)
* **Ahmad:** `tools/`, `scripts/01_*`–`03_*`, `src/features.py`, `src/dataset.py`,
  `data/processed/`, and report §3–§5
* **Ibrahim:** `scripts/04_*`–`05_*`, `src/model*.py`, `src/grid.py`, `app/`, `models/`,
  `outputs/`, and report §6–§8

## Shared by all three

* §1 Introduction, §9 Findings and limitations, §10 Conclusion, Abstract
* GitHub repository and Zenodo DOI (the owner of the GitHub account creates the release)
* Final proofreading. Each member reviews one other member's sections:
  * Mohammed reviews Ahmad's
  * Ahmad reviews Ibrahim's
  * Ibrahim reviews Mohammed's
