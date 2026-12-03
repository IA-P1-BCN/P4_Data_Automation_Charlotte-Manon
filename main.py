import os
import sys
import tempfile
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.exc import DatabaseError

from src.config import get_db_url
from src.olist_ETL import GrainValidationError, build_datasets, validate_grain

OUTPUT_DIR = Path(__file__).parent / "output"


def _fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _write_csvs(datasets: dict, output_dir: Path) -> None:
    """Write the 3 files to a temp folder first, then move them in: a failed write keeps the old CSVs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    # temp folder INSIDE output_dir: same disk, so os.replace is a rename, not a copy
    with tempfile.TemporaryDirectory(dir=output_dir, prefix=".tmp-") as tmp:
        for name, df in datasets.items():
            df.to_csv(Path(tmp) / f"{name}.csv", index=False)
        for name in datasets:  # fail BEFORE moving anything if a target is locked (Excel on Windows)
            target = output_dir / f"{name}.csv"
            if target.exists():
                target.open("ab").close()
        # ponytail: the 3 renames are still not one atomic step; a rename failing between two
        # of them could mix files (very unlikely after the check above). Upgrade: swap whole folders.
        for name, df in datasets.items():
            os.replace(Path(tmp) / f"{name}.csv", output_dir / f"{name}.csv")
            print(f"  wrote {name}.csv ({len(df)} rows)")


def run(engine=None, output_dir: Path = OUTPUT_DIR) -> int:
    """Run the whole ETL. Returns the exit code: 0 = success, 1 = failure."""
    try:
        if engine is None:
            engine = create_engine(get_db_url())
        datasets = build_datasets(engine)
        validate_grain(datasets, engine)  # raises before any CSV is written
    except GrainValidationError as e:
        return _fail(f"Validation failed, no CSV written. {e}")
    except ValueError as e:  # GrainValidationError is a ValueError too: it must stay above
        return _fail(f"Configuration error. {e} (check your .env, see .env.example)")
    except DatabaseError as e:  # also covers OperationalError (its child)
        return _fail(f"Cannot reach MySQL. Is the container up and the .env correct? ({e.orig})")

    try:
        _write_csvs(datasets, output_dir)
    except OSError as e:
        return _fail(f"Cannot write the CSV files to {output_dir}. Is one open in another program? ({e})")
    print(f"{len(datasets)}/{len(datasets)} CSV generated in {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(run())
