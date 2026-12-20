"""Step 2: validate the hand-collected listings, compute features, save datasets.

Input : data/raw/listings.csv            (PRIVATE, from the template)
Output: data/raw/private/...              value_points + regression set WITH ilan_no/url
        data/processed/value_points.(gpkg|shp|geojson|csv), regression_dataset.csv
        (public: no URL, no İlan No), data_dictionary.md
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src import dataset as D  # noqa: E402

if C.DEMO_FLAG.exists():
    print("WARNING: demo data in use (synthetic listings). Replace it before submission.")

raw = D.read_any(C.LISTINGS_PRIVATE)
clean, errors = D.validate_listings(raw)
for e in errors:
    print("  WARN", e)
if clean is None:
    sys.exit(1)
print(f"{len(clean)} valid listings of {len(raw)}; "
      f"dates {clean.ilan_tarihi.min():%Y-%m-%d} .. {clean.ilan_tarihi.max():%Y-%m-%d}")

g = D.build(clean)

priv = C.RAW / "private"
priv.mkdir(exist_ok=True)
gp = g.copy()
gp["ilan_tarihi"] = gp["ilan_tarihi"].dt.strftime("%Y-%m-%d")
gp.to_file(priv / "value_points_private.gpkg", driver="GPKG")
D.regression_table(gp, private=True).to_csv(C.REGRESSION_PRIVATE, index=False)
gp[["listing_id", "ilan_no", "url"]].to_csv(priv / "appendix_listing_references.csv", index=False)

pub = D.public_points(g)
pub.to_file(C.PROCESSED / "value_points.gpkg", driver="GPKG")
pub.to_file(C.PROCESSED / "value_points.geojson", driver="GeoJSON")
# SHP: GDAL shortens names to 10 chars and keeps them unique; use the GPKG for full names
pub.to_file(C.PROCESSED / "value_points.shp", encoding="utf-8")
pub.drop(columns="geometry").to_csv(C.PROCESSED / "value_points.csv", index=False)
D.regression_table(pub, private=False).to_csv(C.REGRESSION_PUBLIC, index=False)
(C.PROCESSED / "data_dictionary.md").write_text(D.data_dictionary(), "utf-8")

print(f"Features: {len(C.FEATURES)}  ->  {C.REGRESSION_PUBLIC}")
print(g[C.TARGET].describe().round(0).to_string())
