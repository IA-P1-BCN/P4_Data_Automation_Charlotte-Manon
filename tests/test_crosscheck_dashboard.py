import pytest

from scripts import crosscheck_dashboard


def test_main_reads_the_env_file_before_asking_for_the_database_url(monkeypatch):
    calls = []
    monkeypatch.setattr(crosscheck_dashboard, "load_dotenv", lambda: calls.append("load_dotenv"), raising=False)

    def stop_here():
        calls.append("get_db_url")
        raise SystemExit

    monkeypatch.setattr(crosscheck_dashboard, "get_db_url", stop_here)
    monkeypatch.setattr(crosscheck_dashboard.pd, "read_csv", lambda path: None)

    with pytest.raises(SystemExit):
        crosscheck_dashboard.main()

    assert calls == ["load_dotenv", "get_db_url"]
