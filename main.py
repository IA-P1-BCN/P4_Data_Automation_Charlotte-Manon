import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from pandas import DataFrame
from pandas.errors import DatabaseError as PandasDatabaseError
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ArgumentError, DatabaseError, OperationalError

from src.config import get_db_url
from src.olist_ETL import GrainValidationError, build_datasets, validate_grain

OUTPUT_DIR = Path(__file__).parent / "output"
# MySQL error numbers that mean "cannot connect / log in" (2002 socket, 2003 refused, 2005 unknown
# host, 2006 gone away, 2013 lost connection, 1045 access denied, 1049 unknown database)
CONNECTION_ERRNOS = {2002, 2003, 2005, 2006, 2013, 1045, 1049}


def _fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def _write_csvs(datasets: dict[str, DataFrame], output_dir: Path) -> None:
    """Write the 3 files to a temp folder first, then move them in: a failed write keeps the old CSVs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    # temp folder INSIDE output_dir: same disk, so os.replace is a rename, not a copy
    with tempfile.TemporaryDirectory(dir=output_dir, prefix=".tmp-") as tmp:
        for name, df in datasets.items():
            df.to_csv(Path(tmp) / f"{name}.csv", index=False)
        # Windows only: Excel locks an open file, so opening it for append fails BEFORE anything is moved.
        # On macOS/Linux an open file is not locked and this check never fails.
        for name in datasets:
            target = output_dir / f"{name}.csv"
            if target.exists():
                target.open("ab").close()
        # ponytail: the 3 renames are still not one atomic step; a rename failing between two
        # of them could mix files (very unlikely after the check above). Upgrade: swap whole folders.
        for name, df in datasets.items():
            os.replace(Path(tmp) / f"{name}.csv", output_dir / f"{name}.csv")
            print(f"  wrote {name}.csv ({len(df)} rows)")


def _unexpected(e: Exception) -> int:
    """One-line 'Unexpected error', even when the message spans several lines (pandas does that)."""
    return _fail(f"Unexpected error ({type(e).__name__}): {' '.join(str(e).split())}")


def _is_connection_error(e: DatabaseError) -> bool:
    return isinstance(e, OperationalError) or getattr(e.orig, "errno", None) in CONNECTION_ERRNOS


def run(engine: Engine | None = None, output_dir: Path = OUTPUT_DIR) -> int:
    """Run the whole ETL. Returns the exit code: 0 = success, 1 = failure."""
    owns_engine = engine is None
    if owns_engine:
        try:
            engine = create_engine(get_db_url())
        except ValueError as e:  # only get_db_url raises it: missing or invalid DB_* variable
            return _fail(f"Configuration error. {e} (check your .env, see .env.example)")
        except (ArgumentError, ImportError) as e:  # malformed URL, missing MySQL driver
            return _fail(f"Invalid database settings. {e} (check DB_* in your .env)")
    try:
        datasets = build_datasets(engine)
        validate_grain(datasets, engine)  # raises before any CSV is written
    except GrainValidationError as e:
        return _fail(f"Validation failed, no CSV written. {e}")
    except (DatabaseError, PandasDatabaseError) as e:
        # pandas.read_sql re-raises driver errors as its own DatabaseError, the SQLAlchemy one is __cause__
        database_error = e if isinstance(e, DatabaseError) else e.__cause__
        if not isinstance(database_error, DatabaseError):  # a pandas error not caused by the database
            return _unexpected(e)
        if _is_connection_error(database_error):
            return _fail(f"Cannot reach MySQL. Is the container up and the .env correct? ({database_error.orig})")
        return _fail(f"The database query failed. Is Olist loaded (README, step 5)? ({database_error.orig})")
    except Exception as e:  # last net: one clean line instead of a stack trace
        return _unexpected(e)
    finally:
        if owns_engine:
            engine.dispose()

    try:
        _write_csvs(datasets, output_dir)
    except OSError as e:
        return _fail(f"Cannot write the CSV files to {output_dir}. Is one open in another program? ({e})")
    print(f"{len(datasets)}/{len(datasets)} CSV generated in {output_dir}")
    return 0


if __name__ == "__main__":
    load_dotenv()  # read .env here, not when src.config is imported
    sys.exit(run())
