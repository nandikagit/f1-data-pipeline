# F1 data pipeline

![pipeline](https://github.com/nandikagit/f1-data-pipeline/actions/workflows/pipeline.yml/badge.svg)
[![Live demo](https://img.shields.io/badge/live_demo-open_dashboard-3f5f45)](https://nandikagit.github.io/f1-data-pipeline/)

[![Interactive F1 dashboard: click to open](docs/dashboard.png)](https://nandikagit.github.io/f1-data-pipeline/)

**[Open the interactive dashboard](https://nandikagit.github.io/f1-data-pipeline/)** to explore the results in your browser.

An end-to-end data pipeline over every Formula 1 World Championship race since 1950: **77 seasons, 1,172 races, 27,797 race results and 22,866 pit stops**. It downloads the open [F1DB](https://github.com/f1db/f1db) dataset, models it into a small star schema in DuckDB, runs data-quality checks that stop the pipeline on failure, and produces the analyses and charts below.

```
F1DB release (CSV zip)
   │  extract    download, record sha256 + source in a manifest, unpack 9 tables
   ▼
raw_* tables     DuckDB, loaded as-is
   │  transform  SQL models (f1pipeline/sql/models.sql)
   ▼
dim_race · dim_driver · dim_constructor
fct_race_result · fct_sprint_result · fct_pit_stop
mart_driver_season_points · mart_driver_points_by_round
   │  quality    9 checks; any failure stops the run
   ▼
   │  analyze    SQL → outputs/tables/*.csv
   ▼
   │  charts     matplotlib → outputs/charts/*.png
```

## Run it

```bash
pip install -r requirements.txt
python -m f1pipeline          # runs every step (about 4 seconds)
pytest                        # 18 tests
```

Each step also runs on its own: `python -m f1pipeline extract|transform|quality|analyze|charts`. Every model is rebuilt from scratch, so reruns are safe.

## How I know it works

**1. Data-quality checks** ([`quality.py`](f1pipeline/quality.py)). Each check is a SQL query that returns the rows breaking a rule. The pipeline stops if any check returns rows. Results are written to [`outputs/quality_report.json`](outputs/quality_report.json).

| Check | Rule |
|---|---|
| race_id_unique | Every race appears once |
| one_result_per_car | No driver has two results in one race for one team (1950s shared drives and DNS car swaps allowed) |
| results_reference_races / _drivers | Every result points at a known race and driver |
| one_winner_per_race | Every race has exactly one winner (a shared car counts once) |
| points_non_negative | No negative points |
| pit_times_plausible | Every pit stop has a positive pit-lane time |
| **season_points_reconcile** | From 2010 on, every driver's points rebuilt from individual race and sprint results equal the official season total |
| **champions_reconcile** | From 2010 on, the driver with the most rebuilt points is the official champion |

The two reconciliations are the strongest proof: points are summed bottom-up from tens of thousands of rows and must match the published standings exactly.

When I first ran the checks, two of them failed on real history: in the 1950s two drivers sometimes shared one car and were both credited with the result, and a couple of drivers switched cars before the start. I made the checks aware of these cases instead of deleting the rows.

**2. Tests** ([`tests/`](tests/)). 12 unit tests run against a hand-made two-race season small enough to check by eye, including tests that break the data on purpose (wrong standings, duplicate rows, two winners) and confirm the checks catch it. 6 more tests run against the real warehouse and compare it with well-known facts: Farina won the first race, Red Bull won 21 of 22 races in 2023, Verstappen scored 575 points that year, Hamilton had 105 wins by the end of 2024, and Schumacher and Hamilton have seven titles each.

**3. CI** ([`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml)). GitHub Actions runs the unit tests, the full pipeline and the real-data tests on every push and every day, so new race results are picked up and checked automatically. If everything passes, it commits any changed outputs back to the repo and publishes the refreshed [dashboard](https://nandikagit.github.io/f1-data-pipeline/) to GitHub Pages.

## What the data shows

### Pole position matters more than ever
The driver starting on pole wins **57% of races in the 2020s**, up from 28% in the 1980s.

![Pole to win by decade](outputs/charts/pole_to_win_by_decade.png)

### Where you start shapes where you finish
Since 2010, cars starting at the back gain about 5 places on average, while the front rows lose about 1. Front-runners have nowhere to go but backwards; retirements push everyone else forwards.

![Positions gained by grid slot](outputs/charts/positions_gained_by_grid.png)

### Eras of dominance
The most dominant seasons: Red Bull 2023 (21 of 22 wins), McLaren 1988 (15 of 16) and Mercedes 2016 (19 of 21).

![Team dominance](outputs/charts/team_dominance_by_season.png)

### Pit stops have got quicker
Median time in the pit lane fell from about 31 seconds in the mid-1990s to about 24 seconds today. Stops over two minutes (red flags, repairs) are excluded.

![Pit lane time](outputs/charts/pit_lane_time_by_season.png)

### The latest title race
Cumulative points for the top three in the most recent complete season in the dataset.

![Title race](outputs/charts/latest_season_title_race.png)

## Project layout

```
f1pipeline/
  extract.py      download + unpack the F1DB release
  transform.py    load raw CSVs into DuckDB, build models
  sql/models.sql  dimensional model
  quality.py      data-quality checks
  analyze.py      analysis queries → CSV
  charts.py       charts → PNG
tests/            unit tests (fixture) + real-data tests
outputs/          charts, tables, quality report, run log
index.html        interactive dashboard (GitHub Pages), reads outputs/
```

## Data

Race data from [F1DB](https://github.com/f1db/f1db), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code is MIT licensed.
