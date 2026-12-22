"""Data-quality checks. The pipeline stops if any check fails.

Each check is a SQL query that returns the offending rows; zero rows means pass.
The last two are reconciliations: points and champions rebuilt bottom-up from
individual race results must match the official season standings.
"""
from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

import duckdb

from . import config

log = logging.getLogger(__name__)


@dataclass
class CheckResult:
    name: str
    description: str
    failing_rows: int
    passed: bool
    sample: list


CHECKS: list[tuple[str, str, str]] = [
    (
        "race_id_unique",
        "Every race appears once in dim_race",
        "SELECT race_id, COUNT(*) n FROM dim_race GROUP BY race_id HAVING n > 1",
    ),
    (
        "one_result_per_car",
        "No driver has two results in the same race for the same team, except 1950s shared drives and switched cars that did not start (DNS)",
        """SELECT race_id, driver_id, constructor_id, COUNT(*) n FROM fct_race_result
           WHERE NOT shared_car AND finish_text <> 'DNS' GROUP BY ALL HAVING n > 1""",
    ),
    (
        "results_reference_races",
        "Every race result points at a known race",
        """SELECT f.race_id FROM fct_race_result f
           LEFT JOIN dim_race r USING (race_id) WHERE r.race_id IS NULL""",
    ),
    (
        "results_reference_drivers",
        "Every race result points at a known driver",
        """SELECT f.driver_id FROM fct_race_result f
           LEFT JOIN dim_driver d USING (driver_id) WHERE d.driver_id IS NULL""",
    ),
    (
        "one_winner_per_race",
        "Every race has exactly one winner (a shared car counts once)",
        """SELECT race_id, SUM(is_win::INT) winners FROM fct_race_result
           WHERE NOT shared_car OR finish_position <> 1
           GROUP BY race_id HAVING winners > 1
           UNION ALL
           SELECT race_id, 0 FROM fct_race_result GROUP BY race_id HAVING SUM(is_win::INT) = 0""",
    ),
    (
        "points_non_negative",
        "No negative points",
        "SELECT * FROM fct_race_result WHERE points < 0",
    ),
    (
        "pit_times_plausible",
        "Every recorded pit stop has a positive pit-lane time",
        "SELECT * FROM fct_pit_stop WHERE pit_lane_seconds <= 0",
    ),
    (
        "season_points_reconcile",
        f"From {config.RECONCILE_FROM_YEAR}, each driver's race + sprint points equal the official season total",
        f"""SELECT s.year, s.driverId, s.points AS official, m.points AS rebuilt
            FROM raw_season_driver_standings s
            JOIN mart_driver_season_points m ON m.year = s.year AND m.driver_id = s.driverId
            WHERE s.year >= {config.RECONCILE_FROM_YEAR}
              AND ABS(s.points - m.points) > 0.001""",
    ),
    (
        "champions_reconcile",
        f"From {config.RECONCILE_FROM_YEAR}, the driver with most rebuilt points is the official champion",
        f"""WITH ranked AS (
                SELECT year, driver_id,
                       RANK() OVER (PARTITION BY year ORDER BY points DESC) rk
                FROM mart_driver_season_points WHERE year >= {config.RECONCILE_FROM_YEAR})
            SELECT s.year, s.driverId AS official_champion
            FROM raw_season_driver_standings s
            LEFT JOIN ranked r ON r.year = s.year AND r.driver_id = s.driverId AND r.rk = 1
            WHERE s.championshipWon AND s.year >= {config.RECONCILE_FROM_YEAR}
              AND r.driver_id IS NULL""",
    ),
]


def run_checks(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    results = []
    for name, description, sql in CHECKS:
        rows = con.execute(sql).fetchall()
        res = CheckResult(name, description, len(rows), not rows, [list(map(str, r)) for r in rows[:5]])
        log.info("%s %s", "PASS" if res.passed else "FAIL", name)
        results.append(res)
    return results


def write_report(results: list[CheckResult], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "passed": all(r.passed for r in results),
        "checks": [asdict(r) for r in results],
    }
    path.write_text(json.dumps(report, indent=2))


def run(warehouse: Path = config.WAREHOUSE, report: Path = config.OUTPUT_DIR / "quality_report.json") -> list[CheckResult]:
    with duckdb.connect(str(warehouse), read_only=True) as con:
        results = run_checks(con)
    write_report(results, report)
    failed = [r.name for r in results if not r.passed]
    if failed:
        raise RuntimeError(f"Data-quality checks failed: {failed}")
    return results
