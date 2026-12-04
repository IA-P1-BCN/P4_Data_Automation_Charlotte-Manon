from pathlib import Path

COMPOSE = Path(__file__).resolve().parent.parent / "docker-compose.yml"


def test_db_healthcheck_uses_tcp_not_the_socket():
    # `-h localhost` uses the socket, which the temporary first-run MySQL server
    # (--skip-networking) also serves: the db would be "healthy" too early.
    lines = COMPOSE.read_text(encoding="utf-8").splitlines()
    line = next((x for x in lines if "mysqladmin ping" in x), None)
    assert line is not None, "no mysqladmin ping line in docker-compose.yml"
    assert "-h 127.0.0.1 " in line  # trailing space: not 127.0.0.10
    assert "localhost" not in line
