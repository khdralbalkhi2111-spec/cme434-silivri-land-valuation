"""Remove duplicate listings and report rows that still need work.

    python tools/clean_listings.py            (works on data/raw/listings_collected.csv)

Exact duplicates  : same İlan No                       -> removed (first kept)
Re-posted listings: same ada+parsel, or same m² + price -> removed (newest kept)
Missing coordinates are only reported. They have to be read from the TKGM Parsel Sorgu map.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

path = Path(sys.argv[1]) if len(sys.argv) > 1 else C.RAW / "listings_collected.csv"
df = pd.read_csv(path, dtype=str)
n0 = len(df)
df = df.drop_duplicates("ilan_no", keep="first")
df = df.sort_values("ilan_tarihi", ascending=False)
removed = []
for keys in (["ada", "parsel"], ["m2", "fiyat_tl"]):
    if set(keys) <= set(df.columns):
        has = df[keys].notna().all(axis=1)
        dup = has & df.duplicated(keys, keep="first")
        removed += [f"{r.ilan_no} (same {' + '.join(keys)} as a newer listing)" for r in df[dup].itertuples()]
        df = df[~dup]
df = df.sort_values("ilan_tarihi")
df.to_csv(path, index=False)
print(f"{n0} rows -> {len(df)} rows ({n0 - len(df)} duplicates removed)")
for r in removed:
    print("  removed", r)
miss = df[df["latitude"].isna() | df["longitude"].isna()]
if len(miss):
    print(f"{len(miss)} rows still need coordinates: " + ", ".join(miss["ilan_no"]))
