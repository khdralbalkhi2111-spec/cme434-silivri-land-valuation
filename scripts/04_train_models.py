"""Step 4: tune + compare RF / XGBoost / LightGBM with spatial block CV, SHAP."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402
from src import modeling as M  # noqa: E402
from src.dataset import load_training_data  # noqa: E402

df = load_training_data()
print(f"{len(df)} listings, {len(C.FEATURES)} features, "
      f"{len(np.unique(M.spatial_blocks(df.x, df.y)))} spatial blocks of {C.BLOCK_SIZE_M} m")

table, model, meta, oof = M.train_and_compare(df)
table.to_csv(C.OUTPUTS / "model_tuning_all.csv", index=False)
best_per_model = (table.sort_values("RMSE_TL_m2").groupby("model", as_index=False).first()
                  .sort_values("RMSE_TL_m2"))
best_per_model[["model", "config", "R2", "RMSE_TL_m2", "R2_log", "params"]].to_csv(
    C.OUTPUTS / "model_comparison.csv", index=False)
(C.OUTPUTS / "model_comparison.md").write_text(
    best_per_model[["model", "config", "R2", "RMSE_TL_m2", "R2_log"]]
    .to_markdown(index=False, floatfmt=".3f"), "utf-8")
meta = M.save_model(model, meta)
print(f"\nBest: {meta['model']} {meta['version']}  R2={meta['cv_metrics']['R2']:.3f}  "
      f"RMSE={meta['cv_metrics']['RMSE_TL_m2']:,.0f} TL/m2")
print(best_per_model[["model", "R2", "RMSE_TL_m2"]].to_string(index=False))

# Observed vs predicted (out-of-fold, spatial CV)
fig, ax = plt.subplots(figsize=(5.5, 5.5))
ax.scatter(df[C.TARGET], oof, s=12, alpha=0.6)
lim = [0, max(df[C.TARGET].max(), oof.max()) * 1.05]
ax.plot(lim, lim, "k--", lw=1)
ax.set(xlim=lim, ylim=lim, xlabel="Observed TL/m²", ylabel="Predicted TL/m² (spatial CV)",
       title=f"{meta['model']} – out-of-fold predictions")
fig.tight_layout()
fig.savefig(C.OUTPUTS / "observed_vs_predicted.png", dpi=200)

# SHAP explanation of the best model
X, _ = M.prepare_X(df, meta["medians"])
try:
    import shap
    sv = shap.TreeExplainer(model).shap_values(X)
except Exception as e:  # fallback: built-in TreeSHAP of xgboost / lightgbm
    print("shap package unavailable, using built-in TreeSHAP:", e)
    if meta["model"] == "XGBoost":
        import xgboost as xgb
        sv = model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]
    elif meta["model"] == "LightGBM":
        sv = model.predict(X, pred_contrib=True)[:, :-1]
    else:
        raise
imp = pd.Series(np.abs(sv).mean(0), index=C.FEATURES).sort_values(ascending=False)
imp.to_csv(C.OUTPUTS / "shap_importance.csv", header=["mean_abs_shap"])
try:
    import shap
    plt.figure()
    shap.summary_plot(sv, X, show=False, max_display=20)
    plt.title(f"SHAP – {meta['model']} (impact on log TL/m²)")
    plt.tight_layout()
    plt.savefig(C.OUTPUTS / "shap_summary.png", dpi=200, bbox_inches="tight")
except Exception:
    pass
fig, ax = plt.subplots(figsize=(7, 6))
imp.head(20)[::-1].plot.barh(ax=ax)
ax.set(xlabel="mean |SHAP| (log TL/m²)", title=f"Feature importance – {meta['model']}")
fig.tight_layout()
fig.savefig(C.OUTPUTS / "shap_importance.png", dpi=200)
print("\nTop features:\n" + imp.head(10).round(4).to_string())
