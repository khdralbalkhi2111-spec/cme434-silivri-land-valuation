"""Model training, spatial block cross-validation, versioned save / load."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from xgboost import XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as C  # noqa: E402

RS = C.RANDOM_STATE
# Hyper-parameter sets tried for each model (the "tuning" step)
MODEL_GRID = {
    "RandomForest": (RandomForestRegressor, [
        dict(n_estimators=300, max_depth=None, min_samples_leaf=1, max_features=1.0),
        dict(n_estimators=500, max_depth=12, min_samples_leaf=2, max_features=0.5),
        dict(n_estimators=500, max_depth=8, min_samples_leaf=4, max_features=0.33),
    ]),
    "XGBoost": (XGBRegressor, [
        dict(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8),
        dict(n_estimators=600, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.7),
        dict(n_estimators=400, max_depth=6, learning_rate=0.05, subsample=0.7, colsample_bytree=0.6,
             min_child_weight=3),
    ]),
    "LightGBM": (LGBMRegressor, [
        dict(n_estimators=300, num_leaves=15, learning_rate=0.05, subsample=0.8,
             subsample_freq=1, colsample_bytree=0.8, min_child_samples=10),
        dict(n_estimators=600, num_leaves=7, learning_rate=0.03, subsample=0.8,
             subsample_freq=1, colsample_bytree=0.7, min_child_samples=15),
        dict(n_estimators=400, num_leaves=31, learning_rate=0.05, subsample=0.7,
             subsample_freq=1, colsample_bytree=0.6, min_child_samples=20),
    ]),
}


def make_model(name, params):
    cls = MODEL_GRID[name][0]
    extra = {"random_state": RS}
    if name == "RandomForest":
        extra["n_jobs"] = -1
    if name == "LightGBM":
        extra["verbose"] = -1
    return cls(**params, **extra)


def spatial_blocks(x, y, size=C.BLOCK_SIZE_M):
    bx = np.floor(np.asarray(x) / size).astype(int)
    by = np.floor(np.asarray(y) / size).astype(int)
    return pd.factorize(pd.Series(bx).astype(str) + "_" + pd.Series(by).astype(str))[0]


def prepare_X(df, medians=None):
    X = df[C.FEATURES].astype("float64")
    if medians is None:
        medians = X.median(numeric_only=True).fillna(0).to_dict()
    return X.fillna(medians), medians


def spatial_cv(name, params, X, y_log, groups):
    """Spatial block CV. Model learns log(TL/m²); metrics are in TL/m²."""
    k = min(C.N_FOLDS, len(np.unique(groups)))
    pred = np.zeros(len(y_log))
    for tr, te in GroupKFold(n_splits=k).split(X, y_log, groups):
        m = make_model(name, params).fit(X.iloc[tr], y_log[tr])
        pred[te] = m.predict(X.iloc[te])
    y, p = np.exp(y_log), np.exp(pred)
    return {"R2": r2_score(y, p), "RMSE_TL_m2": float(np.sqrt(mean_squared_error(y, p))),
            "R2_log": r2_score(y_log, pred)}, p


def train_and_compare(df: pd.DataFrame, log=print):
    """Tune every model with spatial CV, return results table and fitted best model."""
    X, medians = prepare_X(df)
    y_log = np.log(df[C.TARGET].values)
    groups = spatial_blocks(df["x"], df["y"])
    rows, best = [], None
    for name, (_, grid) in MODEL_GRID.items():
        for i, params in enumerate(grid):
            met, oof = spatial_cv(name, params, X, y_log, groups)
            rows.append({"model": name, "config": i, "params": json.dumps(params), **met})
            log(f"{name:12s} cfg{i}  R2={met['R2']:.3f}  RMSE={met['RMSE_TL_m2']:,.0f} TL/m2")
            if best is None or met["RMSE_TL_m2"] < best[2]["RMSE_TL_m2"]:
                best = (name, params, met, oof)
    table = pd.DataFrame(rows)
    name, params, met, oof = best
    model = make_model(name, params).fit(X, y_log)
    meta = {"model": name, "params": params, "cv_metrics": met, "n_train": int(len(df)),
            "n_blocks": int(len(np.unique(groups))), "features": C.FEATURES,
            "medians": medians, "trained_at": datetime.now().isoformat(timespec="seconds")}
    return table, model, meta, oof


# ----------------------------------------------------------- versioned storage
def _registry():
    p = C.MODELS / "registry.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {"current": None, "versions": []}


def save_model(model, meta):
    reg = _registry()
    v = len(reg["versions"]) + 1
    meta = {**meta, "version": f"v{v:03d}"}
    joblib.dump(model, C.MODELS / f"model_{meta['version']}.joblib")
    (C.MODELS / f"model_{meta['version']}.json").write_text(json.dumps(meta, indent=2), "utf-8")
    reg["versions"].append({k: meta[k] for k in ("version", "model", "trained_at", "n_train", "cv_metrics")})
    reg["current"] = meta["version"]
    (C.MODELS / "registry.json").write_text(json.dumps(reg, indent=2), "utf-8")
    return meta


def load_model(version=None):
    reg = _registry()
    version = version or reg["current"]
    if version is None:
        raise FileNotFoundError("No trained model. Run scripts/04_train_models.py")
    model = joblib.load(C.MODELS / f"model_{version}.joblib")
    meta = json.loads((C.MODELS / f"model_{version}.json").read_text("utf-8"))
    return model, meta


def registry():
    return _registry()


def predict_tl_m2(model, meta, feats: pd.DataFrame):
    X, _ = prepare_X(feats, meta["medians"])
    return np.exp(model.predict(X))
