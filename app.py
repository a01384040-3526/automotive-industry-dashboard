
%%writefile app.py

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import io

# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Automotive Industry Dashboard",
    page_icon="🚗",
    layout="wide"
)

# ==========================================================
# TITLE
# ==========================================================

st.title("Automotive Industry Dashboard")

st.markdown(
    """
    Explore Mexico's automotive industry through vehicle
    production and export records, brand concentration,
    vehicle segments, and long-term trends.
    """
)

st.markdown("---")

# ==========================================================
# DATA UPLOAD
# ==========================================================

uploaded_files = st.file_uploader(
    "Upload your automotive CSV dataset(s)",
    type=["csv"],
    accept_multiple_files=True
)

if uploaded_files:

    # ------------------------------------------------------
    # LOAD AND COMBINE FILES
    # ------------------------------------------------------

    dataframes = []

    for uploaded_file in uploaded_files:

        temp_df = pd.read_csv(uploaded_file)

        temp_df.columns = temp_df.columns.str.strip()

        dataframes.append(temp_df)

    df = pd.concat(
        dataframes,
        ignore_index=True
    )

    # ------------------------------------------------------
    # CHECK REQUIRED COLUMNS
    # ------------------------------------------------------

    required_columns = [
        'ANIO',
        'ID_MES',
        'MARCA',
        'MODELO',
        'TIPO',
        'SEGMENTO',
        'ID_PAIS_DESTINO',
        'UNI_VEH'
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:

        st.error(
            f"Missing required columns: {missing_columns}"
        )

        st.stop()

    # ------------------------------------------------------
    # DATA CLEANING
    # ------------------------------------------------------

    df['ANIO'] = pd.to_numeric(
        df['ANIO'],
        errors='coerce'
    )

    df['ID_MES'] = pd.to_numeric(
        df['ID_MES'],
        errors='coerce'
    )

    df['UNI_VEH'] = pd.to_numeric(
        df['UNI_VEH'],
        errors='coerce'
    )

    df = df.dropna(
        subset=['ANIO', 'ID_MES', 'UNI_VEH']
    ).copy()

    df = df[
        (df['ANIO'] >= 2005) &
        (df['ANIO'] <= 2026) &
        (df['ID_MES'].between(1, 12)) &
        (df['UNI_VEH'] >= 0)
    ].copy()

    df['ANIO'] = df['ANIO'].astype(int)

    df['ID_MES'] = df['ID_MES'].astype(int)

    # Clean destination IDs
    def clean_country_id(value):

        if pd.isna(value):
            return "Unknown"

        try:
            number = float(value)

            if number.is_integer():
                return str(int(number))

        except (ValueError, TypeError):
            pass

        return str(value).strip()

    df['ID_PAIS_DESTINO'] = (
        df['ID_PAIS_DESTINO']
        .apply(clean_country_id)
    )

    # Clean categorical columns
    categorical_columns = [
        'MARCA',
        'MODELO',
        'TIPO',
        'SEGMENTO'
    ]

    for column in categorical_columns:

        df[column] = (
            df[column]
            .fillna('Unknown')
            .astype(str)
            .str.strip()
        )

    # Create date column
    df['FECHA'] = pd.to_datetime(
        df['ANIO'].astype(str) + '-' +
        df['ID_MES'].astype(str) + '-01',
        errors='coerce'
    )

    df = df.dropna(subset=['FECHA'])

    if df.empty:

        st.warning(
            "No valid records were found in the dataset."
        )

        st.stop()

    # ------------------------------------------------------
    # DATASET INFORMATION
    # ------------------------------------------------------

    st.sidebar.header("Dataset Information")

    st.sidebar.write(
        f"Records: {len(df):,}"
    )

    st.sidebar.write(
        f"Years: {df['ANIO'].min()}–{df['ANIO'].max()}"
    )

    # ------------------------------------------------------
    # SIDEBAR FILTERS
    # ------------------------------------------------------

    st.sidebar.header("Dashboard Filters")

    years = sorted(df['ANIO'].unique())

    selected_years = st.sidebar.multiselect(
        "Select Year(s)",
        options=years,
        default=years
    )

    brands = sorted(df['MARCA'].unique())

    selected_brands = st.sidebar.multiselect(
        "Select Brand(s)",
        options=brands,
        default=brands
    )

    types = sorted(df['TIPO'].unique())

    selected_types = st.sidebar.multiselect(
        "Select Vehicle Type(s)",
        options=types,
        default=types
    )

    segments = sorted(df['SEGMENTO'].unique())

    selected_segments = st.sidebar.multiselect(
        "Select Segment(s)",
        options=segments,
        default=segments
    )

    countries = sorted(
        df['ID_PAIS_DESTINO'].unique()
    )

    selected_countries = st.sidebar.multiselect(
        "Select Destination ID(s)",
        options=countries,
        default=countries
    )

    # ------------------------------------------------------
    # FILTER DATA
    # ------------------------------------------------------

    filtered_df = df[
        (df['ANIO'].isin(selected_years)) &
        (df['MARCA'].isin(selected_brands)) &
        (df['TIPO'].isin(selected_types)) &
        (df['SEGMENTO'].isin(selected_segments)) &
        (
            df['ID_PAIS_DESTINO'].isin(
                selected_countries
            )
        )
    ].copy()

    if filtered_df.empty:

        st.warning(
            "No records match the selected filters. "
            "Please change your filters."
        )

        st.stop()

    # ======================================================
    # KPI METRICS
    # ======================================================

    st.header("Key Performance Indicators")

    total_vehicles = filtered_df['UNI_VEH'].sum()

    total_brands = filtered_df['MARCA'].nunique()

    total_models = filtered_df['MODELO'].nunique()

    total_destinations = (
        filtered_df['ID_PAIS_DESTINO'].nunique()
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Vehicle Units",
        f"{total_vehicles:,.0f}"
    )

    col2.metric(
        "Brands",
        f"{total_brands:,}"
    )

    col3.metric(
        "Models",
        f"{total_models:,}"
    )

    col4.metric(
        "Destination IDs",
        f"{total_destinations:,}"
    )

    st.markdown("---")

    # ======================================================
    # CHART 1: MONTHLY TREND
    # ======================================================

    st.header("Vehicle Trends")

    monthly_data = (
        filtered_df.groupby('FECHA')['UNI_VEH']
        .sum()
        .reset_index()
        .sort_values('FECHA')
    )

    fig_trend = px.line(
        monthly_data,
        x='FECHA',
        y='UNI_VEH',
        markers=True,
        title='Monthly Vehicle Units Over Time'
    )

    fig_trend.update_layout(
        xaxis_title="Date",
        yaxis_title="Vehicle Units",
        hovermode="x unified"
    )

    st.plotly_chart(
        fig_trend,
        use_container_width=True
    )

    # ======================================================
    # NEW CHART 1: ANNUAL VEHICLE UNITS
    # ======================================================

    st.header("Long-Term Industry Evolution")

    annual_data = (
        filtered_df.groupby('ANIO')['UNI_VEH']
        .sum()
        .reset_index()
        .sort_values('ANIO')
    )

    fig_annual = px.line(
        annual_data,
        x='ANIO',
        y='UNI_VEH',
        markers=True,
        title='Annual Vehicle Units'
    )

    fig_annual.update_layout(
        xaxis_title="Year",
        yaxis_title="Vehicle Units",
        hovermode="x unified"
    )

    st.plotly_chart(
        fig_annual,
        use_container_width=True
    )

    # ======================================================
    # NEW CHART 2: YEAR-OVER-YEAR GROWTH
    # ======================================================

    growth_data = annual_data.copy()

    growth_data['PREVIOUS_YEAR'] = (
        growth_data['ANIO'].shift(1)
    )

    growth_data['GROWTH_PCT'] = (
        growth_data['UNI_VEH'].pct_change() * 100
    )

    # Avoid comparing non-consecutive years
    growth_data.loc[
        growth_data['ANIO'] !=
        growth_data['PREVIOUS_YEAR'] + 1,
        'GROWTH_PCT'
    ] = np.nan

    growth_data = growth_data.dropna(
        subset=['GROWTH_PCT']
    )

    fig_growth = px.bar(
        growth_data,
        x='ANIO',
        y='GROWTH_PCT',
        title='Annual Growth in Vehicle Units (%)',
        text='GROWTH_PCT'
    )

    fig_growth.update_layout(
        xaxis_title="Year",
        yaxis_title="Growth (%)"
    )

    fig_growth.update_traces(
        texttemplate='%{text:.1f}%',
        textposition='outside'
    )

    st.plotly_chart(
        fig_growth,
        use_container_width=True
    )

    # ======================================================
    # CHART 2: TOP BRANDS
    # ======================================================

    st.header("Brand Analysis")

    brand_data = (
        filtered_df.groupby('MARCA')['UNI_VEH']
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )

    fig_brand = px.bar(
        brand_data,
        x='UNI_VEH',
        y='MARCA',
        orientation='h',
        title='Top 10 Brands by Vehicle Units',
        text='UNI_VEH'
    )

    fig_brand.update_layout(
        yaxis={'categoryorder': 'total ascending'},
        xaxis_title="Vehicle Units",
        yaxis_title="Brand"
    )

    fig_brand.update_traces(
        texttemplate='%{text:,.0f}',
        textposition='outside'
    )

    st.plotly_chart(
        fig_brand,
        use_container_width=True
    )

    # ======================================================
    # CHART 3: VEHICLE TYPE
    # ======================================================

    st.header("Vehicle Type Analysis")

    type_data = (
        filtered_df.groupby('TIPO')['UNI_VEH']
        .sum()
        .sort_values(ascending=True)
        .reset_index()
    )

    fig_type = px.bar(
        type_data,
        x='UNI_VEH',
        y='TIPO',
        orientation='h',
        title='Vehicle Units by Type',
        text='UNI_VEH'
    )

    fig_type.update_layout(
        xaxis_title="Vehicle Units",
        yaxis_title="Vehicle Type",
        yaxis={'categoryorder': 'total ascending'}
    )

    fig_type.update_traces(
        texttemplate='%{text:,.0f}',
        textposition='outside'
    )

    st.plotly_chart(
        fig_type,
        use_container_width=True
    )

    # ======================================================
    # NEW CHART 3: VEHICLE TYPE EVOLUTION
    # ======================================================

    type_evolution = (
        filtered_df.groupby(
            ['ANIO', 'TIPO']
        )['UNI_VEH']
        .sum()
        .reset_index()
    )

    fig_type_evolution = px.area(
        type_evolution,
        x='ANIO',
        y='UNI_VEH',
        color='TIPO',
        title='Vehicle Type Evolution Over Time'
    )

    fig_type_evolution.update_layout(
        xaxis_title="Year",
        yaxis_title="Vehicle Units"
    )

    st.plotly_chart(
        fig_type_evolution,
        use_container_width=True
    )

    # ======================================================
    # CHART 4: VEHICLE SEGMENTS
    # ======================================================

    st.header("Vehicle Segment Analysis")

    segment_data = (
        filtered_df.groupby('SEGMENTO')['UNI_VEH']
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    fig_segment = px.bar(
        segment_data,
        x='SEGMENTO',
        y='UNI_VEH',
        title='Vehicle Units by Segment',
        color='SEGMENTO'
    )

    st.plotly_chart(
        fig_segment,
        use_container_width=True
    )

    # ======================================================
    # NEW CHART 4: SEGMENT EVOLUTION
    # ======================================================

    segment_evolution = (
        filtered_df.groupby(
            ['ANIO', 'SEGMENTO']
        )['UNI_VEH']
        .sum()
        .reset_index()
    )

    # Keep the 6 largest segments
    top_segments = (
        segment_evolution.groupby('SEGMENTO')['UNI_VEH']
        .sum()
        .nlargest(6)
        .index
    )

    segment_evolution['SEGMENTO_GRAFICA'] = (
        segment_evolution['SEGMENTO']
        .where(
            segment_evolution['SEGMENTO'].isin(
                top_segments
            ),
            'Other segments'
        )
    )

    segment_evolution = (
        segment_evolution.groupby(
            ['ANIO', 'SEGMENTO_GRAFICA']
        )['UNI_VEH']
        .sum()
        .reset_index()
    )

    fig_segment_evolution = px.area(
        segment_evolution,
        x='ANIO',
        y='UNI_VEH',
        color='SEGMENTO_GRAFICA',
        title='Evolution of Automotive Segments'
    )

    fig_segment_evolution.update_layout(
        xaxis_title="Year",
        yaxis_title="Vehicle Units"
    )

    st.plotly_chart(
        fig_segment_evolution,
        use_container_width=True
    )

    # ======================================================
    # CHART 5: TOP 10 VEHICLE MODELS
    # ======================================================

    st.header("Vehicle Model Analysis")

    model_data = (
        filtered_df.groupby(
            ['MARCA', 'MODELO']
        )['UNI_VEH']
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )

    model_data['MARCA_MODELO'] = (
        model_data['MARCA'] + ' - ' +
        model_data['MODELO']
    )

    fig_model = px.bar(
        model_data,
        x='UNI_VEH',
        y='MARCA_MODELO',
        orientation='h',
        title='Top 10 Vehicle Models by Units',
        text='UNI_VEH'
    )

    fig_model.update_layout(
        yaxis={'categoryorder': 'total ascending'},
        xaxis_title="Vehicle Units",
        yaxis_title="Brand and Model"
    )

    fig_model.update_traces(
        texttemplate='%{text:,.0f}',
        textposition='outside'
    )

    st.plotly_chart(
        fig_model,
        use_container_width=True
    )

    # ======================================================
    # CHART 6: VEHICLE SEGMENTS OVER TIME
    # ======================================================

    segment_month = (
        filtered_df.groupby(
            ['FECHA', 'SEGMENTO']
        )['UNI_VEH']
        .sum()
        .reset_index()
    )

    fig_segment_trend = px.line(
        segment_month,
        x='FECHA',
        y='UNI_VEH',
        color='SEGMENTO',
        title='Vehicle Segment Evolution Over Time'
    )

    st.plotly_chart(
        fig_segment_trend,
        use_container_width=True
    )

    # ======================================================
    # NEW CHART 5: BRAND MARKET SHARE EVOLUTION
    # ======================================================

    st.header("Industry Structure and Concentration")

    brand_year = (
        filtered_df.groupby(
            ['ANIO', 'MARCA']
        )['UNI_VEH']
        .sum()
        .reset_index()
    )

    brand_year['ANNUAL_TOTAL'] = (
        brand_year.groupby('ANIO')['UNI_VEH']
        .transform('sum')
    )

    brand_year['SHARE_PCT'] = (
        brand_year['UNI_VEH'] /
        brand_year['ANNUAL_TOTAL'] * 100
    )

    top_brands = (
        brand_year.groupby('MARCA')['UNI_VEH']
        .sum()
        .nlargest(5)
        .index
    )

    brand_year['BRAND_GROUP'] = (
        brand_year['MARCA']
        .where(
            brand_year['MARCA'].isin(top_brands),
            'Other brands'
        )
    )

    brand_share = (
        brand_year.groupby(
            ['ANIO', 'BRAND_GROUP']
        )['SHARE_PCT']
        .sum()
        .reset_index()
    )

    fig_brand_share = px.area(
        brand_share,
        x='ANIO',
        y='SHARE_PCT',
        color='BRAND_GROUP',
        title='Brand Share Evolution (%)'
    )

    fig_brand_share.update_layout(
        xaxis_title="Year",
        yaxis_title="Share of Vehicle Units (%)"
    )

    st.plotly_chart(
        fig_brand_share,
        use_container_width=True
    )

    # ======================================================
    # NEW CHART 6: BRAND CONCENTRATION (HHI)
    # ======================================================

    hhi_data = (
        brand_year.groupby('ANIO')['SHARE_PCT']
        .apply(lambda shares: (shares ** 2).sum())
        .reset_index(name='HHI')
    )

    fig_hhi = px.line(
        hhi_data,
        x='ANIO',
        y='HHI',
        markers=True,
        title='Automotive Brand Concentration (HHI)'
    )

    fig_hhi.update_layout(
        xaxis_title="Year",
        yaxis_title="HHI (based on percentage shares)"
    )

    st.plotly_chart(
        fig_hhi,
        use_container_width=True
    )

    st.caption(
        "A higher HHI indicates that vehicle units are more "
        "concentrated among fewer brands. This is a measure "
        "of concentration, not a direct measure of competitiveness."
    )

    # ======================================================
    # NEW CHART 7: DESTINATION ID EVOLUTION
    # ======================================================

    st.header("Destination Structure")

    destination_data = (
        filtered_df.groupby(
            ['ANIO', 'ID_PAIS_DESTINO']
        )['UNI_VEH']
        .sum()
        .reset_index()
    )

    top_destinations = (
        destination_data.groupby(
            'ID_PAIS_DESTINO'
        )['UNI_VEH']
        .sum()
        .nlargest(10)
        .index
    )

    destination_data = destination_data[
        destination_data['ID_PAIS_DESTINO'].isin(
            top_destinations
        )
    ].copy()

    destination_data['DESTINATION_ID'] = (
        'Destination ID ' +
        destination_data['ID_PAIS_DESTINO'].astype(str)
    )

    fig_destination = px.line(
        destination_data,
        x='ANIO',
        y='UNI_VEH',
        color='DESTINATION_ID',
        markers=True,
        title='Evolution of Top 10 Destination IDs'
    )

    fig_destination.update_layout(
        xaxis_title="Year",
        yaxis_title="Vehicle Units"
    )

    st.plotly_chart(
        fig_destination,
        use_container_width=True
    )

    st.caption(
        "Destination IDs are shown because country names "
        "are not available in the dataset."
    )

    # ======================================================
    # DATA TABLE
    # ======================================================

    st.header("Dataset Explorer")

    st.dataframe(
        filtered_df.drop(
            columns=['FECHA'],
            errors='ignore'
        ),
        use_container_width=True
    )

    # ======================================================
    # DOWNLOAD FILTERED DATA
    # ======================================================

    csv = filtered_df.to_csv(
        index=False
    ).encode('utf-8')

    st.download_button(
        label="Download Filtered Dataset",
        data=csv,
        file_name="automotive_filtered_data.csv",
        mime="text/csv"
    )

else:

    st.info(
        "Upload your automotive dataset to start exploring "
        "the dashboard."
    )
