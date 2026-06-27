"""
Tennis Rankings Explorer — Streamlit dashboard for the Tennis Analytics project.

Run with:
    streamlit run streamlit_app.py
"""

import sqlite3
from contextlib import closing

import pandas as pd
import streamlit as st
import plotly.express as px

from config import DB_PATH

st.set_page_config(page_title="Tennis Rankings Explorer", page_icon="🎾", layout="wide")


# ----------------------------------------------------------------------------
# Data access helpers
# ----------------------------------------------------------------------------

@st.cache_resource
def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


@st.cache_data(ttl=60)
def run_query(sql: str, params: tuple = ()) -> pd.DataFrame:
    conn = get_connection()
    with closing(conn.cursor()):
        return pd.read_sql_query(sql, conn, params=params)


def table_exists(table_name: str) -> bool:
    df = run_query(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,)
    )
    return not df.empty


def has_data() -> bool:
    required = ["Categories", "Competitions", "Complexes", "Venues", "Competitors", "Competitor_Rankings"]
    return all(table_exists(t) for t in required)


# ----------------------------------------------------------------------------
# Guard: make sure the DB has been populated before rendering the app
# ----------------------------------------------------------------------------

if not has_data():
    st.title("🎾 Tennis Rankings Explorer")
    st.warning(
        "No data found yet. Run the extraction pipeline first:\n\n"
        "```\npython run_pipeline.py\n```\n\n"
        "Make sure `SPORTRADAR_API_KEY` is set as an environment variable before running it."
    )
    st.stop()


# ----------------------------------------------------------------------------
# Sidebar navigation
# ----------------------------------------------------------------------------

st.sidebar.title("🎾 Tennis Rankings Explorer")
page = st.sidebar.radio(
    "Navigate",
    [
        "Homepage Dashboard",
        "Search & Filter Competitors",
        "Competitor Details",
        "Country-Wise Analysis",
        "Leaderboards",
        "Competitions Explorer",
        "Venues & Complexes",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption("Data source: SportRadar Tennis API v3")


# ----------------------------------------------------------------------------
# Homepage Dashboard
# ----------------------------------------------------------------------------

if page == "Homepage Dashboard":
    st.title("🎾 Tennis Rankings Explorer")
    st.caption("Doubles competitor rankings, competitions, and venues at a glance.")

    total_competitors = run_query("SELECT COUNT(*) AS n FROM Competitors")["n"][0]
    total_countries = run_query("SELECT COUNT(DISTINCT country) AS n FROM Competitors")["n"][0]
    max_points_row = run_query(
        """
        SELECT co.name, co.country, r.points
        FROM Competitor_Rankings r
        JOIN Competitors co ON r.competitor_id = co.competitor_id
        ORDER BY r.points DESC LIMIT 1
        """
    )
    total_competitions = run_query("SELECT COUNT(*) AS n FROM Competitions")["n"][0]
    total_venues = run_query("SELECT COUNT(*) AS n FROM Venues")["n"][0]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Competitors", int(total_competitors))
    col2.metric("Countries Represented", int(total_countries))
    if not max_points_row.empty:
        col3.metric(
            "Highest Points",
            int(max_points_row["points"][0]),
            help=f"{max_points_row['name'][0]} ({max_points_row['country'][0]})",
        )
    else:
        col3.metric("Highest Points", "—")
    col4.metric("Total Competitions", int(total_competitions))
    col5.metric("Total Venues", int(total_venues))

    st.markdown("---")

    left, right = st.columns(2)

    with left:
        st.subheader("Top 10 by Points")
        top10 = run_query(
            """
            SELECT co.name, co.country, r.rank, r.points
            FROM Competitor_Rankings r
            JOIN Competitors co ON r.competitor_id = co.competitor_id
            ORDER BY r.points DESC LIMIT 10
            """
        )
        if not top10.empty:
            fig = px.bar(top10, x="points", y="name", orientation="h", color="country")
            fig.update_layout(yaxis=dict(autorange="reversed"), height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No ranking data yet.")

    with right:
        st.subheader("Competitions by Type")
        by_type = run_query(
            "SELECT type, COUNT(*) AS count FROM Competitions GROUP BY type ORDER BY count DESC"
        )
        if not by_type.empty:
            fig = px.pie(by_type, names="type", values="count", hole=0.4)
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No competition data yet.")


# ----------------------------------------------------------------------------
# Search & Filter Competitors
# ----------------------------------------------------------------------------

elif page == "Search & Filter Competitors":
    st.title("🔍 Search & Filter Competitors")

    countries = run_query("SELECT DISTINCT country FROM Competitors ORDER BY country")["country"].tolist()

    col1, col2 = st.columns([2, 1])
    with col1:
        name_search = st.text_input("Search by name", placeholder="e.g. Pavic")
    with col2:
        country_filter = st.selectbox("Country", ["All"] + countries)

    col3, col4 = st.columns(2)
    with col3:
        rank_range = st.slider("Rank range", 1, 500, (1, 100))
    with col4:
        min_points = st.number_input("Minimum points", min_value=0, value=0, step=100)

    sql = """
        SELECT co.name, co.country, co.abbreviation, r.rank, r.points,
               r.movement, r.competitions_played
        FROM Competitor_Rankings r
        JOIN Competitors co ON r.competitor_id = co.competitor_id
        WHERE r.rank BETWEEN ? AND ?
          AND r.points >= ?
    """
    params = [rank_range[0], rank_range[1], min_points]

    if name_search:
        sql += " AND co.name LIKE ?"
        params.append(f"%{name_search}%")

    if country_filter != "All":
        sql += " AND co.country = ?"
        params.append(country_filter)

    sql += " ORDER BY r.rank ASC"

    results = run_query(sql, tuple(params))
    st.write(f"**{len(results)} competitor(s) found**")
    st.dataframe(results, use_container_width=True, hide_index=True)


# ----------------------------------------------------------------------------
# Competitor Details Viewer
# ----------------------------------------------------------------------------

elif page == "Competitor Details":
    st.title("👤 Competitor Details")

    names_df = run_query(
        """
        SELECT co.competitor_id, co.name
        FROM Competitors co
        JOIN Competitor_Rankings r ON r.competitor_id = co.competitor_id
        ORDER BY co.name
        """
    ).drop_duplicates()

    if names_df.empty:
        st.info("No competitors available yet.")
    else:
        selected_name = st.selectbox("Select a competitor", names_df["name"].tolist())
        competitor_id = names_df.loc[names_df["name"] == selected_name, "competitor_id"].iloc[0]

        detail = run_query(
            """
            SELECT co.name, co.country, co.country_code, co.abbreviation,
                   r.rank, r.movement, r.points, r.competitions_played,
                   r.ranking_year, r.ranking_week
            FROM Competitors co
            JOIN Competitor_Rankings r ON r.competitor_id = co.competitor_id
            WHERE co.competitor_id = ?
            ORDER BY r.ranking_year DESC, r.ranking_week DESC
            LIMIT 1
            """,
            (competitor_id,),
        )

        if not detail.empty:
            row = detail.iloc[0]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Rank", int(row["rank"]))
            c2.metric("Points", int(row["points"]))
            move = int(row["movement"])
            c3.metric("Movement", move, delta=move)
            c4.metric("Competitions Played", int(row["competitions_played"]))

            st.markdown("---")
            st.write(f"**Country:** {row['country']} ({row['country_code']})")
            st.write(f"**Abbreviation:** {row['abbreviation']}")
            if pd.notna(row["ranking_year"]):
                st.write(f"**Ranking snapshot:** Year {int(row['ranking_year'])}, Week {int(row['ranking_week'])}")


# ----------------------------------------------------------------------------
# Country-Wise Analysis
# ----------------------------------------------------------------------------

elif page == "Country-Wise Analysis":
    st.title("🌍 Country-Wise Analysis")

    country_stats = run_query(
        """
        SELECT co.country,
               COUNT(DISTINCT co.competitor_id) AS num_competitors,
               ROUND(AVG(r.points), 1) AS avg_points,
               SUM(r.points) AS total_points
        FROM Competitors co
        JOIN Competitor_Rankings r ON r.competitor_id = co.competitor_id
        GROUP BY co.country
        ORDER BY num_competitors DESC
        """
    )

    st.dataframe(country_stats, use_container_width=True, hide_index=True)

    if not country_stats.empty:
        fig = px.bar(
            country_stats.head(15),
            x="country",
            y="num_competitors",
            title="Top 15 Countries by Number of Competitors",
            color="avg_points",
            color_continuous_scale="Blues",
        )
        st.plotly_chart(fig, use_container_width=True)


# ----------------------------------------------------------------------------
# Leaderboards
# ----------------------------------------------------------------------------

elif page == "Leaderboards":
    st.title("🏆 Leaderboards")

    tab1, tab2 = st.tabs(["Top Ranked", "Highest Points"])

    with tab1:
        top_ranked = run_query(
            """
            SELECT r.rank, co.name, co.country, r.points, r.movement
            FROM Competitor_Rankings r
            JOIN Competitors co ON r.competitor_id = co.competitor_id
            ORDER BY r.rank ASC LIMIT 25
            """
        )
        st.dataframe(top_ranked, use_container_width=True, hide_index=True)

    with tab2:
        top_points = run_query(
            """
            SELECT co.name, co.country, r.points, r.rank
            FROM Competitor_Rankings r
            JOIN Competitors co ON r.competitor_id = co.competitor_id
            ORDER BY r.points DESC LIMIT 25
            """
        )
        st.dataframe(top_points, use_container_width=True, hide_index=True)


# ----------------------------------------------------------------------------
# Competitions Explorer
# ----------------------------------------------------------------------------

elif page == "Competitions Explorer":
    st.title("📋 Competitions Explorer")

    categories = run_query("SELECT DISTINCT category_name FROM Categories ORDER BY category_name")["category_name"].tolist()
    types = run_query("SELECT DISTINCT type FROM Competitions ORDER BY type")["type"].tolist()
    genders = run_query("SELECT DISTINCT gender FROM Competitions ORDER BY gender")["gender"].tolist()

    col1, col2, col3 = st.columns(3)
    with col1:
        category_filter = st.selectbox("Category", ["All"] + categories)
    with col2:
        type_filter = st.selectbox("Type", ["All"] + types)
    with col3:
        gender_filter = st.selectbox("Gender", ["All"] + genders)

    sql = """
        SELECT c.competition_name, c.type, c.gender, cat.category_name, c.parent_id
        FROM Competitions c
        LEFT JOIN Categories cat ON c.category_id = cat.category_id
        WHERE 1=1
    """
    params = []
    if category_filter != "All":
        sql += " AND cat.category_name = ?"
        params.append(category_filter)
    if type_filter != "All":
        sql += " AND c.type = ?"
        params.append(type_filter)
    if gender_filter != "All":
        sql += " AND c.gender = ?"
        params.append(gender_filter)
    sql += " ORDER BY c.competition_name"

    results = run_query(sql, tuple(params))
    st.write(f"**{len(results)} competition(s) found**")
    st.dataframe(results, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Top-level competitions (no parent)")
    top_level = run_query(
        """
        SELECT c.competition_name, c.type, c.gender, cat.category_name
        FROM Competitions c
        LEFT JOIN Categories cat ON c.category_id = cat.category_id
        WHERE c.parent_id IS NULL
        ORDER BY c.competition_name
        """
    )
    st.dataframe(top_level, use_container_width=True, hide_index=True)


# ----------------------------------------------------------------------------
# Venues & Complexes
# ----------------------------------------------------------------------------

elif page == "Venues & Complexes":
    st.title("🏟️ Venues & Complexes")

    countries = run_query("SELECT DISTINCT country_name FROM Venues ORDER BY country_name")["country_name"].tolist()
    country_filter = st.selectbox("Filter by country", ["All"] + countries)

    sql = """
        SELECT v.venue_name, v.city_name, v.country_name, v.timezone, comp.complex_name
        FROM Venues v
        LEFT JOIN Complexes comp ON v.complex_id = comp.complex_id
        WHERE 1=1
    """
    params = []
    if country_filter != "All":
        sql += " AND v.country_name = ?"
        params.append(country_filter)
    sql += " ORDER BY comp.complex_name, v.venue_name"

    venues = run_query(sql, tuple(params))
    st.write(f"**{len(venues)} venue(s) found**")
    st.dataframe(venues, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Complexes with more than one venue")
    multi_venue = run_query(
        """
        SELECT comp.complex_name, COUNT(v.venue_id) AS venue_count
        FROM Complexes comp
        JOIN Venues v ON v.complex_id = comp.complex_id
        GROUP BY comp.complex_id, comp.complex_name
        HAVING COUNT(v.venue_id) > 1
        ORDER BY venue_count DESC
        """
    )
    st.dataframe(multi_venue, use_container_width=True, hide_index=True)
