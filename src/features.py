"""Compute every model feature LOCALLY from stored layers (no external API).

Used by the dataset builder, the grid prediction and the web app, so a
listing, a grid cell and a clicked point all get exactly the same features.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from scipy import ndimage
import shapely
from shapely import STRtree, points as shp_points

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

_to_proj = Transformer.from_crs(C.CRS_GEO, C.CRS_PROJ, always_xy=True)
_to_geo = Transformer.from_crs(C.CRS_PROJ, C.CRS_GEO, always_xy=True)


def lonlat_to_xy(lon, lat):
    return _to_proj.transform(np.asarray(lon, float), np.asarray(lat, float))


def xy_to_lonlat(x, y):
    return _to_geo.transform(np.asarray(x, float), np.asarray(y, float))


# --------------------------------------------------------------------- rasters
@lru_cache(maxsize=None)
def _raster(name: str):
    """Load a raster once; return (focal-mean array, transform). Cached."""
    path = C.RASTERS / f"{name}.tif"
    if not path.exists():
        raise FileNotFoundError(f"Missing raster {path}. Export it with gee/silivri_features.js")
    with rasterio.open(path) as src:
        if src.crs.to_epsg() != C.CRS_PROJ:
            raise ValueError(f"{path.name} must be in EPSG:{C.CRS_PROJ}")
        arr = src.read(1).astype("float32")
        nodata = src.nodata
        transform = src.transform
    valid = np.isfinite(arr) if nodata is None else (np.isfinite(arr) & (arr != nodata))
    arr = np.where(valid, arr, 0.0)
    if C.RASTER_LAYERS[name][4] == "mean":
        # circular moving-window mean of radius BUFFER_M, ignoring nodata
        px = abs(transform.a)
        r = max(1, int(round(C.BUFFER_M / px)))
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        k = ((xx ** 2 + yy ** 2) <= r * r).astype("float32")
        s = ndimage.convolve(arr, k, mode="nearest")
        n = ndimage.convolve(valid.astype("float32"), k, mode="nearest")
        out = np.where(n > 0, s / np.maximum(n, 1e-6), np.nan)
    else:
        out = np.where(valid, arr, np.nan)
    return out.astype("float32"), transform


def raster_features(x, y) -> pd.DataFrame:
    x, y = np.atleast_1d(x), np.atleast_1d(y)
    cols = {}
    for name in C.RASTER_LAYERS:
        arr, t = _raster(name)
        col = np.floor((x - t.c) / t.a).astype(int)
        row = np.floor((y - t.f) / t.e).astype(int)
        inside = (row >= 0) & (row < arr.shape[0]) & (col >= 0) & (col < arr.shape[1])
        v = np.full(x.shape, np.nan, "float32")
        v[inside] = arr[row[inside], col[inside]]
        cols[name] = v
    return pd.DataFrame(cols)


# ------------------------------------------------------------------ OSM layers
@lru_cache(maxsize=None)
def _osm_tree(name: str):
    path = C.OSM / f"{name}.gpkg"
    if not path.exists():
        raise FileNotFoundError(f"Missing OSM layer {path}. Run scripts/01_download_osm.py")
    g = gpd.read_file(path).to_crs(C.CRS_PROJ)
    geoms = g.geometry[~g.geometry.is_empty & g.geometry.notna()].values
    return STRtree(geoms), geoms


def clear_caches():
    _raster.cache_clear()
    _osm_tree.cache_clear()


def _nearest_dist(name, pts, extra=None):
    tree, geoms = _osm_tree(name)
    idx = tree.nearest(pts)
    d = shapely.distance(pts, geoms[idx]).astype("float64")
    if extra:  # scenario: add new features (e.g. a new metro station or park)
        for g in extra:
            d = np.minimum(d, shapely.distance(pts, g))
    return d


def distance_features(x, y, extra: dict | None = None) -> pd.DataFrame:
    """extra = {"transit": [shapely geom in EPSG:32635], "parks": [...]}"""
    extra = extra or {}
    x, y = np.atleast_1d(x), np.atleast_1d(y)
    pts = shp_points(np.c_[x, y])
    cx, cy = lonlat_to_xy(*C.CITY_CENTRE)
    out = {"dist_centre_m": np.hypot(x - cx, y - cy)}
    for name in C.OSM_LAYERS:
        out[f"dist_{name}_m"] = _nearest_dist(name, pts, extra.get(name))
    return pd.DataFrame(out)


# ------------------------------------------------------------------ ad details
def _num(s):
    return pd.to_numeric(pd.Series(s).astype(str).str.replace(",", ".", regex=False)
                         .str.extract(r"([-+]?\d*\.?\d+)")[0], errors="coerce")


def ad_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["log_area_m2"] = np.log(pd.to_numeric(df["m2"], errors="coerce").clip(lower=1))
    out["emsal"] = _num(df["emsal"]).values
    out["gabari"] = _num(df["gabari"]).values
    out["tapu_hisseli"] = df["tapu_durumu"].astype(str).isin(C.TAPU_HISSELI).astype(int)
    out["kimden_sahibinden"] = df["kimden"].astype(str).isin(C.KIMDEN_OWNER).astype(int)
    imar = df["imar_durumu"].astype(str).str.strip()
    imar = imar.where(imar.isin(C.IMAR_CLASSES), "Diğer")
    for c in C.IMAR_CLASSES:
        out[f"imar_{c}"] = (imar == c).astype(int)
    return out


def all_features(df: pd.DataFrame, x, y, extra=None) -> pd.DataFrame:
    """df must hold the ad columns; x, y are projected coordinates."""
    parts = [ad_features(df).reset_index(drop=True),
             raster_features(x, y), distance_features(x, y, extra)]
    return pd.concat(parts, axis=1)[C.FEATURES]


def boundary():
    if C.BOUNDARY.exists():
        return gpd.read_file(C.BOUNDARY).to_crs(C.CRS_PROJ)
    from shapely.geometry import box
    return gpd.GeoDataFrame(geometry=[box(*C.BBOX)], crs=C.CRS_GEO).to_crs(C.CRS_PROJ)
