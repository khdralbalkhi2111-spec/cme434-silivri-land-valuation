# A GIS and ML-Based Land Parcel Valuation System for Decision Support
## Case study: Silivri, İstanbul

**CME434 Geographic Information Systems – Final Project**
Department of Computer Engineering, Karabük University

| Name | Student number |
|---|---|
| Mohammed Al-Kubaisi | 2210213502 |
| Ahmad Khedar | 2210213600 |
| Ibrahim Lihebi | 2210213535 |

**Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab**

GitHub: https://github.com/USER/REPO · Zenodo DOI: 10.5281/zenodo.XXXXXXX · Hosted system: https://YOUR-APP.streamlit.app

Date: December 2026

---

## 1. Introduction
Why land valuation matters (buyers, taxation, expropriation, planning); goal of the system.

## 2. Study area
Silivri district: location, population, coast, growth (3rd airport / Kanal İstanbul corridor
influence, summer houses, villa zones). **Figure 1:** Sentinel-2 RGB image (image date: ____).

## 3. Data collection
* 300+ "Satılık Arsa" listings collected manually between ____ and ____ from publicly visible pages.
* Recorded fields: İlan No, İlan Tarihi, URL, İmar Durumu, m², Fiyat, Emsal, Gabari, Tapu, Kimden.
* Coordinates: parcel centroid read from each listing's map.
* No seller names / phone numbers recorded; no scraping tools used.
* Summary table: count per imar class, min / median / max TL/m².

## 4. Feature engineering
Table of the 30+ features with source, date and resolution (copy from `data/processed/data_dictionary.md`).
Raster features = mean within 100 m radius; distances computed in EPSG:32635.

## 5. Spatial regression dataset and spatial autocorrelation
Files produced. Global Moran's I = ____ (p = ____). **Figure:** LISA map (`outputs/lisa_map.png`).
Interpretation: clustering of high values along the coast / centre ...

## 6. Model development and evaluation
* Models: Random Forest, XGBoost, LightGBM; target = log(TL/m²).
* Hyper-parameter tuning: 3 configurations per model (`outputs/model_tuning_all.csv`).
* Spatial block cross-validation: 2 km blocks, 5 folds (GroupKFold).
* **Table:** model comparison (`outputs/model_comparison.md`).
* **Figure:** observed vs predicted. **Figure:** SHAP summary + discussion of top features.

## 7. Land value mapping
Grid of ~100 m cells, typical parcel assumption (Konut, median area, median emsal).
**Figures:** `land_value_map.png`, `price_index_map.png`.

## 8. Decision support system
Architecture (Streamlit + Folium/Leaflet, local rasters/vectors, versioned models).
Screenshots of each function: value map, fair-price check, search, filter, scenarios,
price index, upload & retrain, download. Standalone backend explanation.

## 9. Findings and limitations
Asking prices ≠ transaction prices; listing coordinate accuracy; sample size; time window.

## 10. Conclusion

## References

## Appendix A (PRIVATE – not on GitHub): listing references
Table from `data/raw/private/appendix_listing_references.csv` (listing_id, İlan No, URL).
