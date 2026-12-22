"""A tiny hand-made season, small enough to check every number by eye."""
import csv
from pathlib import Path

import pytest

from f1pipeline import config

FIXTURE = {
    "races": (
        ["id", "year", "round", "date", "grandPrixId", "officialName", "circuitId", "circuitType", "laps"],
        [
            [1, 2024, 1, "2024-03-02", "bahrain", "Bahrain GP", "bahrain", "RACE", 57],
            [2, 2024, 2, "2024-03-09", "saudi-arabia", "Saudi GP", "jeddah", "STREET", 50],
        ],
    ),
    "race_results": (
        ["raceId", "year", "round", "positionNumber", "positionText", "driverId", "constructorId",
         "gridPositionNumber", "points", "polePosition", "sharedCar", "laps", "reasonRetired"],
        [
            [1, 2024, 1, 1, "1", "ver", "rbr", 1, 25, "true", "false", 57, ""],
            [1, 2024, 1, 2, "2", "nor", "mcl", 3, 18, "false", "false", 57, ""],
            [1, 2024, 1, "", "DNF", "lec", "fer", 2, 0, "false", "false", 20, "Engine"],
            [2, 2024, 2, 1, "1", "nor", "mcl", 2, 25, "false", "false", 50, ""],
            [2, 2024, 2, 2, "2", "ver", "rbr", 1, 18, "true", "false", 50, ""],
            [2, 2024, 2, 3, "3", "lec", "fer", 3, 15, "false", "false", 50, ""],
        ],
    ),
    "sprint_results": (
        ["raceId", "year", "round", "driverId", "constructorId", "points"],
        [[2, 2024, 2, "lec", "fer", 8]],
    ),
    "pit_stops": (
        ["raceId", "year", "round", "driverId", "constructorId", "stop", "lap", "timeMillis"],
        [[1, 2024, 1, "ver", "rbr", 1, 20, 22400], [1, 2024, 1, "nor", "mcl", 1, 21, 23600]],
    ),
    "drivers": (["id", "name", "abbreviation", "nationalityCountryId"],
                [["ver", "Max Verstappen", "VER", "nl"], ["nor", "Lando Norris", "NOR", "gb"],
                 ["lec", "Charles Leclerc", "LEC", "mc"]]),
    "constructors": (["id", "name"], [["rbr", "Red Bull"], ["mcl", "McLaren"], ["fer", "Ferrari"]]),
    "circuits": (["id", "name"], [["bahrain", "Bahrain International Circuit"], ["jeddah", "Jeddah Corniche Circuit"]]),
    "season_driver_standings": (
        ["year", "driverId", "points", "championshipWon"],
        [[2024, "nor", 43, "true"], [2024, "ver", 43, "false"], [2024, "lec", 23, "false"]],
    ),
    "season_constructor_standings": (["year", "constructorId", "points"], [[2024, "mcl", 43]]),
}


def write_fixture(raw_dir: Path, overrides: dict | None = None) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    tables = {**FIXTURE, **(overrides or {})}
    for name, (header, rows) in tables.items():
        with open(raw_dir / config.SOURCE_TABLES[name], "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)


@pytest.fixture
def warehouse(tmp_path):
    from f1pipeline import transform

    raw = tmp_path / "raw"
    write_fixture(raw)
    db = tmp_path / "f1.duckdb"
    transform.run(raw, db)
    return db
