"""Step 5: predict land value (TL/m²) over the whole district on a regular grid."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src import grid as G  # noqa: E402
from src import modeling as M  # noqa: E402
from src.dataset import load_training_data  # noqa: E402

model, meta = M.load_model()
base = G.base_features(rebuild=True)
parcel = G.default_parcel(load_training_data())
print(f"{len(base):,} grid cells of ~{C.GRID_RES_M} m; typical parcel: {parcel}")

pred = G.predict(model, meta, parcel, base)
pred.to_parquet(C.PROCESSED / "grid_prediction.parquet")
pred.to_csv(C.OUTPUTS / "grid_prediction.csv", index=False)
G.save_geotiff(pred, C.OUTPUTS / "land_value_tl_m2.tif", "pred_tl_m2")
G.save_geotiff(pred, C.OUTPUTS / "price_index.tif", "price_index")
G.map_figure(pred, C.OUTPUTS / "land_value_map.png",
             f"Predicted land value – {C.STUDY_AREA} ({meta['model']} {meta['version']})",
             "pred_tl_m2", "TL/m²")
G.map_figure(pred, C.OUTPUTS / "price_index_map.png",
             f"Land price index (study-area median = 100) – {C.STUDY_AREA}")
print(pred["pred_tl_m2"].describe().round(0).to_string())
