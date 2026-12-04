from pathlib import Path

COMPOSE = Path(__file__).resolve().parent.parent / "docker-compose.yml"


def test_db_healthcheck_uses_tcp_not_the_socket():
    # `-h localhost` uses the socket, which the temporary first-run MySQL server
    # (--skip-networking) also serves: the db would be "healthy" too early.
    line = next(x for x in COMPOSE.read_text().splitlines() if "mysqladmin ping" in x)
    assert "-h 127.0.0.1" in line
