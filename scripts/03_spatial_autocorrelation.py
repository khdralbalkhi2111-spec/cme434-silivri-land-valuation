"""Step 3: Global Moran's I and LISA map of land value (log TL/m²)."""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from esda.moran import Moran, Moran_Local  # noqa: E402
from libpysal.weights import KNN  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src.features import boundary  # noqa: E402

g = gpd.read_file(C.PROCESSED / "value_points.gpkg").to_crs(C.CRS_PROJ)
yv = np.log(g[C.TARGET].values)
w = KNN.from_dataframe(g, k=8)
w.transform = "r"

mi = Moran(yv, w, permutations=999)
print(f"Global Moran's I = {mi.I:.3f}  (E[I]={mi.EI:.3f}, z={mi.z_sim:.2f}, p={mi.p_sim:.4f})")

lisa = Moran_Local(yv, w, permutations=999, seed=C.RANDOM_STATE)
labels = {1: "High-High", 2: "Low-High", 3: "Low-Low", 4: "High-Low"}
g["lisa"] = [labels[q] if p < 0.05 else "Not significant" for q, p in zip(lisa.q, lisa.p_sim)]
g["lisa_p"] = lisa.p_sim
g[["listing_id", C.TARGET, "lisa", "lisa_p", "geometry"]].to_file(
    C.OUTPUTS / "lisa_clusters.gpkg", driver="GPKG")

colors = {"High-High": "#d7191c", "Low-Low": "#2c7bb6", "High-Low": "#fdae61",
          "Low-High": "#abd9e9", "Not significant": "#d9d9d9"}
fig, ax = plt.subplots(figsize=(9, 7))
boundary().boundary.plot(ax=ax, color="black", linewidth=0.8)
for lab, col in colors.items():
    s = g[g.lisa == lab]
    if len(s):
        s.plot(ax=ax, color=col, markersize=22, edgecolor="k", linewidth=0.3,
               label=f"{lab} ({len(s)})")
ax.legend(title="LISA (p < 0.05)", loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False)
ax.set_title(f"LISA clusters of land value (TL/m²) – {C.STUDY_AREA}\n"
             f"Global Moran's I = {mi.I:.3f}, p = {mi.p_sim:.3f} (999 permutations, KNN k=8)")
ax.set_axis_off()
fig.tight_layout()
fig.savefig(C.OUTPUTS / "lisa_map.png", dpi=200)

json.dump({"moran_I": mi.I, "expected_I": mi.EI, "z_sim": mi.z_sim, "p_sim": mi.p_sim,
           "weights": "KNN k=8, row-standardised", "variable": "log(unit_tl_m2)",
           "lisa_counts": g["lisa"].value_counts().to_dict()},
          open(C.OUTPUTS / "moran.json", "w"), indent=2)
print(g["lisa"].value_counts().to_string())
