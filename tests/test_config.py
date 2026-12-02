import pytest
from sqlalchemy.engine import URL

from src.config import get_db_url

VARS = {"DB_HOST": "localhost", "DB_PORT": "3306", "DB_USER": "root",
        "DB_PASSWORD": "p@ss/word", "DB_NAME": "olist"}


@pytest.fixture
def env(monkeypatch):
    for k, v in VARS.items():
        monkeypatch.setenv(k, v)
    return monkeypatch


def test_builds_mysql_url_from_env(env):
    url = get_db_url()
    assert isinstance(url, URL)
    assert url.drivername == "mysql+mysqlconnector"
    assert (url.host, url.port, url.username, url.database) == ("localhost", 3306, "root", "olist")


def test_special_characters_in_password_are_escaped(env):
    assert "p%40ss%2Fword" in get_db_url().render_as_string(hide_password=False)


def test_missing_variables_are_all_named_in_the_error(env):
    env.delenv("DB_HOST")
    env.delenv("DB_PASSWORD")
    with pytest.raises(ValueError, match="DB_HOST.*DB_PASSWORD"):
        get_db_url()


def test_non_numeric_port_error_names_the_variable(env):
    env.setenv("DB_PORT", "abc")
    with pytest.raises(ValueError, match="DB_PORT"):
        get_db_url()
