"""Central project settings. Edit this file, not the scripts."""
from pathlib import Path

PROJECT_TITLE = "A GIS and ML-Based Land Parcel Valuation System for Decision Support"
COURSE = "CME434 Geographic Information Systems, Karabük University"
MEMBERS = [
    ("Mohammed Al-Kubaisi", "2210213502"),
    ("Ahmad Khedar", "2210213600"),
    ("Ibrahim Lihebi", "2210213535"),
]
SUPERVISOR = "Dr. Öğr. Üyesi Sohaib K. M. Abujayyab"
DISCLAIMER = ("Results are guidance only. They are NOT an official appraisal "
              "by a licensed valuation expert (SPK lisanslı değerleme uzmanı).")

# ---------------------------------------------------------------- study area
STUDY_AREA = "Silivri, İstanbul, Türkiye"
BBOX = (27.95, 41.02, 28.42, 41.38)          # lon_min, lat_min, lon_max, lat_max (fallback)
CITY_CENTRE = (28.2466, 41.0739)             # Silivri Cumhuriyet Meydanı (lon, lat)
CRS_GEO = 4326
CRS_PROJ = 32635                             # WGS 84 / UTM zone 35N (metres)

# ---------------------------------------------------------------- settings
BUFFER_M = 100        # radius for "mean around each point" raster features
GRID_RES_M = 100      # prediction grid cell size (30 m also works, just slower)
BLOCK_SIZE_M = 2000   # spatial cross-validation block size
N_FOLDS = 5
FAIR_BAND = 0.15      # ±15 % = fair price
RANDOM_STATE = 42

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RAW = DATA / "raw"                    # PRIVATE: listings with URL / İlan No (git-ignored)
LAYERS = DATA / "layers"
RASTERS = LAYERS / "rasters"          # GeoTIFFs exported from GEE
OSM = LAYERS / "osm"                  # vector layers from OpenStreetMap
PROCESSED = DATA / "processed"
UPLOADS = DATA / "uploads"
MODELS = ROOT / "models"
OUTPUTS = ROOT / "outputs"
DEMO_FLAG = DATA / "DEMO_DATA"        # exists only when synthetic demo data is in use

LISTINGS_PRIVATE = RAW / "listings.csv"
BOUNDARY = LAYERS / "boundary.gpkg"
REGRESSION_PRIVATE = RAW / "private" / "regression_dataset_private.csv"
REGRESSION_PUBLIC = PROCESSED / "regression_dataset.csv"

for p in (RAW, RASTERS, OSM, PROCESSED, UPLOADS, MODELS, OUTPUTS):
    p.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- features
# GeoTIFF file name (without .tif) -> (description, unit, source, resolution, how sampled)
RASTER_LAYERS = {
    "ndvi":            ("Vegetation index (NIR-R)/(NIR+R)", "-", "Sentinel-2 SR median, GEE", "10 m -> 30 m", "mean"),
    "ndbi":            ("Built-up index (SWIR1-NIR)/(SWIR1+NIR)", "-", "Sentinel-2 SR median, GEE", "20 m -> 30 m", "mean"),
    "mndwi":           ("Water index (G-SWIR1)/(G+SWIR1)", "-", "Sentinel-2 SR median, GEE", "20 m -> 30 m", "mean"),
    "viirs":           ("Night-time lights radiance", "nW/cm²/sr", "VIIRS DNB monthly, GEE", "463 m", "mean"),
    "elevation":       ("Elevation", "m", "Copernicus DEM GLO-30, GEE", "30 m", "mean"),
    "slope":           ("Terrain slope", "degrees", "Copernicus DEM GLO-30, GEE", "30 m", "mean"),
    "builtup":         ("Built-up share (WorldCover class 50)", "fraction 0-1", "ESA WorldCover 2021, GEE", "10 m -> 30 m", "mean"),
    "builtup_change":  ("Built-up surface change 2015-2020", "m² per 100 m cell", "JRC GHSL P2023A, GEE", "100 m", "mean"),
    "landcover":       ("Land-cover class code", "class", "ESA WorldCover 2021, GEE", "10 m -> 30 m", "point"),
}
# OSM layer name -> description
OSM_LAYERS = {
    "main_roads": "motorway / trunk / primary / secondary roads",
    "transit":    "bus stops, railway stations, metro / tram stops",
    "schools":    "amenity=school / university / college",
    "hospitals":  "amenity=hospital / clinic",
    "parks":      "leisure=park / garden",
    "coast":      "natural=coastline",
    "rivers":     "waterway=river / stream / canal",
}

IMAR_CLASSES = ["Konut", "Ticari", "Konut + Ticari", "Villa", "Sanayi",
                "Turizm", "Tarla", "Bağ & Bahçe", "Diğer"]
TAPU_HISSELI = ["Hisseli Tapu"]
KIMDEN_OWNER = ["Sahibinden"]

AD_FEATURES = (["log_area_m2", "emsal", "gabari", "tapu_hisseli", "kimden_sahibinden"]
               + [f"imar_{c}" for c in IMAR_CLASSES])
RS_FEATURES = list(RASTER_LAYERS)
DIST_FEATURES = ["dist_centre_m"] + [f"dist_{k}_m" for k in OSM_LAYERS]
FEATURES = AD_FEATURES + RS_FEATURES + DIST_FEATURES
TARGET = "unit_tl_m2"

# Listing template columns (data/templates/listings_template.csv)
REQUIRED_COLS = ["ilan_no", "ilan_tarihi", "url", "imar_durumu", "m2", "fiyat_tl",
                 "emsal", "gabari", "tapu_durumu", "kimden", "latitude", "longitude"]


def members_line():
    return " · ".join(f"{n} ({s})" for n, s in MEMBERS)
