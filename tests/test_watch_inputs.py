import os

from scripts import watch_inputs as w
from scripts.load_olist import TABLES


def make_files(folder):
    for name in TABLES:
        (folder / name).write_text("x")


def no_wait(_seconds):
    pass


def test_signature_is_none_when_a_file_is_missing(tmp_path):
    make_files(tmp_path)
    (tmp_path / "olist_orders_dataset.csv").unlink()
    assert w.signature(tmp_path) is None


def test_signature_changes_when_a_file_is_rewritten(tmp_path):
    make_files(tmp_path)
    before = w.signature(tmp_path)
    os.utime(tmp_path / "olist_orders_dataset.csv", ns=(5_000_000_000, 5_000_000_000))
    assert w.signature(tmp_path) != before


def test_signature_changes_when_the_size_changes_but_not_the_mtime(tmp_path):
    make_files(tmp_path)
    f = tmp_path / "olist_orders_dataset.csv"
    os.utime(f, ns=(5_000_000_000, 5_000_000_000))
    before = w.signature(tmp_path)
    f.write_text("longer content")
    os.utime(f, ns=(5_000_000_000, 5_000_000_000))  # same mtime, different size
    assert w.signature(tmp_path) != before


def test_runs_once_when_the_files_are_new(tmp_path):
    make_files(tmp_path)
    calls = []
    last = w.watch_once(tmp_path, None, run=calls.append, wait=no_wait)
    assert len(calls) == 1
    assert last == w.signature(tmp_path)


def test_same_signature_does_not_run_again(tmp_path):
    make_files(tmp_path)
    sig = w.signature(tmp_path)
    calls = []
    assert w.watch_once(tmp_path, sig, run=calls.append, wait=no_wait) == sig
    assert calls == []


def test_a_missing_file_runs_nothing(tmp_path):
    (tmp_path / "olist_orders_dataset.csv").write_text("x")
    calls = []
    assert w.watch_once(tmp_path, None, run=calls.append, wait=no_wait) is None
    assert calls == []


def test_files_still_being_written_wait_for_the_next_round(tmp_path):
    make_files(tmp_path)

    def file_changes_during_the_wait(_seconds):
        os.utime(tmp_path / "olist_orders_dataset.csv", ns=(5_000_000_000, 5_000_000_000))

    calls = []
    assert w.watch_once(tmp_path, None, run=calls.append, wait=file_changes_during_the_wait) is None
    assert calls == []


def test_a_failed_run_is_not_retried_until_the_files_change(tmp_path):
    make_files(tmp_path)
    last = w.watch_once(tmp_path, None, run=lambda _dir: False, wait=no_wait)
    calls = []
    assert w.watch_once(tmp_path, last, run=calls.append, wait=no_wait) == last
    assert calls == []


def test_the_etl_is_not_run_when_the_load_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(w, "load_olist", lambda _dir: 1)
    ran = []
    monkeypatch.setattr(w.subprocess, "run", lambda *args, **kwargs: ran.append(args))
    assert w.run_pipeline(tmp_path) is False
    assert ran == []


def test_the_etl_runs_after_a_good_load(monkeypatch, tmp_path):
    class Done:
        returncode = 0

    monkeypatch.setattr(w, "load_olist", lambda _dir: 0)
    monkeypatch.setattr(w.subprocess, "run", lambda *args, **kwargs: Done())
    assert w.run_pipeline(tmp_path) is True

def test_an_unexpected_error_in_a_run_does_not_stop_the_watcher(tmp_path, capsys):
    make_files(tmp_path)

    def boom(_dir):
        raise PermissionError("locked")

    last = w.watch_once(tmp_path, None, run=boom, wait=no_wait)
    assert last == w.signature(tmp_path)  # handled: no retry until the files change
    assert "ERROR" in capsys.readouterr().out


def test_signature_is_none_when_a_file_cannot_be_read(monkeypatch, tmp_path):
    make_files(tmp_path)

    def denied(self, *args, **kwargs):
        raise PermissionError("locked")

    monkeypatch.setattr(w.Path, "stat", denied)
    assert w.signature(tmp_path) is None
