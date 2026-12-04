"""How fresh the CSVs are: the date shown to the user and the detection of rewritten files (no Streamlit)."""

from datetime import datetime, timezone
from pathlib import Path

# Modification time of each CSV, by dataset name.
DataVersions = dict[str, float]


def current_versions(paths: dict[str, Path]) -> DataVersions:
    """Modification time of every file that exists (a missing file is left out)."""
    return {name: path.stat().st_mtime for name, path in paths.items() if path.exists()}


def data_as_of(versions: DataVersions) -> str:
    """'Data as of 3 Dec 2026, 12:08 UTC': the latest modification time of the files.

    UTC, not local time: the dashboard runs in a container whose clock zone is not the user's.
    """
    latest = datetime.fromtimestamp(max(versions.values()), tz=timezone.utc)
    return f"Data as of {latest.day} {latest:%b %Y, %H:%M} UTC"


def has_new_data(loaded: DataVersions, current: DataVersions) -> bool:
    """True when a file was rewritten, added or removed since `loaded`."""
    return loaded != current
