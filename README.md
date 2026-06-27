# 🎾 Game Analytics: Unlocking Tennis Data with SportRadar API

A complete pipeline that pulls competition, venue, and doubles-rankings data
from the SportRadar Tennis API, stores it in a normalized SQLite database,
and exposes it through an interactive Streamlit dashboard.

## Project Structure

```
tennis_analytics/
├── config.py                 # API key, endpoints, DB path settings
├── api_client.py              # HTTP wrapper with retry/rate-limit handling
├── db_setup.py                 # Creates the SQLite schema
├── extract_competitions.py    # Pulls /competitions -> Categories, Competitions
├── extract_complexes.py       # Pulls /complexes    -> Complexes, Venues
├── extract_rankings.py        # Pulls /double_competitors_rankings -> Competitors, Competitor_Rankings
├── run_pipeline.py            # Runs all of the above in order
├── queries.sql                # All 20 required analysis queries
├── streamlit_app.py           # The dashboard
└── requirements.txt
```

## 1. Setup

```bash
cd tennis_analytics
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Set your SportRadar API key as an environment variable (don't hard-code it
in `config.py` if you're pushing this to GitHub):

```bash
export SPORTRADAR_API_KEY="your_key_here"     # macOS/Linux
setx SPORTRADAR_API_KEY "your_key_here"        # Windows (new terminal after)
```

If you're on a **trial** key, leave `ACCESS_LEVEL = "trial"` in `config.py`.
Switch it to `"production"` once you upgrade your plan.

## 2. Build the database

Run the whole pipeline (creates `tennis_analytics.db` and populates it):

```bash
python run_pipeline.py
```

Or run extraction steps individually if you want more control:

```bash
python db_setup.py
python extract_competitions.py
python extract_complexes.py
python extract_rankings.py
```

Each script is idempotent — re-running it updates existing rows (via
`ON CONFLICT ... DO UPDATE`) instead of duplicating them, with one exception:
`Competitor_Rankings` intentionally appends a new snapshot row each run, so
that rank history accumulates over time (year/week are stored per row).

## 3. Explore the SQL

Open `queries.sql` for all 20 required queries, organized into three
sections (Competitions & Categories, Complexes & Venues, Doubles Rankings).
You can run them directly against the SQLite file:

```bash
sqlite3 tennis_analytics.db < queries.sql
```

or open individual queries in any SQLite client (DB Browser for SQLite,
DBeaver, the `sqlite3` CLI, etc.).

## 4. Launch the dashboard

```bash
streamlit run streamlit_app.py
```

The app will open at `http://localhost:8501` with seven pages:

- **Homepage Dashboard** — summary stats, top 10 by points, competition-type breakdown
- **Search & Filter Competitors** — by name, country, rank range, points threshold
- **Competitor Details** — full profile for a selected competitor
- **Country-Wise Analysis** — competitor counts and average points by country
- **Leaderboards** — top-ranked and highest-points tables
- **Competitions Explorer** — filter by category/type/gender, view hierarchy
- **Venues & Complexes** — filter by country, see which complexes have multiple venues

If the database hasn't been populated yet, the app will tell you to run
`run_pipeline.py` first instead of crashing.

## Notes on the API

- The doubles rankings endpoint is `double_competitors_rankings` (note the
  exact spelling — SportRadar's doc URL says "doubles-competitor-rankings"
  but the actual REST path differs slightly).
- Trial keys are commonly capped at ~1 request/second; `api_client.py`
  sleeps between calls and retries on HTTP 429.
- All extraction scripts use `.get()` with defaults when reading the JSON
  response, so a missing field won't crash the pipeline — it'll just store
  a placeholder value you can clean up later.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `SportRadarError: No API key found` | `SPORTRADAR_API_KEY` isn't set in your shell |
| `Auth error (403)` | Key is invalid/expired, or `ACCESS_LEVEL` doesn't match your plan |
| Streamlit shows "No data found yet" | You haven't run `run_pipeline.py`, or it failed silently — check the terminal output |
| Empty dropdowns in the app | The corresponding extraction step returned 0 rows — re-run that script and check the printed counts |
