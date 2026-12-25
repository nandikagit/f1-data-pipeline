"""Copy the latest dataset totals from outputs/summary.json into the README."""
import json
import re
from pathlib import Path

s = json.loads(Path("outputs/summary.json").read_text())
new = (f"**{s['seasons']:,} seasons, {s['races']:,} races, "
       f"{s['race_results']:,} race results and {s['pit_stops']:,} pit stops**")
readme = Path("README.md")
text, n = re.subn(r"\*\*[\d,]+ seasons, [\d,]+ races, [\d,]+ race results and [\d,]+ pit stops\*\*",
                  new, readme.read_text(encoding="utf-8"))
if n != 1:
    raise SystemExit("README totals line not found")
readme.write_text(text, encoding="utf-8")
