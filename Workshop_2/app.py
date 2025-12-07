import streamlit as st
import pandas as pd
import altair as alt
#Phase 1
from data_loader import load_all_data
from analysis_service import compute_global_kpis, get_top_items_by_revenue, get_global_sales_time_series
from forecast_service import get_sku_forecast

st.set_page_config(layout = "wide")
st.sidebar.title("Navigation")

pages = ["Import des données", "Dashboard", "Top Items", "Prévisions SKU"]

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
        choix_freq = st.selectbox("Agréger par:", freq_map.keys())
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

        # 1. & 2. Liste des SKUs pour le selectbox
        # (Bonus : on peut joindre avec SKU pour avoir plus d'infos)
        sku_details = data.skus[["Sku", "Brand", "Loc"]].copy()
        sku_details["display"] = (
            sku_details["Sku"] + " | " + 
            sku_details["Brand"] + " | " + 
            sku_details["Loc"]
        )
        sku_list = sku_details["display"].unique()

        selected_display = st.selectbox("Choisir un SKU à analyser :", sku_list)

        horizon = st.number_input("Horizon de prévision (en semaines) :", 
                                  min_value=1, max_value=12, value=4)

        if selected_display:
            # Retrouver le Sku
            selected_sku = sku_details[
                sku_details["display"] == selected_display
            ]["Sku"].values[0]

            try:
                forecast_df = get_sku_forecast(
                    data, 
                    sku=selected_sku, 
                    horizon=horizon
                )

                if forecast_df.empty or forecast_df[forecast_df['kind']=='historical'].empty:
                    st.info("Aucune donnée de vente historique trouvée pour ce SKU.")
                else:
                    st.subheader(f"Historique et Prévision pour {selected_sku}")

                    chart = alt.Chart(forecast_df).mark_line(point=True).encode(
                        x=alt.X('period', title='Période'),
                        y=alt.Y('total_units', title='Unités Vendues'),
                        color=alt.Color('kind', title='Type', 
                                        scale={"domain": ["historical", "forecast"],
                                               "range": ["blue", "red"]}),
                        tooltip=['period', 'total_units', 'kind']
                    ).interactive()

                    st.altair_chart(chart, use_container_width=True)

            except Exception as e:
                st.error(f"Une erreur est survenue lors de la prévision : {e}")