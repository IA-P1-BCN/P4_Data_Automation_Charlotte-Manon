"""Rerun the pipeline (load the 9 CSV into MySQL, then the ETL) when the 9 input CSV change."""

import os
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from scripts.load_olist import TABLES
from scripts.load_olist import main as load_olist

STABLE_SECONDS = 3  # the files must stay unchanged this long: the copy is finished
POLL_SECONDS = 5
ROOT = Path(__file__).resolve().parent.parent  # main.py lives here, whatever the current directory


def signature(input_dir: Path) -> tuple | None:
    """Last-modified time and size of each input file. None if a file is missing."""
    try:
        stats = [(input_dir / name).stat() for name in TABLES]
        return tuple((st.st_mtime_ns, st.st_size) for st in stats)  # size catches a replacement that keeps the mtime
    except OSError:  # a file is missing, still being copied, or locked
        return None


def run_pipeline(input_dir: Path) -> bool:
    """Load the CSV into MySQL, then run the ETL. True only if both worked."""
    if load_olist(input_dir) != 0:  # 0 = loaded, 1 = failure (already printed)
        return False
    return subprocess.run([sys.executable, "main.py"], cwd=ROOT).returncode == 0


def watch_once(input_dir: Path, last_done: tuple | None, run=run_pipeline, wait=time.sleep) -> tuple | None:
    """One polling round. Returns the signature to remember as 'already handled'."""
    before = signature(input_dir)
    if before is None or before == last_done:
        return last_done
    wait(STABLE_SECONDS)
    if signature(input_dir) != before:  # still being written: try again next round
        return last_done
    try:
        run(input_dir)
    except Exception as error:  # the watcher must keep polling whatever happens in a run
        print(f"ERROR: run failed: {error}", flush=True)
    return before  # remembered even if the run failed: no retry until the files change


def main() -> None:
    load_dotenv()
    input_dir = Path(os.getenv("INPUT_DIR", "kaggle"))
    print(f"watching {input_dir}", flush=True)
    last_done = None
    while True:
        last_done = watch_once(input_dir, last_done)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()  