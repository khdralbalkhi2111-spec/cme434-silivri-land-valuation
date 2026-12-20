"""Prediction grid over the study area, price index and map rendering."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import rasterio  # noqa: E402
import shapely  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src import features as F  # noqa: E402
from src import modeling as M  # noqa: E402

GRID_FEATS = C.PROCESSED / "grid_features.parquet"
CMAP = "RdYlGn_r"


def grid_definition():
    """Regular lon/lat grid (≈GRID_RES_M) clipped to the district boundary."""
    b = F.boundary().to_crs(C.CRS_GEO)
    lon0, lat0, lon1, lat1 = b.total_bounds
    dlat = C.GRID_RES_M / 111_320
    dlon = C.GRID_RES_M / (111_320 * np.cos(np.radians((lat0 + lat1) / 2)))
    lons = np.arange(lon0 + dlon / 2, lon1, dlon)
    lats = np.arange(lat1 - dlat / 2, lat0, -dlat)
    LON, LAT = np.meshgrid(lons, lats)
    inside = shapely.contains_xy(b.union_all(), LON, LAT)
    transform = from_origin(lon0, lat1, dlon, dlat)
    return LON, LAT, inside, transform


def default_parcel(train: pd.DataFrame | None = None) -> dict:
    d = {"imar_durumu": "Konut", "m2": 500.0, "emsal": 0.30, "gabari": 6.5,
         "tapu_durumu": "Müstakil Tapulu", "kimden": "Emlak Ofisinden"}
    if train is not None and len(train):
        d["m2"] = float(np.exp(train["log_area_m2"].median()))
        d["emsal"] = float(train["emsal"].median())
        d["gabari"] = float(train["gabari"].median())
    return d


def base_features(rebuild=False) -> pd.DataFrame:
    """Location features of every grid cell (cached, since they never change)."""
    if GRID_FEATS.exists() and not rebuild:
        return pd.read_parquet(GRID_FEATS)
    LON, LAT, inside, _ = grid_definition()
    r, c = np.nonzero(inside)
    lon, lat = LON[r, c], LAT[r, c]
    x, y = F.lonlat_to_xy(lon, lat)
    df = pd.DataFrame({"row": r, "col": c, "lon": lon, "lat": lat, "x": x, "y": y})
    df = pd.concat([df, F.raster_features(x, y), F.distance_features(x, y)], axis=1)
    df.to_parquet(GRID_FEATS)
    return df


def predict(model, meta, parcel: dict, base: pd.DataFrame | None = None, extra=None):
    """Predict TL/m² for every cell for a given 'typical parcel'."""
    base = base_features() if base is None else base
    if extra:  # scenario: recompute only distance columns
        dist = F.distance_features(base.x.values, base.y.values, extra)
        base = base.copy()
        base[dist.columns] = dist.values
    ad = F.ad_features(pd.DataFrame([parcel] * len(base)))
    feats = pd.concat([ad.reset_index(drop=True), base.reset_index(drop=True)], axis=1)
    out = base[["row", "col", "lon", "lat"]].copy()
    out["pred_tl_m2"] = M.predict_tl_m2(model, meta, feats)
    out["price_index"] = 100 * out["pred_tl_m2"] / out["pred_tl_m2"].median()
    out["value_class"] = pd.cut(out["price_index"], [0, 70, 90, 110, 130, np.inf],
                                labels=["Very low", "Low", "Average", "High", "Very high"])
    return out


def to_array(pred: pd.DataFrame, col="price_index"):
    LON, _, _, transform = grid_definition()
    arr = np.full(LON.shape, np.nan, "float32")
    arr[pred.row.values, pred.col.values] = pred[col].values
    return arr, transform


def save_geotiff(pred, path, col="pred_tl_m2"):
    arr, t = to_array(pred, col)
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1],
                       count=1, dtype="float32", crs=f"EPSG:{C.CRS_GEO}", transform=t,
                       nodata=np.nan, compress="deflate") as dst:
        dst.write(arr, 1)


def overlay_png(pred, path, col="price_index", vmin=None, vmax=None, cmap=CMAP):
    """Transparent PNG for a Leaflet ImageOverlay. Returns (bounds, vmin, vmax)."""
    arr, t = to_array(pred, col)
    vmin = np.nanpercentile(arr, 2) if vmin is None else vmin
    vmax = np.nanpercentile(arr, 98) if vmax is None else vmax
    rgba = plt.get_cmap(cmap)((arr - vmin) / max(vmax - vmin, 1e-9))
    rgba[..., 3] = np.where(np.isnan(arr), 0, 0.75)
    plt.imsave(path, rgba)
    lon0, lat1 = t.c, t.f
    lon1, lat0 = lon0 + t.a * arr.shape[1], lat1 + t.e * arr.shape[0]
    return [[lat0, lon0], [lat1, lon1]], float(vmin), float(vmax)


def map_figure(pred, path, title, col="price_index", label="Price index (median = 100)"):
    arr, t = to_array(pred, col)
    ext = [t.c, t.c + t.a * arr.shape[1], t.f + t.e * arr.shape[0], t.f]
    fig, ax = plt.subplots(figsize=(10, 7))
    im = ax.imshow(arr, extent=ext, cmap=CMAP, vmin=np.nanpercentile(arr, 2),
                   vmax=np.nanpercentile(arr, 98))
    F.boundary().to_crs(C.CRS_GEO).boundary.plot(ax=ax, color="k", lw=0.8)
    fig.colorbar(im, ax=ax, shrink=0.7, label=label)
    ax.set(title=title, xlabel="Longitude", ylabel="Latitude")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
