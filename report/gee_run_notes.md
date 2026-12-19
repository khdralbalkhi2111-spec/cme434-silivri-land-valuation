# GEE run notes (2026-12-19)
- Earth Engine project: cme434-silivri-518201 (noncommercial, Community tier), run from Mohammed's account
- Sentinel-2 L2A RGB image date: 2026-07-20 (cloud 0.0016 %), all tiles of that pass mosaicked
- Feature composite: median of S2 SR Harmonized, 2026-06-01 .. 2026-11-30, CLOUDY_PIXEL_PERCENTAGE < 20, SCL cloud/shadow masked
- Export area: rectangle 27.94–28.43 E, 41.00–41.40 N (OSM district boundary + ~3 km margin)
- First run (export area = FAO GAUL 2015 outline) was replaced: that outline is outdated and left
  37 of 215 listings and the western/northern edge of the district without values.
- Second run: Drive folder CME434_rasters_v2. Checked: 0 listings and 0 district cells without values.
- Exports: 9 feature GeoTIFFs (30 m, EPSG:32635) + silivri_s2_rgb (10 m)
