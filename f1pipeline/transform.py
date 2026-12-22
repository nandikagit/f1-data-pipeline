"""Transform: load raw CSVs into DuckDB and build the modelled tables."""
from __future__ import annotations

import logging
from pathlib import Path

import duckdb

from . import config

log = logging.getLogger(__name__)
MODELS_SQL = Path(__file__).parent / "sql" / "models.sql"


def connect(path: Path = config.WAREHOUSE) -> duckdb.DuckDBPyConnection:
    path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path))


def load_raw(con: duckdb.DuckDBPyConnection, raw_dir: Path = config.RAW_DIR) -> dict[str, int]:
    """Create one raw_<name> table per source CSV and return their row counts."""
    counts: dict[str, int] = {}
    for name, filename in config.SOURCE_TABLES.items():
        csv_path = raw_dir / filename
        if not csv_path.exists():
            raise FileNotFoundError(f"{csv_path} not found: run the extract step first")
        con.execute(
            f"CREATE OR REPLACE TABLE raw_{name} AS "
            "SELECT * FROM read_csv_auto(?, header=true, sample_size=-1)",
            [str(csv_path)],
        )
        counts[name] = con.execute(f"SELECT COUNT(*) FROM raw_{name}").fetchone()[0]
        log.info("raw_%s: %d rows", name, counts[name])
    return counts


def build_models(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(MODELS_SQL.read_text())
    for table in ("dim_race", "fct_race_result", "fct_pit_stop", "mart_driver_season_points"):
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        log.info("%s: %d rows", table, n)


def run(raw_dir: Path = config.RAW_DIR, warehouse: Path = config.WAREHOUSE) -> dict[str, int]:
    with connect(warehouse) as con:
        counts = load_raw(con, raw_dir)
        build_models(con)
    return counts
