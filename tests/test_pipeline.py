"""Unit tests on the small fixture season in conftest.py."""
import zipfile

import duckdb
import pytest

from f1pipeline import analyze, extract, quality, transform
from tests.conftest import FIXTURE, write_fixture


def q(db, sql):
    with duckdb.connect(str(db), read_only=True) as con:
        return con.execute(sql).fetchall()


# ---------- transform ----------
def test_models_have_expected_rows(warehouse):
    assert q(warehouse, "SELECT COUNT(*) FROM dim_race") == [(2,)]
    assert q(warehouse, "SELECT COUNT(*) FROM fct_race_result") == [(6,)]
    assert q(warehouse, "SELECT COUNT(*) FROM fct_pit_stop") == [(2,)]


def test_retirement_has_no_finish_position(warehouse):
    assert q(warehouse, "SELECT finish_position, retirement_reason FROM fct_race_result WHERE driver_id='lec' AND race_id=1") == [(None, "Engine")]


def test_season_points_include_sprints(warehouse):
    rows = dict(q(warehouse, "SELECT driver_id, points FROM mart_driver_season_points"))
    assert rows == {"nor": 43, "ver": 43, "lec": 23}


def test_cumulative_points_by_round(warehouse):
    rows = q(warehouse, "SELECT round, cumulative_points FROM mart_driver_points_by_round WHERE driver_id='lec' ORDER BY round")
    assert rows == [(1, 0), (2, 23)]


def test_transform_is_idempotent(tmp_path):
    raw = tmp_path / "raw"
    write_fixture(raw)
    db = tmp_path / "f1.duckdb"
    transform.run(raw, db)
    transform.run(raw, db)
    assert q(db, "SELECT COUNT(*) FROM fct_race_result") == [(6,)]


# ---------- quality ----------
def test_all_checks_pass_on_clean_data(warehouse, tmp_path):
    results = quality.run(warehouse, tmp_path / "report.json")
    assert all(r.passed for r in results)
    assert (tmp_path / "report.json").exists()


def test_points_mismatch_is_caught(tmp_path):
    header, rows = FIXTURE["season_driver_standings"]
    bad = [r[:] for r in rows]
    bad[0][2] = 40  # official total no longer matches the race results
    raw, db = tmp_path / "raw", tmp_path / "f1.duckdb"
    write_fixture(raw, {"season_driver_standings": (header, bad)})
    transform.run(raw, db)
    with pytest.raises(RuntimeError, match="season_points_reconcile"):
        quality.run(db, tmp_path / "report.json")


def test_duplicate_result_is_caught(tmp_path):
    header, rows = FIXTURE["race_results"]
    raw, db = tmp_path / "raw", tmp_path / "f1.duckdb"
    write_fixture(raw, {"race_results": (header, rows + [rows[1]])})
    transform.run(raw, db)
    with pytest.raises(RuntimeError, match="one_result_per_car"):
        quality.run(db, tmp_path / "report.json")


def test_two_winners_is_caught(tmp_path):
    header, rows = FIXTURE["race_results"]
    bad = [r[:] for r in rows]
    bad[1][3], bad[1][4] = 1, "1"  # second car in race 1 also marked as winner
    raw, db = tmp_path / "raw", tmp_path / "f1.duckdb"
    write_fixture(raw, {"race_results": (header, bad)})
    transform.run(raw, db)
    with pytest.raises(RuntimeError, match="one_winner_per_race"):
        quality.run(db, tmp_path / "report.json")


# ---------- analyses ----------
def test_analyses(warehouse, tmp_path):
    out = analyze.run(warehouse, tmp_path / "tables")
    pole = out["pole_to_win_by_decade"].iloc[0]
    assert (pole.races, pole.pole_wins, pole.pole_win_pct) == (2, 1, 50.0)
    grid1 = out["positions_gained_by_grid"].set_index("grid_position").loc[1]
    assert grid1.avg_places_gained == -0.5
    assert out["pit_lane_time_by_season"].iloc[0].median_pit_lane_seconds == 23.0
    dom = out["team_dominance_by_season"].iloc[0]
    assert dom.win_share_pct == 50.0
    assert set(out["latest_season_title_race"].driver_name) == {"Max Verstappen", "Lando Norris", "Charles Leclerc"}


# ---------- extract ----------
def test_unpack_skips_unsafe_paths(tmp_path):
    zpath = tmp_path / "release.zip"
    raw = tmp_path / "raw"
    raw.mkdir()
    write_fixture(tmp_path / "src")
    with zipfile.ZipFile(zpath, "w") as zf:
        for f in (tmp_path / "src").iterdir():
            zf.write(f, f.name)
        zf.writestr("../evil.csv", "x")
    files = extract.unpack(zpath, raw)
    assert len(files) == len(FIXTURE)
    assert not (tmp_path / "evil.csv").exists()


def test_unpack_fails_when_a_table_is_missing(tmp_path):
    zpath = tmp_path / "release.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("f1db-races.csv", "id\n1\n")
    with pytest.raises(FileNotFoundError):
        extract.unpack(zpath, tmp_path)
