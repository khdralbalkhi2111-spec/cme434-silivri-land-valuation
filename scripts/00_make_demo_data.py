"""For testing only: create synthetic rasters, OSM layers and listings so the whole
pipeline and the app can be tried before the real data exist.

Synthetic data must not be submitted. To switch to real data, delete data/DEMO_DATA,
put the real listings in data/raw/listings.csv and the GEE rasters in
data/layers/rasters/, then run scripts/01_download_osm.py.
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src import features as F  # noqa: E402

rng = np.random.default_rng(7)
lon0, lat0, lon1, lat1 = C.BBOX
coast_ll = [(lon0, 41.085), (28.10, 41.078), (28.25, 41.068), (lon1, 41.045)]

# boundary: bbox above the coastline
poly = Polygon(coast_ll + [(lon1, lat1), (lon0, lat1)])
gpd.GeoDataFrame(geometry=[poly], crs=C.CRS_GEO).to_file(C.BOUNDARY, driver="GPKG")


def ll(lst):
    return [Point(a, b) for a, b in lst]


def save(name, geoms):
    gpd.GeoDataFrame(geometry=geoms, crs=C.CRS_GEO).to_file(C.OSM / f"{name}.gpkg", driver="GPKG")


cx, cy = C.CITY_CENTRE
save("coast", [LineString(coast_ll)])
save("main_roads", [LineString([(lon0, 41.10), (28.10, 41.092), (28.25, 41.085), (lon1, 41.07)]),
                    LineString([(cx, 41.08), (28.22, 41.20), (28.20, lat1)]),
                    LineString([(28.05, 41.09), (28.02, 41.25)])])
save("rivers", [LineString([(28.13, lat1), (28.15, 41.20), (28.16, 41.077)])])
rand_pts = lambda n, s: [Point(cx + rng.normal(0, s), max(41.08, cy + abs(rng.normal(0, s * .6))))
                         for _ in range(n)]
save("transit", ll([(28.0 + i * 0.03, 41.093 - i * 0.0008) for i in range(14)]) + rand_pts(25, .05))
save("schools", rand_pts(30, .06))
save("hospitals", rand_pts(4, .02))
save("parks", rand_pts(15, .03))

# rasters (30 m, UTM 35N)
x0, y0 = F.lonlat_to_xy(lon0, lat1)
x1, y1 = F.lonlat_to_xy(lon1, lat0)
res = 30
w, h = int((x1 - x0) / res), int((y0 - y1) / res)
t = from_origin(x0, y0, res, res)
X, Y = np.meshgrid(x0 + res * (np.arange(w) + .5), y0 - res * (np.arange(h) + .5))
cxx, cyy = F.lonlat_to_xy(cx, cy)
dc = np.hypot(X - cxx, Y - cyy) / 1000
north = (Y - Y.min()) / (Y.max() - Y.min())
noise = lambda s: rng.normal(0, s, X.shape).astype("float32")
urban = np.exp(-dc / 4)
layers = {
    "ndvi": 0.65 - 0.45 * urban + noise(.05), "ndbi": -0.2 + 0.35 * urban + noise(.04),
    "mndwi": -0.4 + noise(.05), "viirs": 45 * urban + noise(1).clip(0),
    "elevation": 20 + 220 * north + 15 * np.sin(X / 2500) + noise(2),
    "slope": (4 + 6 * north + noise(1.5)).clip(0),
    "builtup": (rng.random(X.shape) < 0.85 * urban).astype("float32"),
    "builtup_change": 30 * np.exp(-((dc - 5) ** 2) / 8) + noise(2),
    "landcover": np.where(urban > .5, 50, np.where(north > .6, 10, 40)).astype("float32"),
}
for name, arr in layers.items():
    with rasterio.open(C.RASTERS / f"{name}.tif", "w", driver="GTiff", height=h, width=w, count=1,
                       dtype="float32", crs=f"EPSG:{C.CRS_PROJ}", transform=t,
                       compress="deflate") as dst:
        dst.write(arr.astype("float32"), 1)
F.clear_caches()

# listings: more near the coast / centre, price from a hidden formula + noise
n = 330
lon = np.clip(cx + rng.normal(0, .09, n), lon0 + .01, lon1 - .01)
lat = np.clip(41.09 + np.abs(rng.normal(0, .07, n)), 41.088, lat1 - .01)
imar = rng.choice(C.IMAR_CLASSES, n, p=[.34, .06, .08, .12, .05, .03, .22, .07, .03])
m2 = np.round(np.exp(rng.normal(6.4, .8, n)) / 10) * 10
emsal = np.where(np.isin(imar, ["Tarla", "Bağ & Bahçe"]), np.nan, rng.choice([.2, .3, .4, .6, 1.0], n))
gabari = np.where(np.isnan(emsal), np.nan, rng.choice([6.5, 9.5, 12.5], n))
tapu = rng.choice(["Müstakil Tapulu", "Hisseli Tapu"], n, p=[.7, .3])
kimden = rng.choice(["Sahibinden", "Emlak Ofisinden"], n, p=[.35, .65])
df = pd.DataFrame({"ilan_no": [str(1_200_000_000 + i) for i in range(n)],
                   "ilan_tarihi": pd.to_datetime("2026-09-01") + pd.to_timedelta(rng.integers(0, 60, n), "D"),
                   "url": [f"https://example.invalid/demo/{i}" for i in range(n)],
                   "imar_durumu": imar, "m2": m2, "fiyat_tl": 0.0, "emsal": emsal, "gabari": gabari,
                   "tapu_durumu": tapu, "kimden": kimden, "latitude": lat, "longitude": lon})
x, y = F.lonlat_to_xy(lon, lat)
f = F.all_features(df, x, y)
imar_mult = {"Konut": 1.0, "Ticari": 1.6, "Konut + Ticari": 1.4, "Villa": 1.1, "Sanayi": .8,
             "Turizm": 1.3, "Tarla": .25, "Bağ & Bahçe": .3, "Diğer": .5}
unit = (9000 * np.exp(-f.dist_centre_m / 9000) + 1500 * np.exp(-f.dist_coast_m / 1500) + 800) \
    * pd.Series(imar).map(imar_mult).values * (1 + np.nan_to_num(emsal) * .4) \
    * np.where(tapu == "Hisseli Tapu", .75, 1) * np.exp(-f.dist_main_roads_m / 20000) \
    * (m2 / 500) ** -0.12 * np.exp(rng.normal(0, .18, n))
df["fiyat_tl"] = np.round(unit * m2, -3)
df["ilan_tarihi"] = df["ilan_tarihi"].dt.strftime("%Y-%m-%d")
df.to_csv(C.LISTINGS_PRIVATE, index=False)
C.DEMO_FLAG.write_text("synthetic demo data, do not submit\n", "utf-8")
print(f"DEMO data written: {n} synthetic listings, {len(layers)} rasters, OSM layers.")
