"""Analyses: SQL over the modelled tables, saved as CSVs for the charts and README."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import duckdb
import pandas as pd

from . import config

log = logging.getLogger(__name__)

QUERIES: dict[str, str] = {
    # How often does the driver starting on pole win? Grouped by decade.
    "pole_to_win_by_decade": """
        SELECT (year // 10) * 10 AS decade,
               COUNT(*) AS races,
               SUM(CASE WHEN is_win THEN 1 ELSE 0 END) AS pole_wins,
               ROUND(100.0 * SUM(CASE WHEN is_win THEN 1 ELSE 0 END) / COUNT(*), 1) AS pole_win_pct
        FROM fct_race_result
        WHERE grid_position = 1 AND NOT shared_car
        GROUP BY decade ORDER BY decade
    """,
    # Average places gained or lost from each grid slot, current points era (2010+).
    "positions_gained_by_grid": """
        SELECT grid_position,
               COUNT(*) AS starts,
               ROUND(AVG(grid_position - finish_position), 2) AS avg_places_gained,
               ROUND(100.0 * AVG(CASE WHEN finish_position IS NULL THEN 1 ELSE 0 END), 1) AS not_classified_pct
        FROM fct_race_result
        WHERE year >= 2010 AND grid_position BETWEEN 1 AND 20
        GROUP BY grid_position ORDER BY grid_position
    """,
    # Share of the season's wins taken by the most successful team.
    "team_dominance_by_season": """
        WITH wins AS (
            SELECT f.year, c.constructor_name, COUNT(*) AS wins
            FROM fct_race_result f JOIN dim_constructor c USING (constructor_id)
            WHERE f.is_win AND (NOT f.shared_car OR f.finish_position = 1)
            GROUP BY ALL
        ), races AS (
            SELECT year, COUNT(DISTINCT race_id) AS races FROM fct_race_result GROUP BY year
        ), ranked AS (
            SELECT w.*, r.races,
                   ROW_NUMBER() OVER (PARTITION BY w.year ORDER BY w.wins DESC, w.constructor_name) AS rk
            FROM wins w JOIN races r USING (year)
        )
        SELECT year, constructor_name AS top_team, wins, races,
               ROUND(100.0 * wins / races, 1) AS win_share_pct
        FROM ranked WHERE rk = 1 ORDER BY year
    """,
    # Median time in the pit lane per stop. Stops over 2 minutes are red-flag
    # stoppages or repairs, not routine stops, so they are left out.
    "pit_lane_time_by_season": """
        SELECT year,
               COUNT(*) AS stops,
               ROUND(MEDIAN(pit_lane_seconds), 2) AS median_pit_lane_seconds
        FROM fct_pit_stop
        WHERE pit_lane_seconds < 120
        GROUP BY year ORDER BY year
    """,
    # Cumulative points through the latest complete season for its top three.
    "latest_season_title_race": """
        WITH latest AS (SELECT MAX(year) AS year FROM mart_driver_season_points),
        top3 AS (
            SELECT m.driver_id FROM mart_driver_season_points m, latest
            WHERE m.year = latest.year ORDER BY m.points DESC LIMIT 3
        )
        SELECT p.year, p.round, d.driver_name, p.cumulative_points
        FROM mart_driver_points_by_round p
        JOIN latest USING (year)
        JOIN top3 USING (driver_id)
        JOIN dim_driver d USING (driver_id)
        ORDER BY p.round, p.cumulative_points DESC
    """,
}


def run(warehouse: Path = config.WAREHOUSE, out_dir: Path = config.TABLE_DIR) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames: dict[str, pd.DataFrame] = {}
    with duckdb.connect(str(warehouse), read_only=True) as con:
        for name, sql in QUERIES.items():
            df = con.execute(sql).df()
            df.to_csv(out_dir / f"{name}.csv", index=False)
            frames[name] = df
            log.info("%s: %d rows", name, len(df))
        summary = {
            "seasons": con.execute("SELECT COUNT(DISTINCT year) FROM fct_race_result").fetchone()[0],
            "races": con.execute("SELECT COUNT(DISTINCT race_id) FROM fct_race_result").fetchone()[0],
            "race_results": con.execute("SELECT COUNT(*) FROM fct_race_result").fetchone()[0],
            "pit_stops": con.execute("SELECT COUNT(*) FROM fct_pit_stop").fetchone()[0],
            "drivers": con.execute("SELECT COUNT(DISTINCT driver_id) FROM fct_race_result").fetchone()[0],
            "first_year": con.execute("SELECT MIN(year) FROM fct_race_result").fetchone()[0],
            "last_year": con.execute("SELECT MAX(year) FROM fct_race_result").fetchone()[0],
        }
    (out_dir.parent / "summary.json").write_text(json.dumps(summary, indent=2, default=int))
    return frames
