# Imports :

import os
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import altair as alt
import pydeck as pdk
import numpy as np

# Ensure project root is on sys.path so `src.*` imports work regardless of CWD.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import *
from src.analysis_service import (
    compute_global_kpis,
    get_top_items_by_revenue,
    get_global_sales_time_series,
    compute_stockout_kpis,
    get_stockout_time_series,
    get_top_stockout_skus,
    estimate_stockout_revenue_impact,
    compute_abc_analysis,
    calculate_days_of_inventory,
    get_inventory_optimization_recommendations,
    analyze_supplier_performance,
    calculate_supplier_lead_times,
    get_supplier_ranking,
    get_supplier_risk_indicators,
)
from src.forecast_service import get_sku_forecast
from src.forecast_service import probabilistic_forecast
from src.location_helper import *
from src.layout import *
from src.db_service import get_default_db_path, ingest_frames_to_sqlite, load_bundle_from_sqlite


# Functions
def load_css():
    base_dir = os.path.dirname(os.path.dirname(__file__))  # project root
    path = os.path.join(base_dir, "web", "style.css")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def sync_sqlite_from_frames(frames_dict: dict[str, pd.DataFrame]) -> None:
    db_path = st.session_state["db_path"]
    ingest_frames_to_sqlite(db_path, frames_dict)
    st.session_state["data"] = load_bundle_from_sqlite(db_path)


def init_data_state():
    if "db_path" not in st.session_state:
        st.session_state["db_path"] = get_default_db_path()

    if "base_data" not in st.session_state:
        st.session_state["base_data"] = load_embedded_data()

        base = st.session_state["base_data"]
        frames = {
            "Orders": base.orders.copy(),
            "SKU": base.sku.copy(),
            "Catalog": base.catalog.copy(),
            "StockOuts": base.stockouts.copy(),
        }
        sync_sqlite_from_frames(frames)

    if "data_overrides" not in st.session_state:
        st.session_state["data_overrides"] = None

    # st.session_state["data"] est défini via sync_sqlite_from_frames


def refresh_active_data():
    if st.session_state["data_overrides"] is None:
        st.session_state["data"] = st.session_state["base_data"]
    else:
        st.session_state["data"] = bundle_from_frames(st.session_state["data_overrides"])


init_data_state()
refresh_active_data()


def parse_upload(file) -> pd.DataFrame:
    if file.name.lower().endswith(".tsv"):
        return pd.read_csv(file, sep="\t")
    return pd.read_csv(file)


def ensure_overrides_exist():
    if st.session_state["data_overrides"] is None:
        base = st.session_state["base_data"]
        st.session_state["data_overrides"] = {
            "Orders": base.orders.copy(),
            "SKU": base.sku.copy(),
            "Catalog": base.catalog.copy(),
            "StockOuts": base.stockouts.copy(),
        }


st.set_page_config(layout = "wide")
load_css() # added this line to load a custom CSS
st.sidebar.title("Navigation")


pages = ["Import des données", "Data", "Dashboard", "Top Items", "Prévisions SKU", "Carte des Flux", "Analyse des Ruptures", "Optimisation Inventaire", "Performance Fournisseurs"]

page = st.sidebar.radio("Aller à la page :", pages)
# --- Show which data source is active ---
if st.session_state.get("data_overrides") is not None:
    st.sidebar.success("🟡 Overrides actifs (Data/Uploads)")
else:
    st.sidebar.info("🔵 Données internes")


# Page: Data Import and Management
if page == "Import des données":
    st.title("Import des données")

    if st.session_state.get("data_overrides") is not None:
        st.success("🟡 Overrides actifs : l'app utilise des données uploadées / éditées.")
    else:
        st.info("🔵 Données internes actives : l'app utilise les TSV internes")

    if st.button("Inspecter les données internes"):
        base = st.session_state["base_data"]

        def _summary(df: pd.DataFrame) -> str:
            missing = int(df.isna().sum().sum())
            return f"{len(df)} lignes • {df.shape[1]} colonnes • {missing} cellules vides"

        tabs = st.tabs(["Orders", "SKU", "Catalog", "StockOuts"])
        with tabs[0]:
            st.caption(_summary(base.orders))
            st.dataframe(base.orders.head(50), width="stretch")
        with tabs[1]:
            st.caption(_summary(base.sku))
            st.dataframe(base.sku.head(50), width="stretch")
        with tabs[2]:
            st.caption(_summary(base.catalog))
            st.dataframe(base.catalog.head(50), width="stretch")
        with tabs[3]:
            st.caption(_summary(base.stockouts))
            st.dataframe(base.stockouts.head(50), width="stretch")

    st.divider()

    st.subheader("Charger un nouveau jeu de données complet")

    # Les 4 file uploaders (bulk import)
    catalog_file = st.file_uploader("Catalog.tsv", type=["tsv", "csv"], key="bulk_catalog")
    sku_file = st.file_uploader("SKU.tsv", type=["tsv", "csv"], key="bulk_sku")
    orders_file = st.file_uploader("Orders.tsv", type=["tsv", "csv"], key="bulk_orders")
    stockouts_file = st.file_uploader("StockOuts.tsv", type=["tsv", "csv"], key="bulk_stockouts")

    if st.button("Activer ces fichiers - override", key="bulk_activate"):
        if all([catalog_file, sku_file, orders_file, stockouts_file]):
            try:
                # Parse files into dataframes
                catalog_df = parse_upload(catalog_file)
                sku_df = parse_upload(sku_file)
                orders_df = parse_upload(orders_file)
                stockouts_df = parse_upload(stockouts_file)

                st.session_state["data_overrides"] = {
                    "Orders": orders_df,
                    "SKU": sku_df,
                    "Catalog": catalog_df,
                    "StockOuts": stockouts_df,
                }
                sync_sqlite_from_frames(st.session_state["data_overrides"])
                st.success("Override activé : données ingérées dans SQLite.")
                st.rerun()

            except Exception as e:
                st.error(f"Erreur pendant le chargement : {e}")
        else:
            st.error("Veuillez uploader les 4 fichiers avant d'activer l'override.")

    cols = st.columns(2)
    with cols[0]:
        if st.button("Revenir aux données internes", key="reset_override_import"):
            st.session_state["data_overrides"] = None

            base = st.session_state["base_data"]
            frames = {
                "Orders": base.orders.copy(),
                "SKU": base.sku.copy(),
                "Catalog": base.catalog.copy(),
                "StockOuts": base.stockouts.copy(),
            }

            sync_sqlite_from_frames(frames)

            st.warning("Override désactivé : retour aux TSV internes (ré-ingérés dans SQLite).")
            st.rerun()

    with cols[1]:
        st.caption("Astuce : pour ajouter/modifier des lignes manuellement, utilisez la page **Data**.")

elif page == "Dashboard":
    render_shell("Dashboard", "Global KPIs & overview")
    st.title("2. Dashboard Global")
    
    if st.session_state["data"] is None:
        st.warning("Veuillez d'abord importer les données dans la section 'Import des données'.")
    else:
        data = st.session_state["data"]

        kpis = compute_global_kpis(data)

        st.header("Key Performance Indicators")
        cols = st.columns(4)
        cols[0].metric("Chiffre d'Affaires Total", f"{kpis['total_revenue']:.2f} €")
        cols[1].metric("Unités Vendues", f"{kpis['total_units_sold']}")
        cols[2].metric("Nombre de Commandes", f"{kpis['nb_orders']}")
        cols[3].metric("Nombre de SKUs", f"{kpis['nb_skus']}")

        st.divider()

        # Selecteur de fréquence
        st.header("Ventes Globales dans le temps")
        freq_map = {"Semaine": "W", "Mois": "M"}
        choix_freq = st.selectbox("Agrégées par:", freq_map.keys())
        freq_code = freq_map[choix_freq]      

        # Time Series
        ts_data = get_global_sales_time_series(data, freq = freq_code)

        # Graphique
        st.line_chart(ts_data.set_index("period")["total_revenue"])

elif page == "Top Items":
    st.title("3. Classement des Articles ")

    if st.session_state["data"] is None:
        st.warning("Veuillez d'abord charger les données sur la page 'Import des données'.")
    else:
        data = st.session_state["data"]

        # Slider pour choisir N
        top_n = st.slider("Afficher le Top N :", min_value=5, max_value=50, value=10)

        top_items_df = get_top_items_by_revenue(data, n=top_n)

        st.dataframe(top_items_df)

        # Bonus
        if not top_items_df.empty:
            top_one = top_items_df.iloc[0]
            st.subheader(f"L’item n°1 en CA est : {top_one['Ref']} "
                         f"(Marque : {top_one['Brand']})")

elif page == "Prévisions SKU":
    st.title("4. Analyse et Prévision par SKU")

    if st.session_state["data"] is None:
        st.warning("Veuillez d'abord charger les données sur la page 'Import des données'.")
    else:
        data = st.session_state["data"]

        # Configuration de la prévision
        col1, col2 = st.columns(2)
        
        with col1:
            # Liste des SKUs
            sku_details = data.sku[["SKU", "Brand", "Loc"]].copy()
            sku_details["display"] = (
                sku_details["SKU"] + " | " + 
                sku_details["Brand"] + " | " + 
                sku_details["Loc"]
            )
            sku_list = sku_details["display"].unique()
            selected_display = st.selectbox("Choisir un SKU à analyser :", sku_list)

        with col2:
            horizon = st.number_input(
                "Horizon de prévision (en semaines) :", 
                min_value=1, max_value=12, value=4
            )

        # Options de visualisation
        st.subheader("Options de visualisation")
        col3, col4, col5 = st.columns(3)
        
        with col3:
            show_samples = st.checkbox("Afficher le nuage de probabilités", value=True)
            n_samples_display = st.slider("Nombre de trajectoires", 10, 100, 50)
        
        with col4:
            show_intervals = st.checkbox("Afficher les intervalles de confiance", value=True)
        
        with col5:
            use_seasonal = st.checkbox("Utiliser la saisonnalité", value=True)

        if selected_display:
            # Retrouver le SKU
            selected_sku = sku_details[
                sku_details["display"] == selected_display
            ]["SKU"].values[0]

            try:
                # Génération du forecast probabiliste
                forecast_df = probabilistic_forecast(
                    data, 
                    sku=selected_sku, 
                    horizon=horizon,
                    freq="W",
                    n_samples=1000,
                    use_seasonal=use_seasonal
                )

                if forecast_df.empty or forecast_df[forecast_df['kind']=='historical'].empty:
                    st.info("Aucune donnée de vente historique trouvée pour ce SKU.")
                else:
                    st.subheader(f"Historique et Prévision pour {selected_sku}")

                    # Séparation historique / forecast
                    hist_df = forecast_df[forecast_df['kind'] == 'historical'].copy()
                    pred_df = forecast_df[forecast_df['kind'] == 'forecast'].copy()

                    # === CRÉATION DU GRAPHIQUE AVEC ALTAIR ===
                    
                    # 1. Ligne historique (noir)
                    hist_chart = alt.Chart(hist_df).mark_line(
                        point=True, 
                        color='black',
                        strokeWidth=2
                    ).encode(
                        x=alt.X('period:T', title='Période'),
                        y=alt.Y('mean:Q', title='Unités Vendues', scale=alt.Scale(domain=[0, hist_df['mean'].max() * 1.3])),
                        tooltip=[
                            alt.Tooltip('period:T', title='Date', format='%Y-%m-%d'),
                            alt.Tooltip('mean:Q', title='Unités', format='.1f')
                        ]
                    )

                    # 2. Ligne de prévision moyenne (rouge)
                    pred_mean_chart = alt.Chart(pred_df).mark_line(
                        strokeDash=[5, 5],
                        color='red',
                        strokeWidth=2
                    ).encode(
                        x='period:T',
                        y='mean:Q',
                        tooltip=[
                            alt.Tooltip('period:T', title='Date', format='%Y-%m-%d'),
                            alt.Tooltip('mean:Q', title='Prévision moyenne', format='.1f')
                        ]
                    )

                    layers = [hist_chart, pred_mean_chart]

                    # 3. Intervalles de confiance (zones colorées)
                    if show_intervals and not pred_df.empty:
                        # Intervalle 80% (p10-p90)
                        interval_80 = alt.Chart(pred_df).mark_area(
                            opacity=0.2,
                            color='blue'
                        ).encode(
                            x='period:T',
                            y='p10:Q',
                            y2='p90:Q',
                            tooltip=[
                                alt.Tooltip('period:T', title='Date', format='%Y-%m-%d'),
                                alt.Tooltip('p10:Q', title='P10', format='.1f'),
                                alt.Tooltip('p90:Q', title='P90', format='.1f')
                            ]
                        )
                        
                        # Intervalle 50% (p25-p75)
                        interval_50 = alt.Chart(pred_df).mark_area(
                            opacity=0.3,
                            color='blue'
                        ).encode(
                            x='period:T',
                            y='p25:Q',
                            y2='p75:Q',
                            tooltip=[
                                alt.Tooltip('period:T', title='Date', format='%Y-%m-%d'),
                                alt.Tooltip('p25:Q', title='P25', format='.1f'),
                                alt.Tooltip('p75:Q', title='P75', format='.1f')
                            ]
                        )
                        
                        layers = [interval_80, interval_50] + layers

                    # 4. Nuage de probabilités (échantillons Monte Carlo)
                    if show_samples and not pred_df.empty:
                        sample_cols = [col for col in pred_df.columns if col.startswith("sample_")]
                        
                        # Préparer les données pour les échantillons
                        sample_data = []
                        for col in sample_cols[:n_samples_display]:
                            for idx, row in pred_df.iterrows():
                                sample_data.append({
                                    'period': row['period'],
                                    'value': row[col],
                                    'sample_id': col
                                })
                        
                        if sample_data:
                            samples_df = pd.DataFrame(sample_data)
                            
                            samples_chart = alt.Chart(samples_df).mark_line(
                                opacity=0.05,
                                color='steelblue',
                                strokeWidth=1
                            ).encode(
                                x='period:T',
                                y='value:Q',
                                detail='sample_id:N'
                            )
                            
                            layers.insert(0, samples_chart)

                    # Assemblage final
                    final_chart = alt.layer(*layers).properties(
                        width=800,
                        height=400,
                        title=f"Prévision probabiliste pour {selected_sku}"
                    ).interactive()

                    st.altair_chart(final_chart, width="stretch")

                    # === STATISTIQUES RÉSUMÉES ===
                    st.subheader("Résumé des prévisions")
                    
                    if not pred_df.empty:
                        stats_cols = st.columns(5)
                        with stats_cols[0]:
                            st.metric("Moyenne prévue", f"{pred_df['mean'].mean():.1f}")
                        with stats_cols[1]:
                            st.metric("P10 (pessimiste)", f"{pred_df['p10'].mean():.1f}")
                        with stats_cols[2]:
                            st.metric("P50 (médiane)", f"{pred_df['p50'].mean():.1f}")
                        with stats_cols[3]:
                            st.metric("P90 (optimiste)", f"{pred_df['p90'].mean():.1f}")
                        with stats_cols[4]:
                            st.metric("Écart-type moyen", f"{(pred_df['p75'] - pred_df['p25']).mean() / 1.35:.1f}")

                        # Table détaillée
                        with st.expander("Voir les prévisions détaillées"):
                            display_df = pred_df[['period', 'mean', 'p10', 'p25', 'p50', 'p75', 'p90']].copy()
                            display_df['period'] = display_df['period'].dt.strftime('%Y-%m-%d')
                            display_df.columns = ['Date', 'Moyenne', 'P10', 'P25', 'Médiane', 'P75', 'P90']
                            st.dataframe(display_df, width="stretch")

            except Exception as e:
                st.error(f"Une erreur est survenue lors de la prévision : {e}")
                import traceback
                st.code(traceback.format_exc())

# Page: Carte des Flux  - coordonées hors-ligne
elif page == "Carte des Flux":
    render_shell("Carte des Flux", "Stocks & arcs on Globe")
    st.title("Flux des Produits entre Fournisseurs et Magasins")

    data = st.session_state["data"]
    if data is None:
        st.warning("Chargez d'abord les données.")
        st.stop()

    orders = data.orders.copy()
    catalog = data.catalog.copy()
    sku = data.sku.copy()

    # 1) Period filter:
    orders["date"] = pd.to_datetime(orders["date"], errors="coerce")
    orders = orders.dropna(subset=["date"])

    min_d, max_d = orders["date"].min(), orders["date"].max()
    c1, c2 = st.columns(2)
    with c1:
        start = st.date_input("Start", value=min_d.date())
    with c2:
        end = st.date_input("End", value=max_d.date())

    start = pd.Timestamp(start)
    end = pd.Timestamp(end) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)

    orders_p = orders[(orders["date"] >= start) & (orders["date"] <= end)].copy()
    if orders_p.empty:
        st.warning("Aucune commande sur cette période.")
        st.stop()

    # 2) Offline coordinates
    locations = load_locations()
    shops_map = locations.get("shops", {})
    suppliers_map = locations.get("suppliers", {})

    # 3) Stock aggregation
    for col in ["StockOnHand", "StockOnOrder"]:
        sku[col] = pd.to_numeric(sku[col], errors="coerce").fillna(0)

    shop_stock = (
        sku.groupby("Loc", as_index=False)["StockOnHand"].sum()
        .rename(columns={"StockOnHand": "ShopStock"})
    )

    supplier_stock = (
        sku.groupby("Supplier", as_index=False)["StockOnOrder"].sum()
        .rename(columns={"StockOnOrder": "SupplierStock"})
    )

    # Build node tables with lat/lon
    shop_nodes = shop_stock.copy()
    shop_nodes["lat"] = shop_nodes["Loc"].map(lambda x: shops_map.get(x, {}).get("lat"))
    shop_nodes["lon"] = shop_nodes["Loc"].map(lambda x: shops_map.get(x, {}).get("lon"))
    shop_nodes = shop_nodes.dropna(subset=["lat", "lon"])
    shop_nodes["height"] = shop_nodes["ShopStock"].apply(scale_height_m)

    supplier_nodes = supplier_stock.copy()
    supplier_nodes["lat"] = supplier_nodes["Supplier"].map(lambda x: suppliers_map.get(x, {}).get("lat"))
    supplier_nodes["lon"] = supplier_nodes["Supplier"].map(lambda x: suppliers_map.get(x, {}).get("lon"))
    supplier_nodes = supplier_nodes.dropna(subset=["lat", "lon"])
    supplier_nodes["height"] = supplier_nodes["SupplierStock"].apply(scale_height_m)

    # 4) Flow aggregation Supplier -> Loc
    for col in ["DeliveryQty", "LokadNetAmount"]:
        orders_p[col] = pd.to_numeric(orders_p[col], errors="coerce").fillna(0)

    flows = (
        orders_p
        .merge(catalog[["Ref", "Supplier"]], on="Ref", how="left")
        .dropna(subset=["Supplier", "Loc"])
        .groupby(["Supplier", "Loc"], as_index=False)
        .agg(
            DeliveryQty=("DeliveryQty", "sum"),
            Revenue=("LokadNetAmount", "sum"),
            Lines=("OrderId", "count"),
        )
    )
    flows["arc_width"] = np.log1p(flows["DeliveryQty"])
    flows["arc_width"] = flows["arc_width"].clip(lower=1, upper=8)

    # Text labels
    flows["qty_label"] = flows["DeliveryQty"].round(0).astype(int).astype(str)

    # Attach coords to flows
    flows["src_lat"] = flows["Supplier"].map(lambda x: suppliers_map.get(x, {}).get("lat"))
    flows["src_lon"] = flows["Supplier"].map(lambda x: suppliers_map.get(x, {}).get("lon"))
    flows["dst_lat"] = flows["Loc"].map(lambda x: shops_map.get(x, {}).get("lat"))
    flows["dst_lon"] = flows["Loc"].map(lambda x: shops_map.get(x, {}).get("lon"))
    flows = flows.dropna(subset=["src_lat", "src_lon", "dst_lat", "dst_lon"])

    # Midpoints for TextLayer labels
    flows["mid_lat"] = (flows["src_lat"] + flows["dst_lat"]) / 2.0
    flows["mid_lon"] = (flows["src_lon"] + flows["dst_lon"]) / 2.0

    # Optional: keep only top N lanes for readability
    top_n = st.slider("Max lanes shown", 10, 300, 80, step=10)
    flows = flows.sort_values("DeliveryQty", ascending=False).head(top_n)

    # 5) Layers
    arc_layer = pdk.Layer(
        "ArcLayer",
        data=flows,
        get_source_position=["src_lon", "src_lat"],
        get_target_position=["dst_lon", "dst_lat"],
        get_width="arc_width", 
        pickable=True,
        auto_highlight=True,
        get_source_color=[255, 165, 0, 170],
        get_target_color=[30, 144, 255, 170],
    )

    text_layer = pdk.Layer(
        "TextLayer",
        data=flows,
        get_position=["mid_lon", "mid_lat"],
        get_text="qty_label", 
        get_size=12,
        size_units="pixels",
        billboard=True,
    )
    shops_layer = pdk.Layer(
        "ColumnLayer",
        data=shop_nodes,
        get_position=["lon", "lat"],
        get_elevation="height",
        elevation_scale=1,
        radius=40000,
        pickable=True,
        auto_highlight=True,
        get_fill_color=[30, 144, 255, 180],
    )

    suppliers_layer = pdk.Layer(
        "ColumnLayer",
        data=supplier_nodes,
        get_position=["lon", "lat"],
        get_elevation="height",
        elevation_scale=1,
        radius=45000,
        pickable=True,
        auto_highlight=True,
        get_fill_color=[255, 165, 0, 180],
    )
    # 6) View + tooltip + render
    view_state = pdk.ViewState(latitude=30, longitude=10, zoom=0.7, pitch=55, bearing=0, min_zoom=0)

    tooltip = {
        "html": """
        <b>Supplier:</b> {Supplier} <br/>
        <b>Shop:</b> {Loc} <br/>
        <b>DeliveryQty:</b> {DeliveryQty} <br/>
        <b>Revenue:</b> {Revenue} <br/>
        <b>Lines:</b> {Lines}
        """
    }

    deck = pdk.Deck(
        layers=[arc_layer, text_layer, shops_layer, suppliers_layer],
        initial_view_state=view_state,
        views=[pdk.View(type="_GlobeView", controller=True)],
        tooltip=tooltip,
        map_style=None,
    )

    st.pydeck_chart(deck, width="stretch", height=800)

    with st.expander("Debug tables"):
        st.dataframe(flows.head(30), width="stretch")
        st.dataframe(shop_nodes.head(20), width="stretch")
        st.dataframe(supplier_nodes.head(20), width="stretch")


elif page == "Data":
    st.title("Data Management")

    base = st.session_state["base_data"]
    overrides = st.session_state.get("data_overrides")  # None means internal mode

    dataset = st.selectbox("Dataset", ["Orders", "SKU", "Catalog", "StockOuts"])

    # ---- choose what to display WITHOUT creating overrides ----
    display_frames = {
        "Orders": base.orders,
        "SKU": base.sku,
        "Catalog": base.catalog,
        "StockOuts": base.stockouts,
    }
    if overrides is not None:
        display_frames = overrides

    st.subheader("1) Upload TSV/CSV")
    uploaded = st.file_uploader("Upload file", type=["tsv", "csv"], key=f"upload_{dataset}")

    if uploaded is not None:
        # Create overrides only when user uploads
        if st.session_state["data_overrides"] is None:
            st.session_state["data_overrides"] = {
                "Orders": base.orders.copy(),
                "SKU": base.sku.copy(),
                "Catalog": base.catalog.copy(),
                "StockOuts": base.stockouts.copy(),
            }

        st.session_state["data_overrides"][dataset] = parse_upload(uploaded)
        refresh_active_data()
        st.success(f"{dataset} replacé avec succès.")
        st.rerun()

    st.subheader("2) Ajouter / modifier des lignes manuellement")
    df = display_frames[dataset]

    edited = st.data_editor(
        df,
        num_rows="dynamic",
        width="stretch",          # if your Streamlit is new; otherwise use use_container_width=True
        key=f"edit_{dataset}",
    )

    c1, c2 = st.columns(2)

    with c1:
        if st.button("Enregistrer les modifications", key=f"save_{dataset}"):
            # Create overrides only when user saves
            if st.session_state["data_overrides"] is None:
                st.session_state["data_overrides"] = {
                    "Orders": base.orders.copy(),
                    "SKU": base.sku.copy(),
                    "Catalog": base.catalog.copy(),
                    "StockOuts": base.stockouts.copy(),
                }

            st.session_state["data_overrides"][dataset] = edited
            refresh_active_data()
            st.success("Saved. Overrides are now active for the whole app.")
            st.rerun()

    with c2:
        if st.button("Réinitialiser", key="reset_embedded"):
            st.session_state["data_overrides"] = None
            refresh_active_data()
            st.warning("Retour aux TSV internes.")
            st.rerun()

elif page == "Analyse des Ruptures":
    render_shell("Analyse des Ruptures", "Stockout Analysis & Impact")
    st.title("Analyse des Ruptures de Stock")

    if st.session_state["data"] is None:
        st.warning("Veuillez d'abord charger les données sur la page 'Import des données'.")
    else:
        data = st.session_state["data"]

        # KPIs
        stockout_kpis = compute_stockout_kpis(data)
        
        st.header("Indicateurs Clés")
        cols = st.columns(6)
        cols[0].metric("Jours de Rupture Total", f"{stockout_kpis['total_stockout_days']}")
        cols[1].metric("SKUs Affectés", f"{stockout_kpis['unique_skus_with_stockouts']}")
        cols[2].metric("Durée Moyenne", f"{stockout_kpis['avg_stockout_duration']:.1f} jours")
        cols[3].metric("Durée Max", f"{stockout_kpis['max_stockout_duration']} jours")
        cols[4].metric("Événements de Rupture", f"{stockout_kpis['stockout_frequency']}")

        # Revenue impact
        revenue_impact = estimate_stockout_revenue_impact(data)
        total_lost = revenue_impact["estimated_lost_revenue"].sum() if len(revenue_impact) > 0 else 0
        cols[5].metric("Revenu Perdu Estimé", f"{total_lost:.2f} €", delta=None)

        st.divider()

        # Time series
        st.header("Tendances des Ruptures dans le Temps")
        freq_map = {"Semaine": "W", "Mois": "M"}
        choix_freq = st.selectbox("Agrégées par:", freq_map.keys(), key="stockout_freq")
        freq_code = freq_map[choix_freq]

        ts_data = get_stockout_time_series(data, freq=freq_code)
        
        if not ts_data.empty:
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Jours de Rupture")
                st.line_chart(ts_data.set_index("period")["stockout_days"])
            with col2:
                st.subheader("SKUs Uniques en Rupture")
                st.line_chart(ts_data.set_index("period")["unique_skus"])

        st.divider()

        # Top stockout SKUs
        st.header("Top SKUs par Fréquence de Rupture")
        top_n_stockout = st.slider("Afficher le Top N :", min_value=5, max_value=50, value=10, key="top_stockout_n")
        
        top_stockout_df = get_top_stockout_skus(data, n=top_n_stockout)
        st.dataframe(top_stockout_df, width="stretch")

        st.divider()

        # Revenue impact
        st.header("Impact sur le Revenu")
        st.info("💰 Estimation du revenu perdu basée sur les ventes moyennes quotidiennes pendant les périodes sans rupture.")
        
        if len(revenue_impact) > 0:
            top_impact = revenue_impact.head(20)
            st.dataframe(top_impact, width="stretch")
            
            st.subheader("Résumé")
            col1, col2, col3 = st.columns(3)
            col1.metric("SKUs avec Impact", len(revenue_impact))
            col2.metric("Revenu Perdu Total", f"{total_lost:.2f} €")
            col3.metric("Revenu Perdu Moyen par SKU", f"{total_lost / len(revenue_impact):.2f} €" if len(revenue_impact) > 0 else "0 €")
        else:
            st.info("Aucune donnée d'impact sur le revenu disponible.")

elif page == "Optimisation Inventaire":
    render_shell("Optimisation Inventaire", "Safety Stock & Reorder Points")
    st.title("Optimisation de l'Inventaire")

    if st.session_state["data"] is None:
        st.warning("Veuillez d'abord charger les données sur la page 'Import des données'.")
    else:
        data = st.session_state["data"]

        # Parameters
        col1, col2 = st.columns(2)
        with col1:
            lead_time = st.number_input("Délai d'approvisionnement (jours):", min_value=1, max_value=90, value=7)
        with col2:
            service_level = st.selectbox("Niveau de service:", [0.90, 0.95, 0.99], index=1, format_func=lambda x: f"{int(x*100)}%")

        st.divider()

        # ABC Analysis
        st.header("Analyse ABC")
        abc_df = compute_abc_analysis(data)
        abc_counts = abc_df["abc_class"].value_counts()
        
        cols = st.columns(3)
        cols[0].metric("Classe A (80% CA)", f"{abc_counts.get('A', 0)} SKUs")
        cols[1].metric("Classe B (15% CA)", f"{abc_counts.get('B', 0)} SKUs")
        cols[2].metric("Classe C (5% CA)", f"{abc_counts.get('C', 0)} SKUs")
        
        st.dataframe(abc_df.head(20), width="stretch")

        st.divider()

        # Days of Inventory
        st.header("Jours d'Inventaire (DOI)")
        doi_df = calculate_days_of_inventory(data)
        status_counts = doi_df["status"].value_counts()
        
        cols = st.columns(len(status_counts))
        for idx, (status, count) in enumerate(status_counts.items()):
            cols[idx].metric(status, f"{count} SKUs")
        
        st.dataframe(doi_df.head(30), width="stretch")

        st.divider()

        # Recommendations
        st.header("Recommandations d'Optimisation")
        st.info(f"💡 Calculs basés sur un délai de {lead_time} jours et un niveau de service de {int(service_level*100)}%")
        
        recommendations = get_inventory_optimization_recommendations(data, lead_time_days=lead_time, service_level=service_level)
        
        # Filter urgent items
        urgent = recommendations[recommendations["current_status"].isin(["Out of Stock", "Below ROP"])]
        
        if len(urgent) > 0:
            st.warning(f"⚠️ {len(urgent)} articles nécessitent une action urgente!")
            st.dataframe(urgent[["SKU", "Ref", "Brand", "Loc", "StockOnHand", "reorder_point", "current_status", "recommendation"]], width="stretch")
        
        st.subheader("Toutes les Recommandations")
        st.dataframe(recommendations[["SKU", "Ref", "Brand", "Loc", "StockOnHand", "safety_stock", "reorder_point", "current_status", "abc_class", "recommendation"]], width="stretch")

elif page == "Performance Fournisseurs":
    render_shell("Performance Fournisseurs", "Supplier Performance & Risk")
    st.title("Performance des Fournisseurs")

    if st.session_state["data"] is None:
        st.warning("Veuillez d'abord charger les données sur la page 'Import des données'.")
    else:
        data = st.session_state["data"]

        # Performance metrics
        perf_df = analyze_supplier_performance(data)
        ranking_df = get_supplier_ranking(data)
        risk_df = get_supplier_risk_indicators(data)
        lead_times_df = calculate_supplier_lead_times(data)

        st.header("Indicateurs Clés")
        cols = st.columns(4)
        cols[0].metric("Nombre de Fournisseurs", len(perf_df))
        cols[1].metric("Revenu Total", f"{perf_df['total_revenue'].sum():.2f} €")
        if len(ranking_df) > 0:
            top = ranking_df.iloc[0]
            cols[2].metric("Meilleur Fournisseur", top["Supplier"])
            cols[3].metric("Score Global", f"{top['overall_score']*100:.1f}%")

        st.divider()

        # Risk alerts
        high_risk = risk_df[risk_df["risk_level"].isin(["High", "Medium"])]
        if len(high_risk) > 0:
            st.warning(f"⚠️ {len(high_risk)} fournisseurs à risque élevé/moyen")
            st.dataframe(high_risk[["Supplier", "risk_level", "risk_score", "risk_factors"]], width="stretch")

        st.divider()

        # Ranking
        st.header("Classement des Fournisseurs")
        st.dataframe(ranking_df, width="stretch")

        st.divider()

        # Performance details
        st.header("Détails de Performance")
        st.dataframe(perf_df, width="stretch")

        st.divider()

        # Lead times
        st.header("Analyse des Délais d'Approvisionnement")
        st.dataframe(lead_times_df, width="stretch")

        st.divider()

        # Risk analysis
        st.header("Analyse des Risques")
        st.dataframe(risk_df, width="stretch")
