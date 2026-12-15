# Built-in modules
import json
import sys
from pathlib import Path

# Installed modules
import pytest

# Local modules
import src.backend.highscores as highscores_module
from src.backend import Highscores
from src.backend.highscores import highscore_path
from src.exceptions import HighScoreError

FILE_NAME = Path("scores.json")


@pytest.fixture(autouse=True)
def storage_dir(tmp_path: Path,
                monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect highscore storage to a ``data/`` folder inside ``tmp_path``.

    ``Highscores`` resolves its file through ``highscore_path``, which points
    into the real project (or the user's app data folder) and creates folders.
    Tests must never touch those, so it is replaced by a version that only
    joins the name onto a temporary ``data/`` folder. The folder is not
    created, fresh per test.
    """
    data_dir = tmp_path / "data"
    monkeypatch.setattr(highscores_module, "highscore_path",
                        lambda relative: data_dir / relative)
    return data_dir


@pytest.fixture
def highscores() -> Highscores:
    """Empty table backed by ``scores.json`` in a ``data/`` folder that
    doesn't exist yet, fresh per test."""
    return Highscores(FILE_NAME)


def write_raw(path: Path, content: str) -> None:
    """Write `content` to `path`, creating its folder first."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


class TestHighscorePath:
    """Validation of ``highscore_path``, where the file is stored."""

    @pytest.fixture
    def fake_home(self, tmp_path: Path,
                  monkeypatch: pytest.MonkeyPatch) -> Path:
        """Point the home folder and the per-OS env variables to tmp_path."""
        home = tmp_path / "home"
        home.mkdir()
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.setenv("USERPROFILE", str(home))
        for var in ("LOCALAPPDATA", "XDG_DATA_HOME"):
            monkeypatch.delenv(var, raising=False)
        return home

    def test_source_uses_project_data_folder(
            self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delattr(sys, "frozen", raising=False)
        monkeypatch.setattr(Path, "mkdir", lambda *args, **kwargs: None)
        project_root = Path(highscores_module.__file__).resolve().parents[2]
        assert highscore_path(FILE_NAME) == project_root / "data" / FILE_NAME

    def test_source_ignores_working_directory(
            self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delattr(sys, "frozen", raising=False)
        monkeypatch.setattr(Path, "mkdir", lambda *args, **kwargs: None)
        before = highscore_path(FILE_NAME)
        monkeypatch.chdir(tmp_path)
        assert highscore_path(FILE_NAME) == before

    def test_frozen_macos(self, fake_home: Path,
                          monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "platform", "darwin")
        path = highscore_path(FILE_NAME)
        support = fake_home / "Library" / "Application Support"
        expected_dir = support / "Pac-Man"
        assert path == expected_dir / FILE_NAME
        assert expected_dir.is_dir()

    def test_frozen_windows(self, fake_home: Path, tmp_path: Path,
                            monkeypatch: pytest.MonkeyPatch) -> None:
        local = tmp_path / "local"
        monkeypatch.setenv("LOCALAPPDATA", str(local))
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "platform", "win32")
        path = highscore_path(FILE_NAME)
        assert path == local / "Pac-Man" / FILE_NAME
        assert path.parent.is_dir()

    def test_frozen_windows_without_env(
            self, fake_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "platform", "win32")
        expected = fake_home / "AppData" / "Local" / "Pac-Man" / FILE_NAME
        assert highscore_path(FILE_NAME) == expected

    def test_frozen_linux(self, fake_home: Path, tmp_path: Path,
                          monkeypatch: pytest.MonkeyPatch) -> None:
        xdg = tmp_path / "xdg"
        monkeypatch.setenv("XDG_DATA_HOME", str(xdg))
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "platform", "linux")
        path = highscore_path(FILE_NAME)
        assert path == xdg / "Pac-Man" / FILE_NAME
        assert path.parent.is_dir()

    def test_frozen_linux_without_env(
            self, fake_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "platform", "linux")
        expected = fake_home / ".local" / "share" / "Pac-Man" / FILE_NAME
        assert highscore_path(FILE_NAME) == expected

    def test_creates_missing_folder_only(
            self, fake_home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "platform", "linux")
        path = highscore_path(FILE_NAME)
        assert path.parent.is_dir()
        assert not path.exists()    # the folder is created, not the file


class TestInit:
    """Validation of ``Highscores.__init__``."""

    def test_path_comes_from_highscore_path(self, highscores: Highscores,
                                            storage_dir: Path) -> None:
        assert highscores.path == storage_dir / FILE_NAME

    def test_starts_empty_and_does_not_read(self,
                                            highscores: Highscores) -> None:
        assert highscores.table == []
        assert not highscores.path.exists()


class TestInsert:
    """Validation of ``Highscores.insert``."""

    @pytest.mark.parametrize("name", ["", " Bad", "Again!!",
                                      "THISISTOLONGFORANAME"])
    def test_invalid_name(self, highscores: Highscores, name: str) -> None:
        assert not highscores.insert(name, 10)
        assert highscores.table == []

    def test_valid_insert(self, highscores: Highscores) -> None:
        assert highscores.insert("PacMaster", 50)
        assert len(highscores.table) == 1
        entry = highscores.table[0]
        assert entry.name == "PacMaster"
        assert entry.score == 50

    def test_negative_score(self, highscores: Highscores) -> None:
        assert not highscores.insert("Wrong", -50)
        assert highscores.table == []

    def test_keeps_top_ten_sorted(self, highscores: Highscores) -> None:
        for score in range(15):
            highscores.insert(f"P{score}", score)
        assert len(highscores.table) == 10
        scores = [entry.score for entry in highscores.table]
        assert scores == sorted(scores, reverse=True)


class TestQueries:
    """Validation of ``is_highscore`` and ``get_high_score``."""

    def test_high_score_of_empty_table(self, highscores: Highscores) -> None:
        assert highscores.get_high_score() == 0

    def test_high_score_is_the_best(self, highscores: Highscores) -> None:
        highscores.insert("Low", 10)
        highscores.insert("Top", 90)
        highscores.insert("Mid", 50)
        assert highscores.get_high_score() == 90

    def test_is_highscore_while_not_full(self,
                                         highscores: Highscores) -> None:
        highscores.insert("Pac", 100)
        assert highscores.is_highscore(1)

    def test_is_highscore_when_full(self, highscores: Highscores) -> None:
        for score in range(1, 11):
            highscores.insert(f"P{score}", score)
        assert not highscores.is_highscore(1)   # ties the lowest entry
        assert highscores.is_highscore(2)


class TestLoadSave:
    """Validation of ``Highscores.save and Highscores.load``."""

    def test_round_trip(self, highscores: Highscores) -> None:
        highscores.insert("Daniel", 42)
        highscores.insert("Martin", 67)
        highscores.save()
        new_table = Highscores(FILE_NAME)
        new_table.load()
        assert new_table.table == highscores.table

    def test_load_sorts_and_trims(self, highscores: Highscores) -> None:
        entries = [{"name": f"P{score}", "score": score}
                   for score in (5, 12, 1, 9, 3, 11, 7, 2, 10, 4, 8, 6)]
        write_raw(highscores.path, json.dumps(entries))
        highscores.load()
        scores = [entry.score for entry in highscores.table]
        assert scores == [12, 11, 10, 9, 8, 7, 6, 5, 4, 3]

    def test_save_creates_data_folder(self, highscores: Highscores) -> None:
        assert not highscores.path.parent.exists()
        highscores.insert("Pac", 10)
        highscores.save()
        assert highscores.path.is_file()

    def test_save_one_entry_per_line(self, highscores: Highscores) -> None:
        highscores.insert("Daniel", 42)
        highscores.insert("Martin", 67)
        highscores.save()
        lines = highscores.path.read_text().splitlines()
        assert lines[0] == "["
        assert lines[-1] == "]"
        assert len(lines) == len(highscores.table) + 2

    def test_save_empty_table(self, highscores: Highscores) -> None:
        highscores.save()
        assert highscores.path.read_text() == "[]\n"

    def test_missing_file(self, highscores: Highscores) -> None:
        with pytest.raises(HighScoreError):
            highscores.load()
        assert highscores.table == []

    def test_missing_file_error_shows_name_only(
            self, highscores: Highscores) -> None:
        with pytest.raises(HighScoreError) as error:
            highscores.load()
        message = str(error.value)
        assert FILE_NAME.name in message
        assert str(highscores.path.parent) not in message

    @pytest.mark.parametrize("content", [
        "{bad",
        "42",
        "null",
        '[{"name": "Bad!", "score": 1}]',
        '[{"name": "Al"}]'])
    def test_invalid_file(self, highscores: Highscores, content: str) -> None:
        write_raw(highscores.path, content)
        with pytest.raises(HighScoreError):
            highscores.load()
        assert highscores.table == []

    def test_invalid_file_error_shows_name_only(
            self, highscores: Highscores) -> None:
        write_raw(highscores.path, '[{"name": "Bad!", "score": 1}]')
        with pytest.raises(HighScoreError) as error:
            highscores.load()
        message = str(error.value)
        assert FILE_NAME.name in message
        assert str(highscores.path.parent) not in message

    def test_failed_load_clears_table(self, highscores: Highscores) -> None:
        highscores.insert("MrPac", 100)
        highscores.save()
        highscores.path.write_text("{bad")
        with pytest.raises(HighScoreError):
            highscores.load()
        assert highscores.table == []

    def test_save_failure_path_is_folder(self, highscores: Highscores) -> None:
        highscores.path.mkdir(parents=True)     # a folder where the file goes
        highscores.insert("Pac", 10)
        with pytest.raises(HighScoreError):
            highscores.save()

    def test_save_failure_parent_is_file(self, storage_dir: Path) -> None:
        storage_dir.write_text("not a folder")  # blocks the ``data/`` folder
        highscores = Highscores(FILE_NAME)
        highscores.insert("Pac", 10)
        with pytest.raises(HighScoreError):
            highscores.save()

    def test_reset_clears_table_and_file(self, highscores: Highscores) -> None:
        highscores.insert("Pac", 10)
        highscores.save()
        highscores.reset()
        assert highscores.table == []
        assert highscores.path.read_text() == "[]\n"

    def test_reset_then_load_gives_empty_table(
            self, highscores: Highscores) -> None:
        highscores.insert("Pac", 10)
        highscores.save()
        highscores.reset()
        highscores.load()
        assert highscores.table == []

    def test_reset_without_existing_file(self, highscores: Highscores) -> None:
        highscores.reset()
        assert highscores.path.read_text() == "[]\n"

    def test_reset_failure_keeps_table(self, highscores: Highscores) -> None:
        highscores.insert("Pac", 10)
        highscores.path.mkdir(parents=True)     # a folder where the file goes
        with pytest.raises(HighScoreError):
            highscores.reset()
        assert len(highscores.table) == 1
