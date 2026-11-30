import streamlit as st
import pandas as pd
import sql_queries as sql
import altair as alt
import os
from html import escape
from decimal import Decimal
from dotenv import load_dotenv
import mysql.connector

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
    max-width: 850px;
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
    padding: 16px 16px;
    min-height: 60px;
    max-height: 90px;
    box-sizing: border-box;
}
.market-kpi-label {
    font-family: var(--font-primary);
    font-size: 13px;
    font-weight: 400;
    margin-bottom: 12px;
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


def load_query(number, keyword):
    try:
        query = getattr(sql, f"query_{number}")
        return run_query(query, (keyword,) * {3: 2, 9: 4, 12: 2}.get(number, 1))
    except Exception as e:
        st.error(f"Query {number} failed: {e}")
        return pd.DataFrame()


def metric_value(df, column, fmt=",.0f", prefix="", suffix=""):
    if df.empty or column not in df or pd.isna(df[column].iloc[0]):
        return "—"
    return f"{prefix}{float(df[column].iloc[0]):{fmt}}{suffix}"


def market_kpi(column, label, value):
    column.markdown(f'<div class="market-kpi"><div class="market-kpi-label">{escape(label)}</div><div class="market-kpi-value">{escape(value)}</div></div>', unsafe_allow_html=True)


def show_table(df, columns=None):
    if df.empty:
        st.info("No matching records available.")
    else:
        st.dataframe(df if columns is None else df[columns], use_container_width=True, hide_index=True)


def bar_chart(df, category, value, label, color=CHART_COLORS[0]):
    if df.empty or not df[value].notna().any():
        st.info("No chart data available.")
        return
    chart = alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=3).encode(x=alt.X(f"{value}:Q", title=label), y=alt.Y(f"{category}:N", sort="-x", title=None), tooltip=[category, alt.Tooltip(f"{value}:Q", format=",.0f")]).properties(height=350)
    st.altair_chart(style_chart(chart), use_container_width=True)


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

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Market Overview", "Competitive Landscape", "Social Intelligence", "Consumer Insights", "Market Opportunities"])

# ============================================
# 10. MARKET OVERVIEW (QUERIES 1, 2)
# ============================================

with tab1:
    # st.header("Market Overview")
    df_market = load_query(1, keyword)
    col1, col2, col3, col4 = st.columns(4)
    market_kpi(col1, "Est. Monthly Revenue", metric_value(df_market, "monthly_revenue", prefix="$"))
    market_kpi(col2, "Monthly Units Sold", metric_value(df_market, "monthly_units_sold"))
    market_kpi(col3, "Unique Products", metric_value(df_market, "total_unique_products"))
    market_kpi(col4, "Average Price", metric_value(df_market, "avg_price", ",.2f", "$"))
    # st.caption("Estimates for retrieved Amazon products, not the entire Amazon market.")

    df_products = load_query(10, keyword)
    chart_heading("Top Products by Monthly Purchases")
    if not df_products.empty:
        bar_chart(df_products.head(10), "title", "bought_past_month", "Monthly purchases")
    chart_heading("Competing Products on Amazon")
    show_table(df_products)

# ============================================
# 11. COMPETITIVE LANDSCAPE (QUERIES 1, 10)
# ============================================

with tab2:
    st.header("Competitive Landscape")
    col1, col2, col3 = st.columns(3)
    col1.metric("Top Product Revenue Share", metric_value(df_market, "top_product_revenue_share", ",.2f", suffix="%"))
    col2.metric("Average Product Revenue Share", metric_value(df_market, "avg_product_revenue_share", ",.2f", suffix="%"))
    col3.metric("Minimum Product Revenue Share", metric_value(df_market, "min_product_revenue_share", ",.2f", suffix="%"))

    chart_heading("Google Keyword Search Volume (Past 24 Months)")
    df_google = load_query(2, keyword)
    if not df_google.empty:
        df_google["date"] = pd.to_datetime(df_google[["year", "month"]].assign(day=1), errors="coerce")
        chart = alt.Chart(df_google).mark_line(color=CHART_COLORS[2], strokeWidth=3, point=True).encode(x=alt.X("date:T", title=None, axis=alt.Axis(format="%b %Y")), y=alt.Y("search_volume:Q", title="Search volume"), tooltip=[alt.Tooltip("date:T", format="%B %Y"), alt.Tooltip("search_volume:Q", format=",")]).properties(height=350)
        st.altair_chart(style_chart(chart), use_container_width=True)
    else:
        st.info("No Google search history available.")


# ============================================
# 12. SOCIAL INTELLIGENCE (QUERIES 4, 5, 6)
# ============================================

with tab3:
    st.header("Social Intelligence")
    df_tiktok = load_query(5, keyword)
    col1, col2, col3 = st.columns(3)
    col1.metric("TikTok Views", metric_value(df_tiktok, "total_views"))
    col2.metric("TikTok Likes", metric_value(df_tiktok, "total_likes"))
    col3.metric("TikTok Comments", metric_value(df_tiktok, "total_comments"))
    chart_heading("Popularity Across Related Keywords")
    df_related = load_query(6, keyword)
    social_metrics = {"Views": "total_views", "Likes": "total_likes", "Comments": "total_comments", "Shares": "total_shares", "Videos": "total_unique_videos", "Average Views": "avg_views_per_video", "Like Rate (%)": "like_rate", "Share Rate (%)": "share_rate"}
    social_metric = st.selectbox("Compare by", list(social_metrics), key="social_metric")
    bar_chart(df_related, "keyword", social_metrics[social_metric], social_metric, CHART_COLORS[2])
    show_table(df_related)
    chart_heading("Where Consumers Are Talking", "Top subreddits by retrieved post count.")
    df_subreddits = load_query(4, keyword)
    bar_chart(df_subreddits, "subreddit", "mention_count", "Posts", CHART_COLORS[3])

# ============================================
# 13. CONSUMER INSIGHTS (QUERIES 3, 7, 8)
# ============================================

with tab4:
    st.header("Consumer Insights")
    st.markdown('<div class="narrative">Understand what consumers love and where existing products fall short.</div>', unsafe_allow_html=True)
    chart_heading("TikTok Shop Product Reviews", "Consumer feedback on existing products.")
    with st.container(border=True):
        st.markdown('<div class="review-positive">What consumers love</div>', unsafe_allow_html=True)
        st.caption("4–5 star TikTok Shop reviews")
        show_table(load_query(7, keyword))
        st.divider()
        st.markdown('<div class="review-negative">Where products fall short</div>', unsafe_allow_html=True)
        st.caption("1–2 star TikTok Shop reviews")
        show_table(load_query(8, keyword))
        chart_heading("Top Reddit Discussions", "Posts and comments ranked by engagement.")
        df_reddit = load_query(3, keyword)
        if df_reddit.empty:
            st.info("No Reddit discussions available.")
        else:
            for _, post in df_reddit.iterrows():
                with st.expander(f"{post['content_type']} | r/{post['subreddit']} — {post['title']}"):
                    st.write(post["content"] if pd.notna(post["content"]) and str(post["content"]).strip() else "No content available.")

# ============================================
# 14. MARKET OPPORTUNITIES (QUERIES 9, 11)
# ============================================

with tab5:
    st.header("Market Opportunities")
    chart_heading("Cross-Platform Consumer Interest", "Each platform is normalized to its own maximum (100).")
    df_cross = load_query(9, keyword)
    if not df_cross.empty:
        df_cross["date"] = pd.to_datetime(df_cross[["year", "month"]].assign(day=1), errors="coerce")
        platforms = {"google_search_volume": "Google", "reddit_engagement": "Reddit", "tiktok_engagement": "TikTok"}
        cols = list(platforms)
        df_cross[cols] = df_cross[cols].apply(pd.to_numeric, errors="coerce")
        long_df = df_cross.melt(id_vars="date", value_vars=cols, var_name="platform", value_name="raw_value")
        maxima = long_df.groupby("platform")["raw_value"].transform("max")
        long_df["interest_index"] = long_df["raw_value"].div(maxima.where(maxima != 0)).mul(100)
        long_df["platform"] = long_df["platform"].map(platforms)
        chart = alt.Chart(long_df).mark_line(strokeWidth=3, point=True).encode(x=alt.X("date:T", title=None), y=alt.Y("interest_index:Q", title="Interest index (0–100)", scale=alt.Scale(domain=[0, 100])), color=alt.Color("platform:N", scale=alt.Scale(domain=["Google", "Reddit", "TikTok"], range=[CHART_COLORS[0], CHART_COLORS[4], CHART_COLORS[2]])), tooltip=[alt.Tooltip("date:T", format="%B %Y"), "platform:N", alt.Tooltip("raw_value:Q", format=","), alt.Tooltip("interest_index:Q", format=".1f")]).properties(height=350)
        st.altair_chart(style_chart(chart), use_container_width=True)
        st.caption("TikTok engagement is cumulative, grouped by video publication month. Reddit measures retrieved posts and comments.")
    else:
        st.info("No cross-platform history available.")
    chart_heading("Social Popularity vs. Amazon Sales", "Each point represents a related keyword.")
    df_opportunities = load_query(11, keyword)
    if not df_opportunities.empty:
        col1, col2 = st.columns(2)
        x_options = {"TikTok Views": "total_views", "TikTok Likes": "total_likes", "TikTok Comments": "total_comments", "TikTok Shares": "total_shares"}
        y_options = {"Estimated Monthly Revenue": "monthly_revenue", "Monthly Units Sold": "monthly_units_sold"}
        x_label = col1.selectbox("Social metric", list(x_options))
        y_label = col2.selectbox("Amazon metric", list(y_options))
        x, y = x_options[x_label], y_options[y_label]
        plot_df = df_opportunities.copy()
        plot_df[[x, y]] = plot_df[[x, y]].apply(pd.to_numeric, errors="coerce")
        plot_df = plot_df.dropna(subset=[x, y])
        if not plot_df.empty:
            chart = alt.Chart(plot_df).mark_circle(size=130, opacity=0.85).encode(x=alt.X(f"{x}:Q", title=x_label), y=alt.Y(f"{y}:Q", title=y_label), color=alt.Color("keyword:N", scale=alt.Scale(range=CHART_COLORS), legend=None), tooltip=["keyword:N", alt.Tooltip(f"{x}:Q", format=","), alt.Tooltip(f"{y}:Q", format=",.0f")]).properties(height=400)
            st.altair_chart(style_chart(chart), use_container_width=True)
        else:
            st.info("No keywords have data on both platforms for these metrics.")
        show_table(df_opportunities)
        st.caption("Cumulative TikTok engagement compared with estimated monthly Amazon sales. Association does not establish causation.")
    else:
        st.info("No related keyword data available.")


# ============================================
# 15. FOOTER
# ============================================

st.divider()
st.caption("Market Intelligence | Product research and market discovery")
