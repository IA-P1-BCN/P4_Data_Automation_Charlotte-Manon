"""Data freshness: the 'Data as of' date and the detection of rewritten CSV files."""

import os
from datetime import datetime, timezone

from freshness import current_versions, data_as_of, has_new_data


def test_current_versions_reads_the_modification_time_of_existing_files(tmp_path):
    (tmp_path / "a.csv").write_text("x")
    os.utime(tmp_path / "a.csv", (1_000.0, 1_000.0))

    versions = current_versions({"a": tmp_path / "a.csv", "b": tmp_path / "missing.csv"})

    assert versions == {"a": 1_000.0}


def test_data_as_of_shows_the_latest_file_in_utc():
    older = datetime(2026, 12, 3, 13, 8, tzinfo=timezone.utc).timestamp()
    newer = datetime(2026, 12, 4, 9, 5, tzinfo=timezone.utc).timestamp()

    assert data_as_of({"pedidos": older, "vendedores": newer}) == "Data as of 4 Dec 2026, 09:05 UTC"


def test_has_new_data_when_a_file_is_rewritten_added_or_removed():
    loaded = {"pedidos": 1.0, "vendedores": 2.0}

    assert not has_new_data(loaded, {"pedidos": 1.0, "vendedores": 2.0})
    assert has_new_data(loaded, {"pedidos": 5.0, "vendedores": 2.0})
    assert has_new_data(loaded, {"pedidos": 1.0})
    assert has_new_data(loaded, {**loaded, "catalogo_productos": 3.0})
