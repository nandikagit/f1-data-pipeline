"""Run the pipeline: python -m f1pipeline [extract|transform|quality|analyze|charts|all]"""
from __future__ import annotations

import argparse
import logging
import time

from . import analyze, charts, extract, quality, transform

STEPS = {
    "extract": extract.run,
    "transform": transform.run,
    "quality": quality.run,
    "analyze": analyze.run,
    "charts": charts.run,
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="F1 data pipeline")
    parser.add_argument("step", nargs="?", default="all", choices=[*STEPS, "all"])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-5s %(name)s: %(message)s")
    steps = list(STEPS) if args.step == "all" else [args.step]
    for name in steps:
        t0 = time.perf_counter()
        logging.info("── %s ──", name)
        STEPS[name]()
        logging.info("%s finished in %.1fs", name, time.perf_counter() - t0)


if __name__ == "__main__":
    main()
