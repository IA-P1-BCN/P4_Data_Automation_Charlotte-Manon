import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()

_REQUIRED = ["DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME"]


def get_db_url() -> URL:
    missing = [name for name in _REQUIRED if not os.getenv(name)]
    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")
    try:
        port = int(os.environ["DB_PORT"])
    except ValueError:
        raise ValueError(f"DB_PORT must be a number, got {os.environ['DB_PORT']!r}") from None
    return URL.create(
        "mysql+mysqlconnector",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=port,
        database=os.environ["DB_NAME"],
    )
