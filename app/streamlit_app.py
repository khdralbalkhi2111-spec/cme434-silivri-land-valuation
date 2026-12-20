"""Silivri Land Value Decision Support System (Streamlit + Leaflet/Folium).

Run:  streamlit run app/streamlit_app.py
Everything (features, model, retraining, maps) runs on this backend from local
files. No GEE / Google Maps / external data API is called while the app runs.
"""
import io
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import branca.colormap as bcm
import folium
import geopandas as gpd
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from shapely.geometry import Point
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402
from src import dataset as D  # noqa: E402
from src import features as F  # noqa: E402
from src import grid as G  # noqa: E402
from src import modeling as M  # noqa: E402

st.set_page_config(page_title="Silivri Land Value DSS", page_icon="🗺️", layout="wide")
PALETTE = [matplotlib.colors.to_hex(plt.get_cmap(G.CMAP)(i)) for i in np.linspace(0, 1, 9)]
CLASS_COLORS = {"Underpriced": "#1a9641", "Fair": "#fdae61", "Overpriced": "#d7191c"}
UPLOAD_ROWS = C.UPLOADS / "uploaded_regression_rows.csv"
UPLOAD_POINTS = C.UPLOADS / "uploaded_points.csv"


# ============================================================== header (every page)
def header():
    st.markdown(f"### {C.PROJECT_TITLE}")
    st.markdown(f"**Study area:** {C.STUDY_AREA} &nbsp;|&nbsp; **Course:** {C.COURSE}  \n"
                f"**Group members:** {C.members_line()}  \n**Supervisor:** {C.SUPERVISOR}")
    st.warning(C.DISCLAIMER)
    if C.DEMO_FLAG.exists():
        st.error("Demo mode: the listings and layers are synthetic test data, not real Silivri data.")


# ============================================================== data / model loading
@st.cache_resource
def get_model(version):
    return M.load_model(version)


def current():
    return get_model(M.registry()["current"])


@st.cache_data
def get_base(stamp):
    return G.base_features()


def base_stamp():
    return G.GRID_FEATS.stat().st_mtime if G.GRID_FEATS.exists() else 0


@st.cache_data
def grid_pred(version, parcel_items, stamp):
    model, meta = get_model(version)
    return G.predict(model, meta, dict(parcel_items), get_base(stamp))


def load_listings():
    pts = pd.read_csv(C.PROCESSED / "value_points.csv")
    if UPLOAD_POINTS.exists():
        pts = pd.concat([pts, pd.read_csv(UPLOAD_POINTS)], ignore_index=True)
    return pts


def label_price(ratio):
    return np.where(ratio < 1 - C.FAIR_BAND, "Underpriced",
                    np.where(ratio > 1 + C.FAIR_BAND, "Overpriced", "Fair"))


@st.cache_data
def listing_predictions(version, n_rows):
    model, meta = get_model(version)
    pts = load_listings()
    pts["pred_tl_m2"] = M.predict_tl_m2(model, meta, pts)
    pts["predicted_price_tl"] = pts["pred_tl_m2"] * pts["m2"]
    pts["asking_vs_pred"] = pts[C.TARGET] / pts["pred_tl_m2"]
    pts["value_class"] = label_price(pts["asking_vs_pred"])
    return pts


def point_value(lat, lon, parcel, extra=None):
    model, meta = current()
    x, y = F.lonlat_to_xy([lon], [lat])
    feats = F.all_features(pd.DataFrame([parcel]), x, y, extra)
    return float(M.predict_tl_m2(model, meta, feats)[0]), feats


# ============================================================== map helpers
def base_map(basemap, zoom=11, center=None):
    center = center or [C.CITY_CENTRE[1] + 0.06, C.CITY_CENTRE[0]]
    m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True)
    if basemap:
        folium.TileLayer("OpenStreetMap", name="OSM basemap (optional, online)").add_to(m)
    folium.GeoJson(F.boundary().to_crs(C.CRS_GEO).__geo_interface__, name="Silivri boundary",
                   style_function=lambda _: {"fill": False, "color": "#333", "weight": 2}).add_to(m)
    return m


def add_overlay(m, pred, col, caption, name):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        bounds, vmin, vmax = G.overlay_png(pred, tmp.name, col)
    folium.raster_layers.ImageOverlay(tmp.name, bounds=bounds, name=name, opacity=0.8).add_to(m)
    # five rounded ticks only: with one tick per palette colour the labels overlap
    step = 10.0 ** (int(np.floor(np.log10(max(vmax - vmin, 1e-6)))) - 1)
    ticks = sorted({round(round(v / step) * step, 6) for v in np.linspace(vmin, vmax, 5)})
    cm = bcm.LinearColormap(PALETTE, vmin=vmin, vmax=vmax, caption=caption, tick_labels=ticks)
    cm.add_to(m)


def add_listings(m, pts, name="Listings"):
    fg = folium.FeatureGroup(name=name)
    for r in pts.itertuples():
        html = (f"<b>{r.listing_id}</b><br>İmar: {r.imar_durumu}<br>{r.m2:,.0f} m²<br>"
                f"Asking: {r.fiyat_tl:,.0f} TL ({r.unit_tl_m2:,.0f} TL/m²)<br>"
                f"Predicted: {r.pred_tl_m2:,.0f} TL/m²<br><b>{r.value_class}</b>")
        folium.CircleMarker([r.latitude, r.longitude], radius=5, weight=1, color="#222",
                            fill=True, fill_opacity=0.9, fill_color=CLASS_COLORS[r.value_class],
                            popup=folium.Popup(html, max_width=250),
                            tooltip=f"{r.listing_id}: {r.value_class}").add_to(fg)
    fg.add_to(m)


def parcel_inputs(prefix, defaults):
    c1, c2, c3 = st.columns(3)
    imar = c1.selectbox("İmar durumu", C.IMAR_CLASSES,
                        index=C.IMAR_CLASSES.index(defaults["imar_durumu"]), key=prefix + "imar")
    m2 = c2.number_input("Area (m²)", 50.0, 500000.0, float(round(defaults["m2"])), 50.0, key=prefix + "m2")
    tapu = c3.selectbox("Tapu durumu", ["Müstakil Tapulu", "Hisseli Tapu"], key=prefix + "tapu")
    c4, c5 = st.columns(2)
    emsal = c4.number_input("Emsal (KAKS)", 0.0, 5.0, float(np.nan_to_num(defaults["emsal"], nan=0.3)),
                            0.05, key=prefix + "emsal")
    gabari = c5.number_input("Gabari (m)", 0.0, 60.0, float(np.nan_to_num(defaults["gabari"], nan=6.5)),
                             0.5, key=prefix + "gab")
    return {"imar_durumu": imar, "m2": m2, "emsal": emsal, "gabari": gabari,
            "tapu_durumu": tapu, "kimden": "Emlak Ofisinden"}


# ============================================================== app
header()
try:
    model, meta = current()
except FileNotFoundError:
    st.error("No trained model found. Run the scripts in /scripts first (see README).")
    st.stop()

version = meta["version"]
train = D.load_training_data()
defaults = G.default_parcel(train)

with st.sidebar:
    st.header("Typical parcel for the map")
    st.caption("Used for the value map, index map and clicked points.")
    imar_sb = st.selectbox("İmar durumu", C.IMAR_CLASSES, index=0)
    m2_sb = st.number_input("Area (m²)", 50.0, 500000.0, float(round(defaults["m2"])), 50.0)
    emsal_sb = st.number_input("Emsal", 0.0, 5.0, float(round(defaults["emsal"], 2)), 0.05)
    gabari_sb = st.number_input("Gabari (m)", 0.0, 60.0, float(defaults["gabari"]), 0.5)
    parcel = {"imar_durumu": imar_sb, "m2": m2_sb, "emsal": emsal_sb, "gabari": gabari_sb,
              "tapu_durumu": "Müstakil Tapulu", "kimden": "Emlak Ofisinden"}
    basemap = st.toggle("Online basemap (optional)", value=False,
                        help="The system works without it; all data are served by this backend.")
    st.divider()
    st.markdown(f"**Model:** {meta['model']} `{version}`  \n**Trained:** {meta['trained_at']}  \n"
                f"**Spatial-CV R²:** {meta['cv_metrics']['R2']:.3f}  \n"
                f"**RMSE:** {meta['cv_metrics']['RMSE_TL_m2']:,.0f} TL/m²  \n"
                f"**Training listings:** {meta['n_train']}")

stamp = base_stamp()
pred = grid_pred(version, tuple(sorted(parcel.items())), stamp)
pts = listing_predictions(version, len(load_listings()))

tabs = st.tabs(["🗺️ Value map", "⚖️ Fair-price check", "🔎 Search", "🎛️ Filter",
                "🧪 Scenarios", "📈 Price index", "⬆️ Upload & update", "⬇️ Download", "ℹ️ About"])

# ---------------------------------------------------------------- 1 value map
with tabs[0]:
    st.subheader("Predicted land value: click anywhere on the map or on a listing")
    m = base_map(basemap)
    add_overlay(m, pred, "pred_tl_m2", "Predicted TL/m² (typical parcel)", "Predicted value")
    add_listings(m, pts)
    folium.LayerControl().add_to(m)
    out = st_folium(m, height=560, use_container_width=True, key="map1",
                    returned_objects=["last_clicked", "last_object_clicked"])
    click = (out or {}).get("last_object_clicked") or (out or {}).get("last_clicked")
    if click:
        lat, lon = click["lat"], click["lng"]
        v, feats = point_value(lat, lon, parcel)
        idx = 100 * v / pred["pred_tl_m2"].median()
        c1, c2, c3 = st.columns(3)
        c1.metric("Predicted (TL/m²)", f"{v:,.0f}")
        c2.metric(f"Total for {parcel['m2']:,.0f} m² (TL)", f"{v * parcel['m2']:,.0f}")
        c3.metric("Price index", f"{idx:.0f}", help="Study-area median = 100")
        d = np.hypot(pts.latitude - lat, (pts.longitude - lon) * np.cos(np.radians(lat)))
        near = pts.loc[d.idxmin()]
        if d.min() < 0.0005:
            st.markdown("**Selected listing**")
        else:
            st.markdown(f"**Nearest listing** (~{d.min() * 111_000:,.0f} m away)")
        st.dataframe(near[["listing_id", "ilan_tarihi", "imar_durumu", "m2", "fiyat_tl", C.TARGET,
                           "pred_tl_m2", "value_class"]].to_frame().T, hide_index=True)
        with st.expander("Location features computed locally for this point"):
            st.dataframe(feats[C.RS_FEATURES + C.DIST_FEATURES].T.rename(columns={0: "value"}))

# ---------------------------------------------------------------- 2 fair price
with tabs[1]:
    st.subheader("Is the asking price fair?")
    mode = st.radio("Parcel", ["Select an existing listing", "Enter a new listing"], horizontal=True)
    if mode.startswith("Select"):
        lid = st.selectbox("Listing", pts.listing_id)
        r = pts.set_index("listing_id").loc[lid]
        lat, lon, asking = r.latitude, r.longitude, r.fiyat_tl
        p = {k: r[k] for k in ["imar_durumu", "m2", "emsal", "gabari", "tapu_durumu", "kimden"]}
    else:
        c1, c2, c3 = st.columns(3)
        lat = c1.number_input("Latitude", C.BBOX[1], C.BBOX[3], 41.09, 0.0005, format="%.5f")
        lon = c2.number_input("Longitude", C.BBOX[0], C.BBOX[2], 28.24, 0.0005, format="%.5f")
        asking = c3.number_input("Asking price (TL)", 0.0, 1e10, 3_000_000.0, 50_000.0)
        p = parcel_inputs("fp_", defaults)
    v, _ = point_value(lat, lon, p)
    ratio = (asking / p["m2"]) / v
    lab = str(label_price(np.array([ratio]))[0])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Asking (TL/m²)", f"{asking / p['m2']:,.0f}")
    c2.metric("Predicted (TL/m²)", f"{v:,.0f}")
    c3.metric("Fair total price (TL)", f"{v * p['m2']:,.0f}")
    c4.metric("Asking vs predicted", f"{(ratio - 1) * 100:+.0f} %")
    color = CLASS_COLORS[lab]
    st.markdown(f"<h3 style='color:{color}'>Verdict: {lab}</h3>"
                f"(fair band = ±{C.FAIR_BAND:.0%} around the predicted value; model RMSE "
                f"{meta['cv_metrics']['RMSE_TL_m2']:,.0f} TL/m²)", unsafe_allow_html=True)
    m = base_map(basemap, 14, [lat, lon])
    folium.Marker([lat, lon], tooltip=lab, icon=folium.Icon(color="red")).add_to(m)
    st_folium(m, height=320, use_container_width=True, key="map_fp", returned_objects=[])

# ---------------------------------------------------------------- 3 search
with tabs[2]:
    st.subheader("Search listings by budget, area and imar")
    c1, c2, c3 = st.columns(3)
    budget = c1.number_input("Max budget (TL)", 0.0, 1e10, float(pts.fiyat_tl.quantile(.6)), 100_000.0)
    amin, amax = c2.slider("Area (m²)", 0, int(pts.m2.max()), (0, int(pts.m2.quantile(.95))))
    imars = c3.multiselect("İmar durumu", C.IMAR_CLASSES, default=["Konut", "Villa", "Konut + Ticari"])
    res = pts[(pts.fiyat_tl <= budget) & pts.m2.between(amin, amax) & pts.imar_durumu.isin(imars)]
    res = res.sort_values("asking_vs_pred")
    st.write(f"**{len(res)}** listings found, sorted by best value (lowest asking / predicted first).")
    top = res.head(st.slider("Show best", 5, 50, 10))
    m = base_map(basemap)
    add_listings(m, top, "Best-value listings")
    for i, r in enumerate(top.itertuples(), 1):
        folium.Marker([r.latitude, r.longitude], icon=folium.DivIcon(
            html=f"<div style='font-weight:bold;font-size:12px;color:#000'>{i}</div>")).add_to(m)
    st_folium(m, height=450, use_container_width=True, key="map_search", returned_objects=[])
    st.dataframe(top[["listing_id", "imar_durumu", "m2", "fiyat_tl", C.TARGET, "pred_tl_m2",
                      "asking_vs_pred", "value_class"]], hide_index=True)

# ---------------------------------------------------------------- 4 filter
with tabs[3]:
    st.subheader("Filter and visualise by imar durumu and value class")
    c1, c2 = st.columns(2)
    fi = c1.multiselect("İmar durumu ", C.IMAR_CLASSES, default=C.IMAR_CLASSES)
    fc = c2.multiselect("Listing value class", list(CLASS_COLORS), default=list(CLASS_COLORS))
    gc = st.multiselect("Show grid cells of value class", list(pred.value_class.cat.categories),
                        default=list(pred.value_class.cat.categories))
    sel = pts[pts.imar_durumu.isin(fi) & pts.value_class.isin(fc)]
    gsel = pred.copy()
    gsel.loc[~gsel.value_class.isin(gc), "pred_tl_m2"] = np.nan
    m = base_map(basemap)
    if gsel.pred_tl_m2.notna().any():
        add_overlay(m, gsel.dropna(subset=["pred_tl_m2"]), "pred_tl_m2", "Predicted TL/m²", "Grid")
    add_listings(m, sel)
    st_folium(m, height=450, use_container_width=True, key="map_filter", returned_objects=[])
    c1, c2 = st.columns(2)
    c1.bar_chart(sel.groupby("imar_durumu")[C.TARGET].median().rename("median asking TL/m²"))
    c2.bar_chart(sel.value_class.value_counts())

# ---------------------------------------------------------------- 5 scenarios
with tabs[4]:
    st.subheader("What-if scenarios")
    kind = st.radio("Scenario", ["Change emsal", "Add a new metro / transit station",
                                 "Add a new park"], horizontal=True)
    if kind == "Change emsal":
        new_emsal = st.slider("New emsal for the typical parcel", 0.05, 3.0,
                              float(min(3.0, parcel["emsal"] + 0.3)), 0.05)
        scen = G.predict(model, meta, {**parcel, "emsal": new_emsal}, get_base(stamp))
        st.caption(f"Base emsal {parcel['emsal']:.2f} → {new_emsal:.2f}")
    else:
        layer = "transit" if "metro" in kind else "parks"
        st.caption("Pick the location (click the small map, or type coordinates).")
        pm = base_map(basemap)
        clk = st_folium(pm, height=300, use_container_width=True, key="map_pick",
                        returned_objects=["last_clicked"]) or {}
        c = clk.get("last_clicked") or {"lat": 41.15, "lng": 28.20}
        c1, c2 = st.columns(2)
        slat = c1.number_input("Latitude ", C.BBOX[1], C.BBOX[3], float(c["lat"]), format="%.5f")
        slon = c2.number_input("Longitude ", C.BBOX[0], C.BBOX[2], float(c["lng"]), format="%.5f")
        sx, sy = F.lonlat_to_xy(slon, slat)
        extra = {layer: [Point(float(sx), float(sy))]}
        scen = G.predict(model, meta, parcel, get_base(stamp), extra=extra)
    diff = pred[["row", "col", "lon", "lat"]].copy()
    diff["change_pct"] = 100 * (scen.pred_tl_m2.values / pred.pred_tl_m2.values - 1)
    c1, c2, c3 = st.columns(3)
    c1.metric("Mean change", f"{diff.change_pct.mean():+.2f} %")
    c2.metric("Max change", f"{diff.change_pct.max():+.2f} %")
    c3.metric("Cells changed > 1 %", f"{(diff.change_pct.abs() > 1).sum():,}")
    m = base_map(basemap)
    if diff.change_pct.abs().max() > 1e-6:
        add_overlay(m, diff, "change_pct", "Change in predicted value (%)", "Change")
    if kind != "Change emsal":
        folium.Marker([slat, slon], tooltip="New " + layer, icon=folium.Icon(color="blue")).add_to(m)
    st_folium(m, height=450, use_container_width=True, key="map_scen", returned_objects=[])

# ---------------------------------------------------------------- 6 price index
with tabs[5]:
    st.subheader("Land price index map (study-area median = 100)")
    m = base_map(basemap)
    add_overlay(m, pred, "price_index", "Price index (median = 100)", "Price index")
    folium.LayerControl().add_to(m)
    st_folium(m, height=520, use_container_width=True, key="map_index", returned_objects=[])
    st.markdown("Legend classes: below 70 very low, 70 to 90 low, 90 to 110 average, "
                "110 to 130 high, above 130 very high.")
    st.dataframe(pred.groupby("value_class", observed=True)
                 .agg(cells=("price_index", "size"), mean_index=("price_index", "mean"),
                      mean_tl_m2=("pred_tl_m2", "mean")).round(1))

# ---------------------------------------------------------------- 7 upload & update
with tabs[6]:
    st.subheader("Upload new data and update the model")
    st.markdown("**1. New listings (labels).** CSV or GeoJSON in the template format.")
    tpl = (C.DATA / "templates" / "listings_template.csv").read_bytes()
    st.download_button("Download listing template", tpl, "listings_template.csv", "text/csv")
    up = st.file_uploader("Listings file", type=["csv", "geojson", "json"], key="up_list")
    if up is not None:
        try:
            raw = D.read_any(up, up.name)
            clean, errs = D.validate_listings(raw)
        except Exception as e:
            clean, errs = None, [f"Could not read the file: {e}"]
        for e in errs:
            st.error(e)
        if clean is not None and len(clean):
            st.success(f"{len(clean)} valid rows of {len(raw)}.")
            if st.button("Add these listings"):
                g = D.build(clean)
                n0 = len(pd.read_csv(UPLOAD_POINTS)) if UPLOAD_POINTS.exists() else 0
                g["listing_id"] = [f"U{n0 + i + 1:04d}" for i in range(len(g))]
                pub = D.public_points(g).drop(columns="geometry")
                rows = D.regression_table(D.public_points(g), private=False)
                pub.to_csv(UPLOAD_POINTS, mode="a", header=not UPLOAD_POINTS.exists(), index=False)
                rows.to_csv(UPLOAD_ROWS, mode="a", header=not UPLOAD_ROWS.exists(), index=False)
                st.cache_data.clear()
                st.success(f"Added {len(g)} listings. Now retrain the model below.")

    st.markdown("**2. Feature data.** A GeoJSON or CSV of new features, such as new schools or a new road.")
    c1, c2 = st.columns(2)
    lay = c1.selectbox("Layer", list(C.OSM_LAYERS))
    how = c2.radio("Mode", ["Append", "Replace"], horizontal=True)
    upf = st.file_uploader("Feature file (GeoJSON, or CSV with latitude/longitude)",
                           type=["geojson", "json", "csv"], key="up_feat")
    if upf is not None and st.button("Save feature layer"):
        try:
            if upf.name.lower().endswith(".csv"):
                d = pd.read_csv(upf)
                if not {"latitude", "longitude"} <= set(d.columns):
                    raise ValueError("CSV must have latitude and longitude columns")
                newg = gpd.GeoDataFrame(geometry=gpd.points_from_xy(d.longitude, d.latitude),
                                        crs=C.CRS_GEO)
            else:
                newg = gpd.read_file(upf)
                newg = newg.set_crs(C.CRS_GEO) if newg.crs is None else newg.to_crs(C.CRS_GEO)
            newg = newg[newg.geometry.notna() & ~newg.geometry.is_empty][["geometry"]]
            if newg.empty:
                raise ValueError("no valid geometries")
            lon0, lat0, lon1, lat1 = newg.total_bounds
            if lon1 < C.BBOX[0] - .2 or lon0 > C.BBOX[2] + .2 or lat1 < C.BBOX[1] - .2 or lat0 > C.BBOX[3] + .2:
                raise ValueError("features are far outside the study area; check the coordinates and CRS")
            path = C.OSM / f"{lay}.gpkg"
            if how == "Append" and path.exists():
                newg = pd.concat([gpd.read_file(path).to_crs(C.CRS_GEO)[["geometry"]], newg])
            gpd.GeoDataFrame(newg, crs=C.CRS_GEO).to_file(path, driver="GPKG")
            F.clear_caches()
            G.base_features(rebuild=True)
            st.cache_data.clear()
            st.success(f"Layer '{lay}' now has {len(newg)} features. Grid features recomputed; "
                       "retrain the model to use them for training too.")
        except Exception as e:
            st.error(f"Feature upload rejected: {e}")

    st.markdown("**3. Update the trained model**")
    st.write(f"Training listings available: **{len(train)}** "
             f"(model {version} was trained on {meta['n_train']}).")
    if st.button("🔁 Retrain, predict again and compare", type="primary"):
        with st.spinner("Recomputing features, tuning 3 models with spatial CV ..."):
            df = train.copy()
            loc = pd.concat([F.raster_features(df.x.values, df.y.values),
                             F.distance_features(df.x.values, df.y.values)], axis=1)
            df[loc.columns] = loc.values
            table, new_model, new_meta, _ = M.train_and_compare(df, log=lambda *_: None)
            new_meta = M.save_model(new_model, new_meta)
            get_model.clear()
            st.cache_data.clear()
            new_pred = G.predict(new_model, new_meta, parcel, G.base_features())
            new_pred.to_parquet(C.PROCESSED / "grid_prediction.parquet")
        st.success(f"New model {new_meta['version']} ({new_meta['model']}) trained "
                   f"{new_meta['trained_at']}.")
        cmp = pd.DataFrame([{"version": version, "model": meta["model"], "trained_at": meta["trained_at"],
                             "n_train": meta["n_train"], **meta["cv_metrics"]},
                            {"version": new_meta["version"], "model": new_meta["model"],
                             "trained_at": new_meta["trained_at"], "n_train": new_meta["n_train"],
                             **new_meta["cv_metrics"]}])
        st.markdown("**Accuracy before / after (spatial block CV)**")
        st.dataframe(cmp, hide_index=True)
        ch = new_pred[["row", "col", "lon", "lat"]].copy()
        ch["change_pct"] = 100 * (new_pred.pred_tl_m2.values / pred.pred_tl_m2.values - 1)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Updated price index**")
            m = base_map(basemap)
            add_overlay(m, new_pred, "price_index", "Price index", "New index")
            st_folium(m, height=380, use_container_width=True, key="map_new", returned_objects=[])
        with c2:
            st.markdown("**Change vs previous model (%)**")
            m = base_map(basemap)
            add_overlay(m, ch, "change_pct", "Change (%)", "Change")
            st_folium(m, height=380, use_container_width=True, key="map_chg", returned_objects=[])
    st.markdown("**Model versions**")
    st.dataframe(pd.json_normalize(M.registry()["versions"]), hide_index=True)

# ---------------------------------------------------------------- 8 download
with tabs[7]:
    st.subheader("Download valuation results")
    stamp_s = datetime.now().strftime("%Y%m%d")
    out_cols = ["listing_id", "ilan_tarihi", "imar_durumu", "m2", "fiyat_tl", "latitude", "longitude",
                C.TARGET, "pred_tl_m2", "predicted_price_tl", "asking_vs_pred", "value_class"]
    st.download_button("Listing valuations (CSV)", pts[out_cols].to_csv(index=False).encode("utf-8-sig"),
                       f"silivri_listing_valuation_{version}_{stamp_s}.csv", "text/csv")
    gj = gpd.GeoDataFrame(pts[out_cols], geometry=gpd.points_from_xy(pts.longitude, pts.latitude),
                          crs=C.CRS_GEO).to_json()
    st.download_button("Listing valuations (GeoJSON)", gj, f"silivri_listing_valuation_{version}.geojson",
                       "application/geo+json")
    st.download_button("Grid prediction + price index (CSV)",
                       pred.drop(columns=["row", "col"]).to_csv(index=False).encode("utf-8-sig"),
                       f"silivri_grid_prediction_{version}_{stamp_s}.csv", "text/csv")
    buf = io.BytesIO()
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as tmp:
        G.save_geotiff(pred, tmp.name, "pred_tl_m2")
    st.download_button("Predicted TL/m² raster (GeoTIFF)", Path(tmp.name).read_bytes(),
                       f"silivri_land_value_{version}.tif", "image/tiff")
    mc = C.OUTPUTS / "model_comparison.csv"
    if mc.exists():
        st.download_button("Model comparison (CSV)", mc.read_bytes(), "model_comparison.csv", "text/csv")

# ---------------------------------------------------------------- 9 about
with tabs[8]:
    st.subheader("About the system")
    st.markdown(f"""
The model predicts the asking price per m² (`unit_tl_m2 = Fiyat / m²`). It was trained on
{meta['n_train']} hand-collected "Satılık Arsa" listings in {C.STUDY_AREA}.

It uses {len(C.FEATURES)} features: ad details (imar, emsal, gabari, area, tapu, seller type),
Sentinel-2 indices, VIIRS night lights, Copernicus DEM elevation and slope, ESA WorldCover and
GHSL built-up change, all exported once from Google Earth Engine and stored here, plus distances
to the centre, roads, transit, schools, hospitals, parks, coast and rivers from OpenStreetMap.

Random Forest, XGBoost and LightGBM were tuned with {C.N_FOLDS}-fold spatial block
cross-validation ({C.BLOCK_SIZE_M / 1000:.0f} km blocks), and the best one is used.

Features, predictions, retraining and maps are all computed on this server from the stored
layers. The app makes no Google Earth Engine or Google Maps calls while it runs, and the basemap
is optional. Asking prices are not sale prices, so the predictions describe the listing market.
""")
    mc = C.OUTPUTS / "model_comparison.csv"
    if mc.exists():
        st.dataframe(pd.read_csv(mc).drop(columns="params"), hide_index=True)
    for img in ["shap_importance.png", "lisa_map.png"]:
        if (C.OUTPUTS / img).exists():
            st.image(str(C.OUTPUTS / img), width=650)
