import streamlit as st
import pandas as pd
import plotly.express as px

# 1. Page Configuration
st.set_page_config(page_title="Road Safety Analytics", layout="wide")

st.title("Road Safety Analytics Portal")
st.markdown("Advanced analytical insights and data quality tracking based on the Gold layer star schema.")

# 2. Load Gold Data with cache clearing safety
@st.cache_data
def load_gold_data():
    fact = pd.read_csv("gold_fact_accidents.csv")
    loc = pd.read_csv("gold_dim_location.csv")
    temps = pd.read_csv("gold_dim_temps.csv")
    return fact.merge(loc, on="Num_Acc", how="inner").merge(temps, on="Num_Acc", how="inner")

df = load_gold_data()

# ------------------------------------------------------------------
# SIDEBAR: INTERACTIVE FILTERS
# ------------------------------------------------------------------
st.sidebar.header("Global Filters")

available_routes = sorted(df['categorie_route'].dropna().unique()) if 'categorie_route' in df.columns else []
selected_routes = st.sidebar.multiselect("Road Category", options=available_routes, default=available_routes)

available_surfaces = sorted(df['etat_surface'].dropna().unique()) if 'etat_surface' in df.columns else []
selected_surfaces = st.sidebar.multiselect("Surface Condition", options=available_surfaces, default=available_surfaces)

max_points = st.sidebar.slider("Max map data points", min_value=500, max_value=10000, value=2000, step=500)

# Apply filters safely
if 'categorie_route' in df.columns and 'etat_surface' in df.columns:
    df_filtered = df[
        (df['categorie_route'].isin(selected_routes)) & 
        (df['etat_surface'].isin(selected_surfaces))
    ]
else:
    df_filtered = df.copy()

# TABS CREATION
tab1, tab2 = st.tabs(["Analytical Dashboard", "Data Quality & Profiling"])

# ==================================================================
# TAB 1: ANALYTICAL DASHBOARD
# ==================================================================
with tab1:
    kpi1, kpi2, kpi3 = st.columns(3)
    with kpi1: st.metric("Total Accidents (Filtered)", f"{len(df_filtered):,}")
    with kpi2: st.metric("Involved Users", f"{df_filtered['nb_usagers_impliques'].sum():,}" if 'nb_usagers_impliques' in df_filtered.columns else "0")
    with kpi3: st.metric("Involved Vehicles", f"{df_filtered['nb_vehicules_impliques'].sum():,}" if 'nb_vehicules_impliques' in df_filtered.columns else "0")

    st.write("---")

    # Row 1: Road Categories and Time Slots
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Accidents by Road Category")
        if 'categorie_route' in df_filtered.columns:
            route_data = df_filtered['categorie_route'].value_counts().reset_index()
            route_data.columns = ['Road Category', 'Number of Accidents']
            fig_route = px.bar(route_data, x='Road Category', y='Number of Accidents', color='Road Category', template="plotly_dark")
            st.plotly_chart(fig_route, use_container_width=True)
        else:
            st.info("Road category data unavailable.")

    with col2:
        st.subheader("Accidents by Time of Day")
        if 'tranche_horaire' in df_filtered.columns:
            time_data = df_filtered['tranche_horaire'].value_counts().reset_index()
            time_data.columns = ['Time Slot', 'Number of Accidents']
            fig_time = px.pie(time_data, names='Time Slot', values='Number of Accidents', hole=0.4, template="plotly_dark")
            st.plotly_chart(fig_time, use_container_width=True)
        else:
            st.info("Time slot data unavailable.")

    st.write("---")

    # Row 2: Monthly Histogram and Weather Analysis
    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Monthly Trend (Chronological)")
        # Fallback check to prevent the KeyError you experienced
        if 'mois_num' in df_filtered.columns and 'month' in df_filtered.columns:
            monthly_data = df_filtered.groupby(['mois_num', 'month']).size().reset_index(name='Number of Accidents')
            monthly_data = monthly_data.sort_values('mois_num')
            fig_month = px.bar(monthly_data, x='month', y='Number of Accidents', template="plotly_dark", color_discrete_sequence=['#4A90E2'])
            fig_month.update_layout(xaxis_title="Month", yaxis_title="Number of Accidents")
            st.plotly_chart(fig_month, use_container_width=True)
        elif 'month' in df_filtered.columns:
            monthly_data = df_filtered['month'].value_counts().reset_index()
            monthly_data.columns = ['month', 'Number of Accidents']
            fig_month = px.bar(monthly_data, x='month', y='Number of Accidents', template="plotly_dark")
            st.plotly_chart(fig_month, use_container_width=True)
        else:
            st.info("Temporal trend data unavailable.")

    with col4:
        st.subheader("Accidents by Weather Condition")
        if 'weather' in df_filtered.columns:
            weather_data = df_filtered['weather'].value_counts().reset_index()
            weather_data.columns = ['Weather Condition', 'Number of Accidents']
            fig_weather = px.bar(weather_data, x='Number of Accidents', y='Weather Condition', orientation='h', template="plotly_dark", color='Weather Condition')
            st.plotly_chart(fig_weather, use_container_width=True)
        else:
            st.info("Weather data unavailable.")

    st.write("---")

    # Geographic Mapping
    st.subheader("Accident Geographic Localization")
    st.markdown(f"Showing the first {max_points} accidents matching current filters.")
    if 'latitude' in df_filtered.columns and 'longitude' in df_filtered.columns:
        df_map = df_filtered.dropna(subset=['latitude', 'longitude']).head(max_points)
        if not df_map.empty:
            st.map(df_map)
        else:
            st.warning("No geographical data matches the selected filters.")
    else:
        st.info("Coordinates unavailable.")

# ==================================================================
# TAB 2: DATA QUALITY & PROFILING (PART 1)
# ==================================================================
with tab2:
    st.subheader("Initial Data Profiling Summary")
    st.markdown("This section details the critical missing values identified during Part 1 and the engineering decisions applied to the Silver Layer.")
    
    profiling_data = {
        "Table": ["lieux", "lieux", "usagers", "caract", "vehicules"],
        "Column": ["v2", "lartpc", "an_nais", "lat / long", "motor"],
        "Issue / Missing %": ["91.2% Missing Values", "99.1% Missing Values", "2.3% Missing Values", "Comma format instead of Dot", "Presence of sentinel codes (0, -1)"],
        "Transformation Strategy (Silver Layer)": ["Dropped column entirely due to low completeness", "Dropped column entirely due to low completeness", "Dropped rows containing missing birth years (low impact)", "Replaced commas with dots and casted to float", "Mapped numerical codes to explicit text ('Unknown')"]
    }
    st.table(pd.DataFrame(profiling_data))