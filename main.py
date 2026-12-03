import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.exc import DatabaseError

from src.config import get_db_url
from src.olist_ETL import GrainValidationError, build_datasets, validate_grain

OUTPUT_DIR = Path(__file__).parent / "output"


def _fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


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

    output_dir.mkdir(parents=True, exist_ok=True)
    for name, df in datasets.items():
        df.to_csv(output_dir / f"{name}.csv", index=False)
        print(f"  wrote {name}.csv ({len(df)} rows)")
    print(f"{len(datasets)}/{len(datasets)} CSV generated in {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(run())
