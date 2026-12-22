"""Charts: one PNG per analysis, written to outputs/charts."""
from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

log = logging.getLogger(__name__)

INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
ACCENT = "#3f5f45"          # single-series colour (matches the portfolio site)
SERIES = ["#257de0", "#f47230", "#00b894"]  # validated categorical slots 1-3
GAIN, LOSS = "#257de0", "#f47230"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.titlecolor": INK,
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "figure.dpi": 100,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})


def _subtitle(ax, text: str) -> None:
    ax.text(0, 1.02, text, transform=ax.transAxes, color=MUTED, fontsize=10.5, va="bottom")


def _save(fig, name: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    log.info("chart %s", path.name)
    return path


def pole_to_win(df: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.6))
    labels = [f"{d}s" for d in df.decade]
    bars = ax.bar(labels, df.pole_win_pct, color=ACCENT, width=0.62)
    ax.bar_label(bars, labels=[f"{v:.0f}%" for v in df.pole_win_pct], padding=4, color=INK, fontsize=10)
    ax.set_ylim(0, 70)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", visible=False)
    ax.set_title("Pole position matters more than ever", pad=26)
    _subtitle(ax, "Share of races won by the driver starting on pole, by decade")
    return _save(fig, "pole_to_win_by_decade", out_dir)


def positions_gained(df: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.6))
    colors = [GAIN if v >= 0 else LOSS for v in df.avg_places_gained]
    ax.bar(df.grid_position, df.avg_places_gained, color=colors, width=0.7)
    ax.axhline(0, color=MUTED, linewidth=1)
    ax.set_xticks(df.grid_position)
    ax.set_xlabel("Starting grid position")
    ax.set_ylabel("Average places gained")
    ax.grid(axis="x", visible=False)
    ax.text(15.5, 4.6, "Back of the grid\ngains places", ha="right", va="top", color=INK, fontsize=10)
    ax.text(1, -1.6, "Front-runners\ncan only lose", ha="left", va="top", color=INK, fontsize=10)
    ax.set_ylim(-2.4, 6)
    ax.set_title("Where you start shapes where you finish", pad=26)
    _subtitle(ax, "Average places gained (blue) or lost (orange) from each grid slot, 2010–present")
    return _save(fig, "positions_gained_by_grid", out_dir)


def team_dominance(df: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(df.year, df.win_share_pct, color=ACCENT, linewidth=2)
    ax.fill_between(df.year, df.win_share_pct, color=ACCENT, alpha=0.10, linewidth=0)
    ax.set_ylim(0, 118)
    ax.set_yticks(range(0, 101, 20))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    peaks = df.nlargest(3, "win_share_pct").sort_values("year")
    offsets = [(0, 10, "center"), (-10, 6, "right"), (10, 6, "left")]
    for (_, r), (dx, dy, ha) in zip(peaks.iterrows(), offsets):
        ax.scatter(r.year, r.win_share_pct, s=40, color=ACCENT, edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(f"{r.top_team} {r.year}\n{r.wins} of {r.races} wins", (r.year, r.win_share_pct),
                    xytext=(dx, dy), textcoords="offset points", ha=ha, va="bottom", fontsize=9.5, color=INK)
    ax.set_title("Eras of dominance", pad=26)
    _subtitle(ax, "Share of each season's races won by its most successful team")
    return _save(fig, "team_dominance_by_season", out_dir)


def pit_lane_time(df: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(df.year, df.median_pit_lane_seconds, color=ACCENT, linewidth=2, marker="o", markersize=4.5,
            markerfacecolor=ACCENT, markeredgecolor="white", markeredgewidth=1.2)
    ax.set_ylim(15, 35)
    ax.set_yticks(range(15, 36, 5))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}s")
    first, last = df.iloc[0], df.iloc[-1]
    ax.annotate(f"{first.median_pit_lane_seconds:.1f}s", (first.year, first.median_pit_lane_seconds),
                xytext=(0, -18), textcoords="offset points", ha="center", fontsize=10, color=INK)
    ax.annotate(f"{last.median_pit_lane_seconds:.1f}s", (last.year, last.median_pit_lane_seconds),
                xytext=(8, 0), textcoords="offset points", ha="left", va="center", fontsize=10, color=INK)
    ax.axvspan(2009.5, 2010.5, color=GRID, alpha=0.8, linewidth=0)
    ax.text(2010, 33.8, "Refuelling banned", ha="center", fontsize=9, color=MUTED)
    ax.set_title("Pit stops have got quicker", pad=26)
    _subtitle(ax, "Median time spent in the pit lane per stop (entry to exit)")
    return _save(fig, "pit_lane_time_by_season", out_dir)


def title_race(df: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 4.8))
    year = int(df.year.iloc[0])
    final = df[df["round"] == df["round"].max()].sort_values("cumulative_points", ascending=False)
    for color, name in zip(SERIES, final.driver_name):
        d = df[df.driver_name == name]
        ax.plot(d["round"], d.cumulative_points, color=color, linewidth=2, label=name)
        last = d.iloc[-1]
        ax.annotate(f"{name}  {last.cumulative_points:.0f}", (last["round"], last.cumulative_points),
                    xytext=(8, 0), textcoords="offset points", va="center", fontsize=10, color=INK)
    ax.set_xlim(1, df["round"].max() + 5)
    ax.set_xticks(range(1, int(df["round"].max()) + 1, 2))
    ax.set_xlabel("Round")
    ax.set_ylabel("Points")
    ax.set_title(f"The {year} title race", pad=26)
    _subtitle(ax, "Cumulative points for the top three drivers, race and sprint points combined")
    return _save(fig, "latest_season_title_race", out_dir)


def run(table_dir: Path = config.TABLE_DIR, out_dir: Path = config.CHART_DIR) -> list[Path]:
    read = lambda n: pd.read_csv(table_dir / f"{n}.csv")  # noqa: E731
    return [
        pole_to_win(read("pole_to_win_by_decade"), out_dir),
        positions_gained(read("positions_gained_by_grid"), out_dir),
        team_dominance(read("team_dominance_by_season"), out_dir),
        pit_lane_time(read("pit_lane_time_by_season"), out_dir),
        title_race(read("latest_season_title_race"), out_dir),
    ]
