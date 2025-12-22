import streamlit as st
import pandas as pd
import altair as alt
import pydeck as pdk
import numpy as np
#Phase 1
from data_loader import load_all_data
from analysis_service import compute_global_kpis, get_top_items_by_revenue, get_global_sales_time_series
from forecast_service import get_sku_forecast
from forecast_service import probabilistic_forecast
from location_helper import *


st.set_page_config(layout = "wide")
st.sidebar.title("Navigation")

pages = ["Import des données", "Dashboard", "Top Items", "Prévisions SKU", "Carte des Flux"]

page = st.sidebar.radio("Aller à la page :", pages)

if "data" not in st.session_state:
    st.session_state["data"] = None 
#Phase 3
# navigation = st.sidebar.selectbox("Navigation", ["Import des données", "Autre page"])

if page == "Import des données":
    st.title("Import des données")
    
    # Les 4 file uploaders
    catalog_file = st.file_uploader("Catalog.tsv", type=['tsv'])
    sku_file = st.file_uploader("SKU.tsv", type=['tsv'])
    orders_file = st.file_uploader("Orders.tsv", type=['tsv'])
    stockouts_file = st.file_uploader("StockOuts.tsv", type=['tsv'])
    
    # Bouton pour charger les données
    if st.button("Charger les données"):
        # Vérifier que tous les fichiers sont uploadés
        if all([catalog_file is not None, sku_file is not None, 
                orders_file is not None, stockouts_file is not None]):
        
            try:
                # Appeler la fonction load_all_data
                data = load_all_data(catalog_file, sku_file, orders_file, stockouts_file)
                
                # Stocker le DataBundle dans session_state
                st.session_state["data"] = data
                
                # Afficher le message de succès
                st.success("Données chargées avec succès !")
                
                # Afficher le résumé
                st.write(data.summary())
                
            except ValueError as e:
                # Afficher l'erreur en cas de ValueError
                st.error(str(e))
    
        else:
            st.error("Veuillez uploader tous les fichiers avant de charger.")

elif page =="Dashboard":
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

                    st.altair_chart(final_chart, use_container_width=True)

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
                            st.dataframe(display_df, use_container_width=True)

            except Exception as e:
                st.error(f"Une erreur est survenue lors de la prévision : {e}")
                import traceback
                st.code(traceback.format_exc())

# Page: Carte des Flux  - coordonées hors-ligne
elif page == "Carte des Flux":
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

    # -------------------------
    # 4) Flow aggregation Supplier -> Loc
    # -------------------------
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

    st.pydeck_chart(deck, use_container_width=True, height=800)

    with st.expander("Debug tables"):
        st.dataframe(flows.head(30), use_container_width=True)
        st.dataframe(shop_nodes.head(20), use_container_width=True)
        st.dataframe(supplier_nodes.head(20), use_container_width=True)
