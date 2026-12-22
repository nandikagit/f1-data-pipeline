"""Checks against the real warehouse, using facts anyone can look up.

Skipped unless the pipeline has been run (data/f1.duckdb exists).
"""
import duckdb
import pytest

from f1pipeline import config

pytestmark = pytest.mark.skipif(not config.WAREHOUSE.exists(), reason="run `python -m f1pipeline` first")


@pytest.fixture(scope="module")
def con():
    with duckdb.connect(str(config.WAREHOUSE), read_only=True) as c:
        yield c


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_history_starts_in_1950(con):
    assert one(con, "SELECT MIN(year) FROM dim_race") == 1950


def test_first_ever_winner_is_farina(con):
    assert one(con, "SELECT driver_id FROM fct_race_result WHERE race_id = 1 AND is_win") == "nino-farina"


def test_red_bull_won_21_of_22_in_2023(con):
    assert one(con, """SELECT COUNT(*) FROM fct_race_result
                       WHERE year = 2023 AND is_win AND constructor_id = 'red-bull'""") == 21


def test_verstappen_scored_575_points_in_2023(con):
    assert one(con, "SELECT points FROM mart_driver_season_points WHERE year = 2023 AND driver_id = 'max-verstappen'") == 575


def test_hamilton_has_105_wins_by_end_of_2024(con):
    assert one(con, """SELECT COUNT(*) FROM fct_race_result
                       WHERE driver_id = 'lewis-hamilton' AND is_win AND year <= 2024""") == 105


def test_seven_titles_each_for_schumacher_and_hamilton(con):
    rows = dict(con.execute("""SELECT driverId, COUNT(*) FROM raw_season_driver_standings
                               WHERE championshipWon AND driverId IN ('michael-schumacher', 'lewis-hamilton')
                               GROUP BY driverId""").fetchall())
    assert rows == {"michael-schumacher": 7, "lewis-hamilton": 7}
