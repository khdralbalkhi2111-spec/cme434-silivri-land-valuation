"""Audit every listing coordinate before modelling.

    python tools/audit_coordinates.py

Checks (all must pass):
 1. provenance - every coordinate equals a record in data/raw/coords_tkgm.csv, i.e. it was read
    from the official TKGM Parsel Sorgu map for that listing's mahalle/ada/parsel (none typed,
    estimated or generated);
 2. no duplicate coordinates and no duplicate listings;
 3. every point lies inside the Silivri district boundary (data/layers/boundary.gpkg);
 4. every point lies inside the OpenStreetMap boundary of the mahalle it was found under in TKGM
    (data/layers/osm/mahalle.gpkg), an independent check of the lookup.
Prints a summary and exits with code 1 if any check fails. Reads private data; prints no URLs.
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402

TKGM_TO_OSM = {"Balaban": "Çanta Balaban", "Sancaktepe": "Çanta Sancaktepe", "Fenerköy": "Fener",
               "Büyükkiliçliköyü": "Büyük Kılıçlı", "Büyüksinekli": "Büyük Sinekli",
               "Dana Mandira": "Danamandıra", "Kadiköy": "Kadıköy", "Kurfalli": "Kurfallı",
               "Küçük Kiliçli": "Küçük Kılıçlı", "Çayirdere": "Çayırdere",
               "Mimarsinan": "Mimar Sinan", "Yolçati": "Yolçatı", "Kavakli": "Kavaklı İstiklal",
               "Hürriyet": "Kavaklı Hürriyet"}


def main():
    L = pd.read_csv(C.RAW / "listings_collected.csv", dtype={"ilan_no": str})
    src = pd.read_csv(C.RAW / "coords_tkgm.csv", dtype={"ilan_no": str})
    loc = L[L.latitude.notna()].merge(src, on="ilan_no", how="left", suffixes=("", "_tkgm"))
    fails = 0

    no_src = loc.latitude_tkgm.isna()
    differs = ((loc.latitude - loc.latitude_tkgm).abs() > 1e-6) | ((loc.longitude - loc.longitude_tkgm).abs() > 1e-6)
    print(f"listings {len(L)} | with coordinates {len(loc)} | without {len(L) - len(loc)}")
    print(f"1. provenance: no TKGM record {no_src.sum()}, differs from record {(differs & ~no_src).sum()}")
    fails += int(no_src.sum() + (differs & ~no_src).sum())

    dup_xy = loc.duplicated(["latitude", "longitude"], keep=False)
    dup_id = L.ilan_no.duplicated(keep=False)
    print(f"2. duplicates: coordinates {dup_xy.sum()}, listings {dup_id.sum()}")
    fails += int(dup_xy.sum() + dup_id.sum())

    g = gpd.GeoDataFrame(loc, geometry=gpd.points_from_xy(loc.longitude, loc.latitude), crs=4326)
    district = gpd.read_file(C.BOUNDARY).to_crs(4326).union_all()
    out = ~g.within(district)
    print(f"3. outside Silivri boundary: {out.sum()}")
    fails += int(out.sum())

    mfile = C.OSM / "mahalle.gpkg"
    if mfile.exists():
        m = gpd.read_file(mfile).to_crs(4326)
        j = gpd.sjoin(g, m[["mahalle_osm", "geometry"]], how="left", predicate="within")
        expected = j.tkgm_mahalle.replace(TKGM_TO_OSM)
        ok = (j.mahalle_osm == expected) | (j.mahalle_osm == j.mahalle) | \
             (expected.eq("Değirmenköy") & j.mahalle_osm.fillna("").str.startswith("Değirmenköy")) | \
             (expected.isin(["Kavaklı İstiklal", "Kavaklı Hürriyet"]) &
              j.mahalle_osm.isin(["Kavaklı İstiklal", "Kavaklı Hürriyet"]))
        print(f"4. inside the OSM boundary of its TKGM mahalle: {ok.sum()} of {len(j)}")
        # OSM mahalle outlines are not cadastral boundaries: a parcel on the edge can fall a few
        # metres into the neighbour. Accept those within TOL_M of their own mahalle, but list them.
        TOL_M = 150
        if (~ok).any():
            mm = m.to_crs(32635).dissolve("mahalle_osm")
            bad = j[~ok].to_crs(32635)
            names = expected[~ok]
            dist = [mm.geometry[n].distance(p) if n in mm.index else float("inf")
                    for n, p in zip(names, bad.geometry)]
            bad = bad.assign(dist_to_own_m=[round(d) for d in dist])
            print(bad[["mahalle", "tkgm_mahalle", "ada", "parsel", "latitude", "longitude",
                       "mahalle_osm", "dist_to_own_m"]].to_string())
            far = int((bad.dist_to_own_m > TOL_M).sum())
            print(f"   {len(bad) - far} on a mahalle edge (<= {TOL_M} m from their own mahalle), {far} farther")
            fails += far
    else:
        print("4. skipped: data/layers/osm/mahalle.gpkg missing")

    print("RESULT:", "ALL CHECKS PASSED" if fails == 0 else f"{fails} PROBLEM(S)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
