"""Paths and settings shared by every pipeline stage."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
WAREHOUSE = DATA_DIR / "f1.duckdb"
OUTPUT_DIR = ROOT / "outputs"
CHART_DIR = OUTPUT_DIR / "charts"
TABLE_DIR = OUTPUT_DIR / "tables"

# F1DB publishes the whole history of Formula 1 as versioned CSV releases.
F1DB_URL = "https://github.com/f1db/f1db/releases/latest/download/f1db-csv.zip"

# Only the source tables the models need are loaded into the warehouse.
SOURCE_TABLES = {
    "races": "f1db-races.csv",
    "race_results": "f1db-races-race-results.csv",
    "sprint_results": "f1db-races-sprint-race-results.csv",
    "pit_stops": "f1db-races-pit-stops.csv",
    "drivers": "f1db-drivers.csv",
    "constructors": "f1db-constructors.csv",
    "circuits": "f1db-circuits.csv",
    "season_driver_standings": "f1db-seasons-driver-standings.csv",
    "season_constructor_standings": "f1db-seasons-constructor-standings.csv",
}

# From 2010 every race result counts toward the title (no dropped scores),
# so race + sprint points must add up exactly to the season standings.
RECONCILE_FROM_YEAR = 2010
