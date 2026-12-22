"""Extract: download the latest F1DB CSV release and unpack it into data/raw."""
from __future__ import annotations

import hashlib
import json
import logging
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from . import config

log = logging.getLogger(__name__)


def download(url: str = config.F1DB_URL, dest_dir: Path = config.RAW_DIR) -> Path:
    """Download the release zip and record where it came from and its checksum."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dest_dir / "f1db-csv.zip"
    log.info("Downloading %s", url)
    with urllib.request.urlopen(url, timeout=120) as resp, open(zip_path, "wb") as fh:
        fh.write(resp.read())
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    manifest = {
        "source": url,
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": digest,
        "bytes": zip_path.stat().st_size,
    }
    (dest_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    log.info("Saved %s (%s bytes, sha256 %s…)", zip_path.name, manifest["bytes"], digest[:12])
    return zip_path


def unpack(zip_path: Path, dest_dir: Path = config.RAW_DIR) -> list[Path]:
    """Unpack only the CSVs the pipeline uses, refusing any unsafe member paths."""
    wanted = set(config.SOURCE_TABLES.values())
    out: list[Path] = []
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.namelist():
            name = Path(member).name
            if name not in wanted or Path(member).is_absolute() or ".." in Path(member).parts:
                continue
            target = dest_dir / name
            target.write_bytes(zf.read(member))
            out.append(target)
    missing = wanted - {p.name for p in out}
    if missing:
        raise FileNotFoundError(f"Release is missing expected tables: {sorted(missing)}")
    log.info("Unpacked %d tables", len(out))
    return out


def run(url: str = config.F1DB_URL) -> list[Path]:
    return unpack(download(url))
