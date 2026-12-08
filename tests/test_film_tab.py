"""The Film tab: it plays the recorded film, and says so when the file is missing."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def run_film_tab(film_path: Path) -> AppTest:
    def script(path):
        from app import render_film_tab

        render_film_tab(path)

    return AppTest.from_function(script, args=(film_path,)).run()


def test_film_tab_plays_the_film_and_says_it_ignores_the_filters(tmp_path):
    film = tmp_path / "film.mp4"
    film.write_bytes(b"not a real video")

    app = run_film_tab(film)

    assert not app.exception
    assert len(app.get("video")) == 1
    assert "does not follow the filters" in app.caption[0].value


def test_film_tab_explains_a_missing_film(tmp_path):
    app = run_film_tab(tmp_path / "film.mp4")

    assert not app.exception
    assert not app.get("video")
    assert "film.mp4" in app.info[0].value
