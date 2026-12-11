import streamlit as st
import pandas as pd
import sql_queries as sql
import altair as alt
import os
from html import escape
from decimal import Decimal
from dotenv import load_dotenv
import mysql.connector
import sql_queries as sql
import importlib
importlib.reload(sql)

load_dotenv()

def get_connection():
    return mysql.connector.connect(host=os.getenv("MYSQL_HOST", "localhost"), user=os.getenv("MYSQL_USER"), password=os.getenv("MYSQL_PASSWORD"), database=os.getenv("MYSQL_DATABASE"))

# ============================================
# 1. PAGE CONFIGURATION
# ============================================

st.set_page_config(
    page_title="Market Intelligence",
    page_icon="🦜",
    layout="wide"
)

# ============================================
# 2. CHART COLOR PALETTE
# ============================================

CHART_COLORS = [
    "#FFBF00",  # Amber
    "#CFB53B",  # Muted gold
    "#E0B0FF",  # Mauve
    "#CCFF00",  # Chartreuse
    "#FF6B00",  # Electric orange
    "#F900FF",  # Electric magenta
    "#5200FF"   # Electric violet
]

# ============================================
# 3. CHART BACKGROUND
# ============================================

CHART_BACKGROUND = "#7d99aa"

# ============================================
# 4. CUSTOM CSS
# ============================================

st.markdown("""
<style>

/* =================================
   FONTS
================================= */

@import url('https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@300;400;500&display=swap');

:root {
    /* ORIGINAL PALETTE */
    --amber: #FFBF00;
    --gold: #CFB53B;
    --mauve: #E0B0FF;

    /* DARK BACKGROUNDS */
    --background: #7d99aa; /*#262A34*/
    --chart-background: #7d99aa; /*#262A34*/

    /* ELECTROPOP PALETTE */
    --chartreuse: #CCFF00;
    --electric-orange: #FFC067;
    --electric-magenta: #F900FF;
    --electric-violet: #5200FF;

    /* NEUTRALS */
    --black: #FFFFF4;
    --white: #FFFFF4;
    --warm-gray: #D6D0C5;

    /* TYPOGRAPHY */
    --font-primary: "Helvetica Neue", Helvetica, Arial, sans-serif;
    --font-mono: "Roboto Mono", monospace;
}

/* =================================
   APPLICATION BACKGROUND
================================= */

.stApp {
    background-color: var(--background);
    color: var(--black);
}

/* =================================
   CONSISTENT PAGE MARGINS
================================= */

.block-container {
    max-width: 1000px;
    padding-top: 1.5rem;
    padding-bottom: 4rem;
    padding-left: 6rem;
    padding-right: 6rem;
}

/* =================================
   STREAMLIT HEADER / TOP BAR
================================= */

header[data-testid="stHeader"] {
    background: transparent !important;
}

[data-testid="stToolbar"] {
    background: transparent !important;
}

[data-testid="stDecoration"] {
    background-color: var(--background) !important;
}

/* =================================
   TYPOGRAPHY
================================= */

h1, h2, h3, h4 {
    font-family: var(--font-primary) !important;
    font-weight: 300 !important;
    color: var(--black) !important;
}

h1 {
    font-size: 38px !important;
}

h2 {
    font-size: 27px !important;
}

h3 {
    font-size: 21px !important;
}

p, label, li {
    font-family: var(--font-primary);
    font-weight: 400;
    color: var(--black);
    line-height: 1.6;
}

p {
    font-size: 15px;
}

/* =================================
   NARRATIVE TEXT
================================= */

.narrative {
    font-family: var(--font-primary);
    font-size: 16px;
    font-weight: 300;
    line-height: 1.7;
    color: var(--black);
    max-width: 900px;
    margin-bottom: 0.25rem;
}

/* =================================
   CHART TITLES
================================= */

.chart-title {
    font-family: var(--font-mono);
    font-size: 16px;
    font-weight: 375;
    color: var(--black);
    margin-top: 1.5rem;
    margin-bottom: 0.5rem;
}

.chart-subtitle {
    font-family: var(--font-primary);
    font-size: 13px;
    font-weight: 300;
    color: var(--warm-gray);
    margin-bottom: 1rem;
}

/* =================================
   KPI NUMBERS
================================= */

[data-testid="stMetricValue"] {
    font-family: var(--font-mono);
    font-size: 26px;
    font-weight: 300;
    color: var(--black);
}

[data-testid="stMetricLabel"] {
    font-family: var(--font-primary);
    font-size: 13px;
    font-weight: 300;
    color: var(--black);
}

/* =================================
   BUTTONS
================================= */

 .stButton > button,
.stFormSubmitButton > button,
.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background-color: #BCE7FF !important; /* FCFFF0*/
    color: #202020 !important;
    border: none !important;
    border-radius: 5px;
    font-family: var(--font-primary);
    font-size: 14px;
    font-weight: 400;
    transition: none;
}
.stButton > button p,
.stFormSubmitButton > button p {
    color: #000000 !important;
}
[data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}
[data-testid="stTabs"] [role="tablist"] {
    margin-top: 12px;
    gap: 6px;
}
[data-testid="stTabs"] [role="tab"] {
    padding: 8px 12px;
    border-radius: 5px 5px 0 0;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    background-color: #B5DEF8 !important;
    color: #ffffff !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {
    color: #292929 !important;
    font-weight: 400;
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    display: none !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    border: 0px solid !important;
}

/* =================================
   INPUT FIELDS
================================= */

.stTextInput input,
.stSelectbox div[data-baseweb="select"] {
    background-color: var(--white);
    color: #262A34;
    border-radius: 5px;
    font-family: var(--font-primary);
    font-weight: 300;
}

/* =================================
   DATA TABLES
================================= */

[data-testid="stDataFrame"] {
    border: 0px solid var(--warm-gray);
    border-radius: 5px;
}

/* =================================
   CHART CONTAINERS
================================= */

[data-testid="stVegaLiteChart"] {
    background-color: var(--chart-background) !important;
    border-radius: 2px;
    border: none !important;
    overflow: hidden;
}

/* =================================
   SIDEBAR
================================= */

[data-testid="stSidebar"] {
    background-color: var(--background);
}

[data-testid="stSidebar"] * {
    color: var(--black);
}

/* =================================
   DIVIDERS
================================= */

hr {
    border-color: #39466B;
}

/* MARKET OVERVIEW KPI CARDS */
.market-kpi {
    background: #FFFFFF;
    color: #262A34;
    border-radius: 5px;
    padding: 14px 16px;
    min-height: 100px;
    box-sizing: border-box;
}

.market-kpi-label {
    font-family: var(--font-primary);
    font-size: 13px;
    font-weight: 400;
    line-height: 1.3;
    min-height: 2.6em;
    margin-bottom: 10px;
}
.market-kpi-value {
    font-family: var(--font-mono);
    font-size: clamp(20px, 2.1vw, 26px);
    font-weight: 400;
    overflow-wrap: anywhere;
    line-height: 1;
}
.review-positive, .review-negative {
    font-family: var(--font-mono);
    font-size: 17px;
    font-weight: 300;
    margin-top: 8px;
}
.review-positive { color: var(--chartreuse); }
.review-negative { color: var(--mauve); }

[data-testid="stExpander"] summary {
background-color: transparent !important;
}
</style>
""", unsafe_allow_html=True)

# ============================================
# 5. CHART CONFIGURATION
# ============================================

CHART_FONT = "Helvetica Neue"

def style_chart(chart):
    return (
        chart
        .configure(
            background=CHART_BACKGROUND
        )
        .configure_axis(
            labelFont=CHART_FONT,
            titleFont=CHART_FONT,
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight=300,
            labelColor="#FFFFF4",
            titleColor="#FFFFF4",
            gridColor="#00000062",
            domainColor="#FFFFF4",
            tickColor="#FFFFF4"
        )
        .configure_legend(
            labelFont=CHART_FONT,
            titleFont=CHART_FONT,
            labelFontSize=12,
            titleFontSize=12,
            labelColor="#FFFFF4",
            titleColor="#FFFFF4"
        )
        .configure_view(
            strokeOpacity=0
        )
    )

def chart_heading(title, subtitle=None):
    st.markdown(
        f'<div class="chart-title">{title}</div>',
        unsafe_allow_html=True
    )

    if subtitle:
        st.markdown(
            f'<div class="chart-subtitle">{subtitle}</div>',
            unsafe_allow_html=True
        )

# ============================================
# 6. APPLICATION HEADER
# ============================================

# st.title("Market Intelligence for Amazon Sellers")

# st.markdown(
#     '<div class="narrative">'
#     'Discover emerging product categories, understand consumer '
#     'demand, and identify potential market opportunities.'
#     '</div>',
#     unsafe_allow_html=True
# )

# ============================================
# 8. DATABASE CONNECTION AND QUERY EXECUTION
# ============================================

@st.cache_data(ttl=600, show_spinner=False)
def run_query(query, params=()):
    conn = get_connection()
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        df = pd.DataFrame(cursor.fetchall(), columns=[column[0] for column in cursor.description])
        for column in df.columns:
            if df[column].map(lambda value: isinstance(value, Decimal)).any():
                df[column] = pd.to_numeric(df[column], errors="coerce")
        return df
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


    # def load_query(number, keyword):
    # try:
    #     query = getattr(sql, f"query_{number}")
    #     return run_query(query, (keyword,) * {3: 2, 9: 4, 31: 2}.get(number, 1))
    # except Exception as e:
    #     st.error(f"Query {number} failed: {e}")
    #     return pd.DataFrame()
def load_query(number, keyword):
    try:
        query = getattr(sql, f"query_{number}")
        return run_query(query, (keyword,) * {3: 2, 9: 4, 11: 0, 31: 2}.get(number, 1))
    except Exception as e:
        st.error(f"Query {number} failed: {e}")
        return pd.DataFrame()


def metric_value(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df or pd.isna(df[column].iloc[0]):
        return "—"
    return f"{prefix}{float(df[column].iloc[0]):{fmt}}{suffix}"

def market_kpi(column, label, value):
    column.markdown(f'<div class="market-kpi"><div class="market-kpi-label">{escape(label)}</div><div class="market-kpi-value">{escape(value)}</div></div>', unsafe_allow_html=True)


def show_table(df, columns=None, column_config=None):
    if df.empty:
        st.info("No matching records available.")
    else:
        st.dataframe(df if columns is None else df[columns], column_config=column_config, use_container_width=True, hide_index=True)


def bar_chart(df, category, value, label, color=CHART_COLORS[0]):
    if df.empty or not df[value].notna().any():
        st.info("No chart data available.")
        return
    chart = alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=3).encode(x=alt.X(f"{value}:Q", title=label), y=alt.Y(f"{category}:N", sort="-x", title=None), tooltip=[category, alt.Tooltip(f"{value}:Q", format=",.0f")]).properties(height=350)
    st.altair_chart(style_chart(chart), use_container_width=True)

def metric_sum(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df:
        return "—"
    return f"{prefix}{df[column].sum():{fmt}}{suffix}"

def metric_max(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df:
        return "—"
    return f"{prefix}{df[column].max():{fmt}}{suffix}"

def metric_min(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df:
        return "—"
    return f"{prefix}{df[column].min():{fmt}}{suffix}"

def metric_avg(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df:
        return "—"
    return f"{prefix}{df[column].mean():{fmt}}{suffix}"

def metric_show(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df:
        return "—"
    return f"{prefix}{df[column].iloc[0]:{fmt}}{suffix}"

# ============================================
# 9. KEYWORD SELECTOR
# ============================================

search_heading = st.empty()
try:
    df_keywords = run_query("SELECT DISTINCT keyword FROM _keywords ORDER BY keyword;")
    keywords = df_keywords["keyword"].dropna().tolist()
except Exception as e:
    st.error(f"Unable to load keywords: {e}")
    st.stop()

if not keywords:
    st.warning("No keywords available in the database.")
    st.stop()

with st.form("market_search"):
    search_col, button_col = st.columns([4, 1])
    with search_col:
        selected_keyword = st.selectbox("Select a product keyword", [""] + keywords, index=0, label_visibility="collapsed")
    with button_col:
        analyze = st.form_submit_button("Analyze Market", use_container_width=True)

if analyze or "analyzed_keyword" not in st.session_state:
    st.session_state.analyzed_keyword = selected_keyword

keyword = st.session_state.analyzed_keyword
keyword = keyword.strip() or "energy gum"
search_heading.markdown(f'<h2>Showing market intelligence for <strong style="font-weight: 550;">{escape(keyword)}</strong></h2>', unsafe_allow_html=True)

st.markdown("<div style='height: 1px;'></div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["Market Overview", "Amazon", "TikTok", "Consumer Insights"])

# ============================================
# Load all queries
# ============================================

df_query_1 = load_query(1, keyword)
df_query_2 = load_query(2, keyword)
df_query_3 = load_query(3, keyword)
df_query_4 = load_query(4, keyword)
df_query_5 = load_query(5, keyword)
df_query_6 = load_query(6, keyword)
df_query_7 = load_query(7, keyword)
df_query_8 = load_query(8, keyword)
df_query_9 = load_query(9, keyword)
df_query_10 = load_query(10, keyword)
df_query_11 = load_query(11, keyword)
df_query_12 = load_query(12, keyword)
df_query_13 = load_query(13, keyword)
df_query_14 = load_query(14, keyword)
df_query_15 = load_query(15, keyword)
df_query_16 = load_query(16, keyword)
df_query_17 = load_query(17, keyword)
df_query_18 = load_query(18, keyword)
df_query_19 = load_query(19, keyword)
df_query_20 = load_query(20, keyword)
df_query_21 = load_query(21, keyword)
df_query_22 = load_query(22, keyword)
df_query_220 = load_query(220, keyword)
df_query_23 = load_query(23, keyword)
df_query_24 = load_query(24, keyword)
df_query_25 = load_query(25, keyword)
df_query_26 = load_query(26, keyword)
df_query_27 = load_query(27, keyword)
df_query_28 = load_query(28, keyword)
df_query_29 = load_query(29, keyword)
df_query_30 = load_query(30, keyword)
df_query_31 = load_query(31, keyword)
# df_query_32 = load_query(32, keyword)
# df_query_33 = load_query(33, keyword)
df_query_34 = load_query(34, keyword)

# ============================================
# 10. MARKET OVERVIEW
# ============================================

with tab1:
    st.header("Market Overview")
    col1, col2, col3, col4, col5 = st.columns(5)
    market_kpi(col1, "Total Monthly Revenue*", f"${df_query_1['monthly_revenue'].sum() + df_query_22['revenue_by_brand'].sum():,.0f}")
    market_kpi(col2, "Monthly Units Sold*", f"{df_query_1['bought_past_month'].sum() + df_query_22['units_sold_by_brand'].sum():,.0f}")
    market_kpi(col3, "Avg Margin Per Unit**", metric_avg(df_query_1, "est_profit_margin_per_unit", ",.2f", '$'))
    market_kpi(col4, "Average Price**", metric_sum(df_query_12, "avg_price", ",.2f", "$"))
    market_kpi(col5, "Months Since Launch", metric_min(df_query_34, "months_since_launch", ",.0f"))
    st.caption(f"*Total monthly revenue and monthly units sold includes both Amazon and TikTok data.")
    st.caption(f"**Average profit margin per unit and average price is Amazon-only.")
    
    chart_heading("TikTok Engagement vs. TikTok Sales", "Each point represents a related keyword.")
    
    if not df_query_11.empty:
        col1, col2 = st.columns(2)
        x_options = {"TikTok Views": "total_views", "TikTok Likes": "total_likes", "TikTok Comments": "total_comments", "TikTok Shares": "total_shares"}
        y_options = {"Estimated Monthly Revenue": "monthly_revenue", "Monthly Units Sold": "monthly_units_sold"}
        x_label = col1.selectbox("TikTok social metric", list(x_options))
        y_label = col2.selectbox("TikTok sales metric", list(y_options))
        x, y = x_options[x_label], y_options[y_label]
        plot_df = df_query_11.copy()
        plot_df[[x, y]] = plot_df[[x, y]].apply(pd.to_numeric, errors="coerce")
        plot_df = plot_df.dropna(subset=[x, y])
        if not plot_df.empty:
            chart = alt.Chart(plot_df).mark_circle(size=130, opacity=0.85).encode(x=alt.X(f"{x}:Q", title=x_label), y=alt.Y(f"{y}:Q", title=y_label), color=alt.Color("keyword:N", scale=alt.Scale(range=CHART_COLORS), legend=None), tooltip=["keyword:N", alt.Tooltip(f"{x}:Q", format=","), alt.Tooltip(f"{y}:Q", format=",.0f")]).properties(height=400)
            st.altair_chart(style_chart(chart), use_container_width=True)
        else:
            st.info("No keywords have data on both platforms for these metrics.")

    else:
        st.info("No related keyword data available.")

# ============================================
# Amazon
# ============================================

with tab2:
    st.header("Amazon Competitive Landscape")
    col1, col2, col3, col4, col5 = st.columns(5)
    market_kpi(col1, "Total Amazon Sales", metric_sum(df_query_1, "monthly_revenue", ",.0f", "$"))
    market_kpi(col2, "Top Brand Revenue Share", metric_max(df_query_15, "pct_revenue_share_by_brand", ",.1f", suffix="%"))
    market_kpi(col3, "Average Revenue Share by Brand", metric_avg(df_query_15, "pct_revenue_share_by_brand", ",.1f", suffix="%"))
    market_kpi(col4, "# Brands", metric_sum(df_query_21, "num_brands", ",.0f", ''))
    market_kpi(col5, "# Unique Products", metric_sum(df_query_20, "num_products", ",.0f", ''))

    chart_heading(f"Top Amazon Products for {escape(keyword)}")
    if not df_query_10.empty:
        bar_chart(df_query_10.head(10), "title", "bought_past_month", "Monthly purchases")

    col1, col2 = st.columns(2)

    # % share of units sold by brand
    with col1:
        # Split brands into Other category
        major_brands = df_query_15[df_query_15["pct_market_share_by_brand"] >= 2][["brand_inference", "pct_market_share_by_brand"]].copy()
        other_share = df_query_15[df_query_15["pct_market_share_by_brand"] < 2]["pct_market_share_by_brand"].sum()

        # 2. Sort major brands largest-to-smallest, then append "Other" at the end
        major_brands = major_brands.sort_values("pct_market_share_by_brand", ascending=False)

        if other_share > 0:
            other_row = pd.DataFrame({"brand_inference": ["Other"], "pct_market_share_by_brand": [other_share]})
            plot_df = pd.concat([major_brands, other_row], ignore_index=True)
        else:
            plot_df = major_brands

        chart_heading("Top Brands: Market Share (%)")

        pie_chart = alt.Chart(plot_df).mark_arc(innerRadius=50, stroke=CHART_BACKGROUND, strokeWidth=2).encode(theta=alt.Theta(field="pct_market_share_by_brand", type="quantitative"), color=alt.Color(field="brand_inference", type="nominal", scale=alt.Scale(range=CHART_COLORS), legend=alt.Legend(title=None, labelFont=CHART_FONT, labelFontSize=12, labelColor="#FFFFF4")), tooltip=["brand_inference", "pct_market_share_by_brand"]).configure(background='transparent').configure_view(strokeWidth=0)

        st.altair_chart(pie_chart, use_container_width=True)    

    # % share of units sold by product
    with col2:
        # Split products into Other category
        major_products_2 = df_query_14[df_query_14["pct_market_share"] >= 2][["title", "pct_market_share"]].copy()
        other_share_2 = df_query_14[df_query_14["pct_market_share"] < 2]["pct_market_share"].sum()

        # 2. Sort major brands largest-to-smallest, then append "Other" at the end
        major_products_2 = major_products_2.sort_values("pct_market_share", ascending=False)

        if other_share_2 > 0:
            other_row_2 = pd.DataFrame({"title": ["Other"], "pct_market_share": [other_share_2]})
            plot_df_2 = pd.concat([major_products_2, other_row_2], ignore_index=True)
        else:
            plot_df_2 = major_products_2
        plot_df_2["title_short"] = plot_df_2["title"].str[:15]

        chart_heading("Top Products: Market Share (%)")

        pie_chart_2 = alt.Chart(plot_df_2).mark_arc(innerRadius=50, stroke=CHART_BACKGROUND, strokeWidth=2).encode(theta=alt.Theta(field="pct_market_share", type="quantitative"), color=alt.Color(field="title_short", type="nominal", scale=alt.Scale(range=CHART_COLORS), legend=alt.Legend(title=None, labelFont=CHART_FONT, labelFontSize=12, labelColor="#FFFFF4")), tooltip=["title", "pct_market_share"]).configure(background='transparent').configure_view(strokeWidth=0)

        st.altair_chart(pie_chart_2, use_container_width=True)   
    
    # Show Amazon products table for the keyword
    amazon_top_prod_columns = df_query_10.columns[1:6]
    show_table(df_query_10[amazon_top_prod_columns])

    # use query_16, keyword, revenue_by_keyword
    chart_heading("Total Revenue Across Similar Keywords")
    bar_chart_2 = alt.Chart(df_query_16).mark_bar().encode(
        x=alt.X("keyword", sort=None),
        y=alt.Y("revenue_by_keyword", title="Revenue by Keyword"),
        color=alt.Color("keyword", scale=alt.Scale(range=CHART_COLORS), legend=None)
        ).configure(background='transparent').configure_view(strokeWidth=0).configure_axis(labelFont=CHART_FONT, labelFontSize=12, labelColor="#FFFFF4", titleColor="#FFFFF4")
    # bar_chart_2 = bar_chart_2.configure_axisX(labelAngle=-60)
    st.altair_chart(bar_chart_2, use_container_width=True)

# # ============================================
# # 11. Competition (QUERIES 1, 10)
# # ============================================

# # queries 15 and 16
# with tab2:
#     st.header("Competition")
#     col1, col2, col3, col4 = st.columns(4)
#     market_kpi(col1, "Top Product Market Share", metric_max(df_query_14, "pct_market_share", ",.2f", suffix="%"))
#     market_kpi(col2, "Bottom Product Market Share", metric_min(df_query_14, "pct_market_share", ",.2f", suffix="%"))
#     market_kpi(col3, "Top Brand Revenue Share", metric_max(df_query_15, "pct_revenue_share_by_brand", ",.2f", suffix="%"))
#     market_kpi(col4, "Bottom Brand Revenue Share", metric_min(df_query_15, "pct_revenue_share_by_brand", ",.2f", suffix="%"))

#     col1, col2 = st.columns(2)
#     chart_heading("Top 5 Brands")
#     # show_table(df_query_18)
#     bar_chart(df_query_18, "keyword", df_query_18.columns, social_metric, CHART_COLORS[2])


#     with col2:
#         chart_heading("Bottom 5 Brands")
#         show_table(df_query_18)

# ============================================
# TikTok
# ============================================

with tab3:
    st.header("TikTok Competitive Landscape")
    col1, col2, col3, col4 = st.columns(4)
    market_kpi(col1, "Total TikTok Sales", metric_sum(df_query_25, "revenue", ",.0f", "$"))
    market_kpi(col2, "Average Monthly Revenue", metric_avg(df_query_25, "revenue", ",.0f", "$"))
    market_kpi(col3, "# Shops", metric_sum(df_query_220, "num_shops", ",.0f", ''))
    market_kpi(col4, "# Unique Products", metric_value(df_query_23, "num_products", ",.0f"))

    chart_heading(f"Top TikTok Products for {escape(keyword)}")
    if not df_query_26.empty:
        bar_chart(df_query_26.head(10), "title", "day28_units_sold", "Monthly purchases", color=CHART_COLORS[2])

    col1, col2 = st.columns(2)

    # % share of units sold by brand - use query_22
    with col1:
        # Split brands into Other category
        major_brands = df_query_22[df_query_22["pct_market_share_by_brand"] >= 2][["brand", "pct_market_share_by_brand"]].copy()
        other_share = df_query_22[df_query_22["pct_market_share_by_brand"] < 2]["pct_market_share_by_brand"].sum()

        # 2. Sort major brands largest-to-smallest, then append "Other" at the end
        major_brands = major_brands.sort_values("pct_market_share_by_brand", ascending=False)

        if other_share > 0:
            other_row = pd.DataFrame({"brand": ["Other"], "pct_market_share_by_brand": [other_share]})
            plot_df = pd.concat([major_brands, other_row], ignore_index=True)
        else:
            plot_df = major_brands

        chart_heading("Top TikTok Brands: Market Share (%)")

        pie_chart = alt.Chart(plot_df).mark_arc(innerRadius=50, stroke=CHART_BACKGROUND, strokeWidth=2).encode(theta=alt.Theta(field="pct_market_share_by_brand", type="quantitative"), color=alt.Color(field="brand", type="nominal", scale=alt.Scale(range=CHART_COLORS), legend=alt.Legend(title=None, labelFont=CHART_FONT, labelFontSize=12, labelColor="#FFFFF4")), tooltip=["brand", "pct_market_share_by_brand"]).configure(background='transparent').configure_view(strokeWidth=0)

        st.altair_chart(pie_chart, use_container_width=True)    

    # % share of units sold by product - use query_23 for TikTok products
    with col2:
        # Split products into Other category
        major_products_2 = df_query_23[df_query_23["pct_market_share"] >= 2][["title", "pct_market_share"]].copy()
        other_share_2 = df_query_23[df_query_23["pct_market_share"] < 2]["pct_market_share"].sum()

        # 2. Sort major brands largest-to-smallest, then append "Other" at the end
        major_products_2 = major_products_2.sort_values("pct_market_share", ascending=False)

        if other_share_2 > 0:
            other_row_2 = pd.DataFrame({"title": ["Other"], "pct_market_share": [other_share_2]})
            plot_df_2 = pd.concat([major_products_2, other_row_2], ignore_index=True)
        else:
            plot_df_2 = major_products_2
        plot_df_2["title_short"] = plot_df_2["title"].str[:15]

        chart_heading("Top TikTok Products: Market Share (%)")

        pie_chart_2 = alt.Chart(plot_df_2).mark_arc(innerRadius=50, stroke=CHART_BACKGROUND, strokeWidth=2).encode(theta=alt.Theta(field="pct_market_share", type="quantitative"), color=alt.Color(field="title_short", type="nominal", scale=alt.Scale(range=CHART_COLORS), legend=alt.Legend(title=None, labelFont=CHART_FONT, labelFontSize=12, labelColor="#FFFFF4")), tooltip=["title", "pct_market_share"]).configure(background='transparent').configure_view(strokeWidth=0)

        st.altair_chart(pie_chart_2, use_container_width=True)   

    # Show TikTok products table for the keyword
    tiktok_top_prod_columns = ['title', 'shop_name', 'floor_price', 'total_units_sold', 'total_gmv', 'video_count']
    show_table(df_query_26[tiktok_top_prod_columns], column_config={"title": st.column_config.TextColumn("Title", width="medium")})

    # use query_24
    chart_heading("Total Revenue Across Similar Keywords on TikTok")
    bar_chart_2 = alt.Chart(df_query_24).mark_bar().encode(
        x=alt.X("keyword", sort=None),
        y=alt.Y("revenue_by_keyword", title="TikTok Revenue by Keyword"),
        color=alt.Color("keyword", scale=alt.Scale(range=CHART_COLORS), legend=None)
        ).configure(background='transparent').configure_view(strokeWidth=0).configure_axis(labelFont=CHART_FONT, labelFontSize=12, labelColor="#FFFFF4", titleColor="#FFFFF4")
    st.altair_chart(bar_chart_2, use_container_width=True)

# ============================================
# CONSUMER INSIGHTS
# ============================================

with tab4:
    st.header("Consumer Insights")

    chart_heading("Comparative Search Volume Across Similar Keywords* (Past 24 Months)")
    if not df_query_28.empty:
        df_query_28["date"] = pd.to_datetime(df_query_28[["year", "month"]].assign(day=1), errors="coerce")
        chart = alt.Chart(df_query_28).mark_line(color=CHART_COLORS[3], strokeWidth=2, point=True).encode(
            x=alt.X("date:T"),
            y=alt.Y("search_volume:Q"),
            color=alt.Color("keyword:N"),
            tooltip=[alt.Tooltip("date:T", format="%B %Y"), alt.Tooltip("search_volume:Q", format=",")]
        )
        st.altair_chart(style_chart(chart), use_container_width=True)
        st.caption('*Relevant keywords are those that belong to the same topic as the selected keyword.')
    else:
        st.info("No Google search history available.")
    
    # call out keyword vs. other keywords in the same topic
    # google_rank = df_query_28[df_query_28["keyword"] == keyword]["search_volume"].sum() if not df_query_28.empty else 0
    # keyword = "energy gum"
    # topic = load_query(28, keyword)
    # topic = topic.to_string(index=False)
    # print(topic)

    # st.markdown(f"> ({keyword}) ranked {google_rank} out of {df_query_28['search_volume'].sum() if not df_query_28.empty else 0} other keywords that belong to the same topic: {topic}.")
    chart_heading("How Shoppers Rate Brands on Amazon")
    col1, col2 = st.columns(2)
    with col1:
        chart_heading("Top 5 Brands")
        columns_df_query_18 = ['brand_inference', 'avg_rating_by_brand', 'total_review_count_by_brand']
        show_table(load_query(18, keyword).head(5)[columns_df_query_18], 
        column_config={
            "brand_inference": st.column_config.TextColumn("Brand*", width="small"),
            "avg_rating_by_brand": st.column_config.NumberColumn("Average Rating", width="small"),
            "total_review_count_by_brand": st.column_config.NumberColumn("Total Reviews", width="small")
        }
        )
    with col2:
        chart_heading("Bottom 5 Brands")
        show_table(load_query(19, keyword)[columns_df_query_18], 
        column_config={
            "brand_inference": st.column_config.TextColumn("Brand*", width="small"),
            "avg_rating_by_brand": st.column_config.NumberColumn("Average Rating", width="small"),
            "total_review_count_by_brand": st.column_config.NumberColumn("Total Reviews", width="small")
        }
        )
    st.caption("*Brand indicates inferred brand name, not necessarily the official brand name.")

    chart_heading("How Shoppers Rate Products on TikTok")
    col1, col2 = st.columns(2)
    with col1:
        chart_heading("Top 5 Shops")
        columns_df_query_27 = ['shop_name', 'avg_rating', 'num_reviews']
        show_table(df_query_27.head(5)[columns_df_query_27], column_config={
            "shop_name": st.column_config.TextColumn("Shop Name", width="small"),
            "avg_rating": st.column_config.NumberColumn("Average Rating", width="small"),
            "num_reviews": st.column_config.NumberColumn("Total Reviews", width="small")
        }
        )
    with col2:
        chart_heading("Bottom 5 Shops")
        show_table(df_query_27.tail(5)[columns_df_query_27], 
        column_config={
            "shop_name": st.column_config.TextColumn("Shop Name", width="small"),
            "avg_rating": st.column_config.NumberColumn("Average Rating", width="small"),
            "num_reviews": st.column_config.NumberColumn("Total Reviews", width="small")
        }
        )
    chart_heading("TikTok Shop Product Reviews")
    with st.container(border=False):
        st.markdown('<div class="review-positive">What consumers love</div>', unsafe_allow_html=True)
        st.caption("4–5 star TikTok Shop reviews")
        show_table(load_query(7, keyword), column_config={
            "Product": st.column_config.TextColumn("Product", width="small"),
            "rating": st.column_config.NumberColumn("Rating", width="small"),
            "content": st.column_config.TextColumn("Review", width="large")
        })
        st.markdown('<div class="review-negative">Where products fall short</div>', unsafe_allow_html=True)
        st.caption("1–2 star TikTok Shop reviews")
        show_table(load_query(8, keyword), column_config={
            "Product": st.column_config.TextColumn("Product", width="small"),
            "rating": st.column_config.NumberColumn("Rating", width="small"),
            "content": st.column_config.TextColumn("Review", width="large")
        })
        chart_heading("Top Reddit Discussions", "Posts and comments ranked by engagement.")
        df_reddit = load_query(3, keyword)
        if df_reddit.empty:
            st.info("No Reddit discussions available.")
        else:
            for _, post in df_reddit.iterrows():
                with st.expander(f"{post['content_type']} | r/{post['subreddit']} — {post['title']}"):
                    st.write(post["content"] if pd.notna(post["content"]) and str(post["content"]).strip() else "No content available.")

# ============================================
# END
# ============================================

st.divider()
st.markdown(
    """
    <div style="text-align: center; color: #FFFFF4; font-size: 12px; margin-top: 50px; padding-bottom: 20px;">
        Made with <span style="color: #FF0000;">&#x2764;</span>&nbsp;|&nbsp;<a href="https://github.com/parakeet89" target="_blank" style="color: #FFFFF4;">View on GitHub</a>
    </div>
    """,
    unsafe_allow_html=True,
)