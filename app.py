import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import folium
from streamlit_folium import folium_static
import json
import io

# Configuration de la page
st.set_page_config(
    page_title="Analyse Climatique Cameroun",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Style CSS personnalisé
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stMetric {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    h1, h2, h3 {
        color: #2c3e50;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    .sidebar .sidebar-content {
        background-color: #f0f2f6;
    }
    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: #ffffff;
        color: #2c3e50;
        text-align: center;
        padding: 10px;
        font-size: 12px;
        border-top: 1px solid #eaeaea;
    }
    </style>
    """, unsafe_allow_html=True)

# --- CHARGEMENT DES DONNÉES ---
@st.cache_data
def load_data():
    df = pd.read_csv("dataset_climat.csv")
    df.columns = [col.strip() for col in df.columns]
    for col in df.select_dtypes(include='object').columns:
        df[col] = df[col].astype(str).str.strip().str.lower()
    
    regional_means = pd.read_csv('regional_means.csv')
    seasonal_means = pd.read_csv('seasonal_means.csv')
    
    with open('cameroon_regions_cleaned.geojson', 'r') as f:
        geojson_data = json.load(f)
        
    return df, regional_means, seasonal_means, geojson_data

df, regional_means, seasonal_means, geojson_data = load_data()

# --- NAVIGATION SIDEBAR ---
st.sidebar.image("carte_climatique.png", use_container_width=True)
st.sidebar.title("Carte climatique des regions du Cameroun")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation principale",
    ["🌍 Carte Interactive", "📊 Vue d'ensemble", "📈 Analyse Univariée", "📉 Analyse Bivariée", "🧬 Analyse Multivariée", "🌡️ Moyennes Régionales", "📑 Rapport & Exports"]
)

st.sidebar.markdown("---")
st.sidebar.markdown("""
    ### À propos de l'application
    Cette application interactive offre une exploration approfondie des données climatiques du Cameroun. Elle permet de visualiser les tendances régionales et saisonnières de variables clés telles que la température, les précipitations, l'humidité et la vitesse du vent. Idéale pour les chercheurs, étudiants et décideurs, elle facilite la compréhension des dynamiques climatiques locales.
    """)

# --- VARIABLES ---
numeric_vars = ["temperature_moyenne", "precipitations", "humidite", "vitesse_vent"]
cat_vars = ["region", "saison"]

# --- PAGES ---

if page == "🌍 Carte Interactive":
    st.title("Carte Interactive du Climat par Région")
    st.markdown("Visualisez les indicateurs climatiques moyens sur la carte du Cameroun.")
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.subheader("Paramètres")
        var_to_map = st.selectbox("Variable à afficher :", numeric_vars, format_func=lambda x: x.replace('_', ' ').title())
        season_filter = st.selectbox("Saison :", ["Toutes", "Saison des pluies", "Saison sèche"])
        
    with col2:
        if season_filter == "Toutes":
            map_data = regional_means
        else:
            s_val = "saison_des_pluies" if season_filter == "Saison des pluies" else "saison_sèche"
            map_data = seasonal_means[seasonal_means['saison'] == s_val]
            
        m = folium.Map(location=[7.3697, 12.3547], zoom_start=6, tiles="cartodbpositron")
        
        folium.Choropleth(
            geo_data=geojson_data,
            name="choropleth",
            data=map_data,
            columns=["region_map", var_to_map],
            key_on="feature.properties.adm1_name1",
            fill_color="YlOrRd",
            fill_opacity=0.7,
            line_opacity=0.2,
            legend_name=f"{var_to_map.replace('_', ' ').title()} Moyenne",
            nan_fill_color="white"
        ).add_to(m)
        
        data_dict = map_data.set_index('region_map')[numeric_vars].to_dict('index')
        for feature in geojson_data['features']:
            name = feature['properties']['adm1_name1']
            if name in data_dict:
                info = data_dict[name]
                tooltip_text = f"<b>Région:</b> {name}<br>"
                for v in numeric_vars:
                    tooltip_text += f"<b>{v.replace('_', ' ').title()}:</b> {info[v]:.2f}<br>"
                folium.GeoJson(feature, style_function=lambda x: {'fillColor': 'transparent', 'color':'black', 'weight': 0.5}, tooltip=folium.Tooltip(tooltip_text)).add_to(m)

        folium_static(m, width=900, height=600)

elif page == "📊 Vue d'ensemble":
    st.title("Aperçu du Jeu de Données")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Observations", df.shape[0])
    col2.metric("Variables", df.shape[1])
    col3.metric("Régions", df['region'].nunique())
    col4.metric("Valeurs Manquantes", df.isna().sum().sum())
    st.subheader("Extrait des données")
    st.dataframe(df.head(15), use_container_width=True)
    st.subheader("Statistiques Descriptives")
    st.dataframe(df.describe().T.style.background_gradient(cmap='Greens'), use_container_width=True)

elif page == "📈 Analyse Univariée":
    st.title("Analyse Univariée")
    st.markdown("Elle permet de décrire, résumer et comprendre la distribution (la répartition) des données de cette variable pour un échantillon.")
    tab1, tab2 = st.tabs(["Variables Numériques", "Variables Catégorielles"])
    with tab1:
        selected_num = st.selectbox("Choisir une variable numérique :", numeric_vars)
        col_l, col_r = st.columns(2)
        with col_l:
            fig, ax = plt.subplots()
            sns.histplot(df[selected_num], kde=True, color="skyblue", ax=ax)
            st.pyplot(fig)
        with col_r:
            fig, ax = plt.subplots()
            sns.boxplot(y=df[selected_num], color="lightcoral", ax=ax)
            st.pyplot(fig)
    with tab2:
        selected_cat = st.selectbox("Choisir une variable catégorielle :", cat_vars)
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.countplot(data=df, x=selected_cat, palette="viridis", ax=ax)
        plt.xticks(rotation=45)
        st.pyplot(fig)

elif page == "📉 Analyse Bivariée":
    st.title("Analyse Bivariée")
    st.markdown(" est une méthode statistique qui consiste à étudier simultanément deux variables afin de déterminer s'il existe une relation, un lien ou une dépendance entre elles.")
    analysis_type = st.selectbox("Type d'analyse :", ["Relation entre variables", "Comparaison par catégorie", "Matrice de Corrélation"])
    if analysis_type == "Relation entre variables":
        c1, c2 = st.columns(2)
        var_x = c1.selectbox("Variable X :", numeric_vars, index=0)
        var_y = c2.selectbox("Variable Y :", numeric_vars, index=1)
        hue_var = st.selectbox("Colorer par :", ["Aucun"] + cat_vars)
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.scatterplot(data=df, x=var_x, y=var_y, hue=None if hue_var=="Aucun" else hue_var, alpha=0.7, ax=ax)
        st.pyplot(fig)
    elif analysis_type == "Comparaison par catégorie":
        c1, c2 = st.columns(2)
        num_v = c1.selectbox("Variable Numérique :", numeric_vars)
        cat_v = c2.selectbox("Variable Catégorielle :", cat_vars)
        fig, ax = plt.subplots(figsize=(12, 6))
        sns.boxplot(data=df, x=cat_v, y=num_v, palette="Set2", ax=ax)
        plt.xticks(rotation=45)
        st.pyplot(fig)
    elif analysis_type == "Matrice de Corrélation":
        corr = df[numeric_vars].corr()
        fig, ax = plt.subplots(figsize=(8, 6))
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", ax=ax)
        st.pyplot(fig)

elif page == "🧬 Analyse Multivariée":
    st.title("Analyse Multivariée")
    st.markdown("est une méthode statistique qui consiste à analyser simultanément plusieurs variables (trois ou plus) pour observer leurs interactions et leur influence conjointe sur un phénomène.")
    
    st.subheader("Pairplot des variables climatiques")
    hue_mult = st.selectbox("Colorer par :", cat_vars, key="multi_hue")
    fig = sns.pairplot(df, vars=numeric_vars, hue=hue_mult, palette="husl", diag_kind="kde")
    st.pyplot(fig)
    
    st.subheader("Analyse en Composantes Principales (Aperçu)")
    st.info("Cette section permet de visualiser la variance expliquée par les variables.")
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(df[numeric_vars].corr(), annot=True, cmap="YlGnBu", ax=ax)
    st.pyplot(fig)

elif page == "🌡️ Moyennes Régionales":
    st.title("Données Climatiques Globales Moyennes")
    st.subheader("Tableau Récapitulatif")
    st.dataframe(regional_means.style.background_gradient(cmap='Blues'), use_container_width=True)
    var_comp = st.selectbox("Variable à comparer :", numeric_vars)
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=regional_means, x='region', y=var_comp, palette="magma", ax=ax)
    ax.set_ylabel(var_comp.replace('_', ' ').title())
    st.pyplot(fig)

elif page == "📑 Rapport & Exports":
    st.title("Rapport Analytique & Exportations")
    
    col_exp1, col_exp2 = st.columns(2)
    
    with col_exp1:
        st.subheader("Export des Données")
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("Télécharger le Dataset (CSV)", csv, "dataset_climat_final.csv", "text/csv")
        
        means_csv = regional_means.to_csv(index=False).encode('utf-8')
        st.download_button("Télécharger les Moyennes Régionales (CSV)", means_csv, "moyennes_regionales.csv", "text/csv")

    with col_exp2:
        st.subheader("Rapport de Qualité")
        quality_df = pd.DataFrame({
            'Variable': df.columns,
            'Type': df.dtypes.astype(str).values,
            'Manquants': df.isna().sum().values,
            'Uniques': df.nunique().values
        })
        st.dataframe(quality_df, use_container_width=True)
        
    st.markdown("---")
    st.subheader("Analyse Quantitative et Catégorielle")
    
    st.write("**Analyse Quantitative :**")
    st.dataframe(df[numeric_vars].describe().T, use_container_width=True)
    
    st.write("**Analyse Catégorielle :**")
    for cat in cat_vars:
        st.write(f"Répartition pour {cat} :")
        st.write(df[cat].value_counts(normalize=True) * 100)

# Footer
st.markdown(f"""
    <div class="footer">
        Application d'Analyse Climatique du Cameroun | © 2026 Fouedjeu Feudjou Larissa | Master 1 DS - Saint Jean Ingénieur
    </div>
    """, unsafe_allow_html=True)
