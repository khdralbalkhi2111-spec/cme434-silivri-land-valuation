"""Listing validation and spatial regression dataset construction."""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src import features as F  # noqa: E402

PRIVATE_COLS = ["ilan_no", "url"]


def read_any(file_or_path, name: str | None = None) -> pd.DataFrame:
    """Read CSV or GeoJSON (path or uploaded file object)."""
    name = (name or str(file_or_path)).lower()
    if name.endswith((".geojson", ".json")):
        g = gpd.read_file(file_or_path).to_crs(C.CRS_GEO)
        df = pd.DataFrame(g.drop(columns="geometry"))
        df["longitude"], df["latitude"] = g.geometry.x, g.geometry.y
        return df
    return pd.read_csv(file_or_path, dtype={"ilan_no": str})


def validate_listings(df: pd.DataFrame):
    """Return (clean dataframe, list of human-readable errors)."""
    errors = []
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]
    missing = [c for c in C.REQUIRED_COLS if c not in df.columns]
    if missing:
        return None, [f"Missing columns: {', '.join(missing)}. Use the template "
                      f"data/templates/listings_template.csv"]
    for c in ["m2", "fiyat_tl", "latitude", "longitude"]:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    bad = df[["m2", "fiyat_tl", "latitude", "longitude"]].isna().any(axis=1)
    for i in df.index[bad]:
        errors.append(f"Row {i + 2}: m2, fiyat_tl, latitude and longitude must be numbers")
    bad_vals = (df["m2"] <= 0) | (df["fiyat_tl"] <= 0)
    for i in df.index[bad_vals & ~bad]:
        errors.append(f"Row {i + 2}: m2 and fiyat_tl must be > 0")
    lon0, lat0, lon1, lat1 = C.BBOX
    outside = ~df["longitude"].between(lon0, lon1) | ~df["latitude"].between(lat0, lat1)
    for i in df.index[outside & ~bad]:
        errors.append(f"Row {i + 2}: coordinate ({df.at[i, 'latitude']}, {df.at[i, 'longitude']}) "
                      f"is outside the study area {C.STUDY_AREA}. Check lat/lon order.")
    swapped = df["latitude"].between(lon0, lon1) & df["longitude"].between(lat0, lat1)
    if swapped.any():
        errors.append("Some latitude/longitude values look swapped.")
    df["ilan_tarihi"] = pd.to_datetime(df["ilan_tarihi"], errors="coerce", dayfirst=False)
    for i in df.index[df["ilan_tarihi"].isna()]:
        errors.append(f"Row {i + 2}: ilan_tarihi must be a date (YYYY-MM-DD)")
    dup = df["ilan_no"].astype(str).duplicated(keep="first")
    for i in df.index[dup]:
        errors.append(f"Row {i + 2}: duplicate ilan_no {df.at[i, 'ilan_no']}")
    keep = ~(bad | bad_vals | outside | df["ilan_tarihi"].isna() | dup)
    clean = df[keep].copy()
    clean["ilan_no"] = clean["ilan_no"].astype(str)
    clean[C.TARGET] = clean["fiyat_tl"] / clean["m2"]
    return clean.reset_index(drop=True), errors


def build(df: pd.DataFrame) -> gpd.GeoDataFrame:
    """Add projected coords + all features to clean listings."""
    x, y = F.lonlat_to_xy(df["longitude"].values, df["latitude"].values)
    feats = F.all_features(df, x, y)
    out = df.reset_index(drop=True).copy()
    out["x"], out["y"] = x, y
    # emsal / gabari: replace the raw text with the parsed numeric value
    out = pd.concat([out.drop(columns=[c for c in feats.columns if c in out.columns]), feats], axis=1)
    out["listing_id"] = [f"L{i + 1:04d}" for i in range(len(out))]
    return gpd.GeoDataFrame(out, geometry=gpd.points_from_xy(out.longitude, out.latitude),
                            crs=C.CRS_GEO)


def regression_table(g: gpd.GeoDataFrame, private: bool) -> pd.DataFrame:
    idcol = ["ilan_no"] if private else ["listing_id"]
    cols = idcol + ["latitude", "longitude", "x", "y", C.TARGET] + C.FEATURES
    return pd.DataFrame(g[cols])


def public_points(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Keep only the columns the model needs. URL and İlan No stay out (assignment privacy rule)."""
    cols = ["listing_id", "ilan_tarihi", "imar_durumu", "m2", "fiyat_tl", "emsal", "gabari",
            "tapu_durumu", "kimden", "latitude", "longitude", "x", "y", C.TARGET] + C.FEATURES
    cols = list(dict.fromkeys(c for c in cols if c in g.columns))
    p = g[cols + ["geometry"]].copy()
    p["ilan_tarihi"] = pd.to_datetime(p["ilan_tarihi"]).dt.strftime("%Y-%m-%d")
    return p


def load_training_data() -> pd.DataFrame:
    """Original public dataset + anything uploaded through the app."""
    df = pd.read_csv(C.REGRESSION_PUBLIC)
    up = C.UPLOADS / "uploaded_regression_rows.csv"
    if up.exists():
        df = pd.concat([df, pd.read_csv(up)], ignore_index=True)
    return df


def data_dictionary() -> str:
    lines = ["# Data dictionary: regression_dataset.csv", "",
             f"Study area: {C.STUDY_AREA}. Projected CRS EPSG:{C.CRS_PROJ}. "
             f"Raster features are the mean within a {C.BUFFER_M} m radius of the point.", "",
             "| column | unit | source / description |", "|---|---|---|",
             "| ilan_no / listing_id | - | listing number (private file) / anonymous id (public file) |",
             "| latitude, longitude | degrees WGS84 | parcel centre read from the TKGM Parsel Sorgu map (manual) |",
             f"| x, y | m, EPSG:{C.CRS_PROJ} | projected coordinates |",
             "| unit_tl_m2 | TL/m² | target variable = fiyat_tl / m2 |",
             "| log_area_m2 | ln(m²) | listing: parcel area |",
             "| emsal | ratio | listing: KAKS / emsal (blank = not stated) |",
             "| gabari | m | listing: max building height |",
             "| tapu_hisseli | 0/1 | listing: 1 = Hisseli Tapu |",
             "| kimden_sahibinden | 0/1 | listing: 1 = sold by owner |"]
    for c in C.IMAR_CLASSES:
        lines.append(f"| imar_{c} | 0/1 | listing: imar durumu = {c} (one-hot) |")
    for k, (d, u, s, r, how) in C.RASTER_LAYERS.items():
        lines.append(f"| {k} | {u} | {d}. {s}, {r}, {'buffer mean' if how == 'mean' else 'value at point'} |")
    lines.append(f"| dist_centre_m | m | straight-line distance to Silivri centre {C.CITY_CENTRE} |")
    for k, d in C.OSM_LAYERS.items():
        lines.append(f"| dist_{k}_m | m | distance to nearest {d}, OpenStreetMap (ODbL) |")
    return "\n".join(lines) + "\n"
