# Data dictionary: regression_dataset.csv

Study area: Silivri, İstanbul, Türkiye. Projected CRS EPSG:32635. Raster features are the mean within a 100 m radius of the point.

| column | unit | source / description |
|---|---|---|
| ilan_no / listing_id | - | listing number (private file) / anonymous id (public file) |
| latitude, longitude | degrees WGS84 | parcel centre read from the TKGM Parsel Sorgu map (manual) |
| x, y | m, EPSG:32635 | projected coordinates |
| unit_tl_m2 | TL/m² | target variable = fiyat_tl / m2 |
| log_area_m2 | ln(m²) | listing: parcel area |
| emsal | ratio | listing: KAKS / emsal (blank = not stated) |
| gabari | m | listing: max building height |
| tapu_hisseli | 0/1 | listing: 1 = Hisseli Tapu |
| kimden_sahibinden | 0/1 | listing: 1 = sold by owner |
| imar_Konut | 0/1 | listing: imar durumu = Konut (one-hot) |
| imar_Ticari | 0/1 | listing: imar durumu = Ticari (one-hot) |
| imar_Konut + Ticari | 0/1 | listing: imar durumu = Konut + Ticari (one-hot) |
| imar_Villa | 0/1 | listing: imar durumu = Villa (one-hot) |
| imar_Sanayi | 0/1 | listing: imar durumu = Sanayi (one-hot) |
| imar_Turizm | 0/1 | listing: imar durumu = Turizm (one-hot) |
| imar_Tarla | 0/1 | listing: imar durumu = Tarla (one-hot) |
| imar_Bağ & Bahçe | 0/1 | listing: imar durumu = Bağ & Bahçe (one-hot) |
| imar_Diğer | 0/1 | listing: imar durumu = Diğer (one-hot) |
| ndvi | - | Vegetation index (NIR-R)/(NIR+R). Sentinel-2 SR median, GEE, 10 m -> 30 m, buffer mean |
| ndbi | - | Built-up index (SWIR1-NIR)/(SWIR1+NIR). Sentinel-2 SR median, GEE, 20 m -> 30 m, buffer mean |
| mndwi | - | Water index (G-SWIR1)/(G+SWIR1). Sentinel-2 SR median, GEE, 20 m -> 30 m, buffer mean |
| viirs | nW/cm²/sr | Night-time lights radiance. VIIRS DNB monthly, GEE, 463 m, buffer mean |
| elevation | m | Elevation. Copernicus DEM GLO-30, GEE, 30 m, buffer mean |
| slope | degrees | Terrain slope. Copernicus DEM GLO-30, GEE, 30 m, buffer mean |
| builtup | fraction 0-1 | Built-up share (WorldCover class 50). ESA WorldCover 2021, GEE, 10 m -> 30 m, buffer mean |
| builtup_change | m² per 100 m cell | Built-up surface change 2015-2020. JRC GHSL P2023A, GEE, 100 m, buffer mean |
| landcover | class | Land-cover class code. ESA WorldCover 2021, GEE, 10 m -> 30 m, value at point |
| dist_centre_m | m | straight-line distance to Silivri centre (28.2466, 41.0739) |
| dist_main_roads_m | m | distance to nearest motorway / trunk / primary / secondary roads, OpenStreetMap (ODbL) |
| dist_transit_m | m | distance to nearest bus stops, railway stations, metro / tram stops, OpenStreetMap (ODbL) |
| dist_schools_m | m | distance to nearest amenity=school / university / college, OpenStreetMap (ODbL) |
| dist_hospitals_m | m | distance to nearest amenity=hospital / clinic, OpenStreetMap (ODbL) |
| dist_parks_m | m | distance to nearest leisure=park / garden, OpenStreetMap (ODbL) |
| dist_coast_m | m | distance to nearest natural=coastline, OpenStreetMap (ODbL) |
| dist_rivers_m | m | distance to nearest waterway=river / stream / canal, OpenStreetMap (ODbL) |
