"""Step 1 (run once, needs internet): download the Silivri boundary and the
OpenStreetMap layers and store them in data/layers/. The app then works offline.

    python scripts/01_download_osm.py
"""
import sys
from pathlib import Path

import geopandas as gpd
import osmnx as ox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

TAGS = {
    "main_roads": {"highway": ["motorway", "trunk", "primary", "secondary",
                               "motorway_link", "trunk_link", "primary_link"]},
    "transit": {"highway": "bus_stop", "railway": ["station", "halt", "tram_stop"],
                "public_transport": ["station", "stop_position", "platform"]},
    "schools": {"amenity": ["school", "university", "college", "kindergarten"]},
    "hospitals": {"amenity": ["hospital", "clinic"]},
    "parks": {"leisure": ["park", "garden", "playground"]},
    "coast": {"natural": "coastline"},
    "rivers": {"waterway": ["river", "stream", "canal"]},
}

print("Boundary ...")
b = ox.geocode_to_gdf(C.STUDY_AREA)[["geometry"]]
b.to_file(C.BOUNDARY, driver="GPKG")
# 3 km buffer so distances near the border are still correct
area = b.to_crs(C.CRS_PROJ).buffer(3000).to_crs(C.CRS_GEO).union_all()

for name, tags in TAGS.items():
    print(f"{name} ...")
    g = ox.features_from_polygon(area, tags)
    g = g[["geometry"]].reset_index(drop=True)
    g = g[g.geometry.notna() & ~g.geometry.is_empty]
    if name == "coast" and g.empty:   # fallback: use sea polygons' outline
        raise SystemExit("No coastline found - check the boundary")
    g.to_file(C.OSM / f"{name}.gpkg", driver="GPKG")
    print(f"   {len(g)} features")
(C.OSM / "SOURCE.txt").write_text(
    "© OpenStreetMap contributors (ODbL). Downloaded with osmnx via Overpass API.\n", "utf-8")
print("Done ->", C.OSM)
