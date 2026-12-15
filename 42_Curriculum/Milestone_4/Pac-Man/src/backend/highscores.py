# Built-in modules
import sys
import os
import json
from pathlib import Path

# Installed modules
from pydantic import ValidationError

# Local modules
from ..exceptions import HighScoreError
from ..validation import HighscoreEntry

MAX_ENTRIES = 10
DEFAULT_ERROR = "Creating a new highscore file"


def highscore_path(relative: Path) -> Path:
    """Resolve where a highscore file should be read from and written to.

    When running from source, the path is inside the project's ``data``
    folder, located from this file and not from the current working
    directory, so it does not matter where the game is launched from. When
    running as a PyInstaller build, the path points into the per-user
    application data directory of the current OS, so scores survive between
    launches.

    The folder that will contain the file is created if it does not exist.

    Args:
        relative: Path of the file inside the highscore storage location,
            for example ``Path("highscores.json")``.

    Returns:
        The full path to use for the file. Running from source, this is
        ``<project root>/data/<relative>``. In a frozen build it is
        ``<base>/Pac-Man/<relative>``, where ``<base>`` is:

        - macOS: ``~/Library/Application Support``
        - Windows: ``%LOCALAPPDATA%`` (falls back to ``~/AppData/Local``)
        - Linux and other Unix-like systems: ``$XDG_DATA_HOME``
          (falls back to ``~/.local/share``)

    Raises:
        OSError: If the folder cannot be created, for example because of
            missing permissions.
    """
    if not getattr(sys, "frozen", False):
        project_root = Path(__file__).resolve().parents[2]
        path = project_root / "data" / relative
    else:
        app_name = "Pac-Man"

        if sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support"
        elif sys.platform == "win32":
            base = Path(
                os.environ.get("LOCALAPPDATA", Path.home() /
                               "AppData" / "Local")
            )
        else:  # Linux and other Unix-like systems
            base = Path(
                os.environ.get("XDG_DATA_HOME", Path.home() /
                               ".local" / "share")
            )

        path = base / app_name / relative

    path.parent.mkdir(parents=True, exist_ok=True)
    return path


class Highscores:
    """Top-10 highscore table stored in a JSON file.

    Attributes:
        table: Entries sorted from highest to lowest score
            at most MAX_ENTRIES long.
        path: Location of the highscore JSON file.
    """

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, path: Path) -> None:
        """Create an empty table bound to a file.

        The file is not read here; call ``load`` to fill the table.

        Args:
            path: Location of the highscore JSON file.
        """
        self.table: list[HighscoreEntry] = []
        self.path: Path = highscore_path(path)

    # ------------------------------------------------------------------
    # File handling
    # ------------------------------------------------------------------
    def load(self) -> None:
        """Load the table from the highscores file.

        On success the table holds the file's entries, sorted and trimmed.
        On any failure the table is left empty and HighScoreError is
        raised.

        Raises:
            HighScoreError: If the file is missing or unreadable, is not
                valid JSON, has the wrong structure, or contains entries
                that fail validation.
        """
        try:
            raw = json.loads(self.path.read_text())
            entries = [HighscoreEntry.model_validate(item) for item in raw]
        except OSError:
            raise HighScoreError(f"Error loading '{self.path.name}'."
                                 f" {DEFAULT_ERROR}")
        except ValidationError as e:
            msgs = [
                f"{'.'.join(map(str, err['loc'])) or 'config'}: "
                f"{err['msg'].removeprefix('Value error, ')}"
                for err in e.errors()
            ]
            details = "\n".join(f"- {msg}" for msg in msgs)
            raise HighScoreError(f"Could not load '{self.path.name}':\n"
                                 f"{details}.\n{DEFAULT_ERROR}") from e
        except (ValueError, TypeError) as e:
            raise HighScoreError(f"Incorrect 'json' format on "
                                 f"'{self.path.name}':\n"
                                 f" -{e}.\n{DEFAULT_ERROR}") from e
        finally:
            self.table = []
        self.table = entries
        self._sort_and_trim()

    def save(self) -> None:
        """Write the current table to the file as JSON, one entry per line.

        Creates the parent directories if they don't exist.

        Raises:
            HighScoreError: If the file can't be written.
        """
        lines = [json.dumps(entry.model_dump()) for entry in self.table]
        body = ",\n".join(f"    {line}" for line in lines)
        text = f"[\n{body}\n]\n" if lines else "[]\n"

        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(text)
        except OSError as e:
            raise HighScoreError(
                f"Could not save highscores to '{self.path}': {e}."
            ) from e

    # ------------------------------------------------------------------
    # Table changes
    # ------------------------------------------------------------------
    def insert(self, name: str, score: int) -> bool:
        """Add a score to the table if it makes the top MAX_ENTRIES.

        Args:
            name: Player name, validated by HighscoreEntry.
            score: Points scored, a non-negative integer.

        Returns:
            True if the entry was added, False otherwise.
        """
        try:
            entry = HighscoreEntry(name=name, score=score)
        except ValidationError:
            return False
        if not self.is_highscore(score):
            return False
        self.table.append(entry)
        self._sort_and_trim()
        return True

    def reset(self) -> None:
        """Remove every entry and overwrite the highscore file with
        an empty table.

        If the file can't be written, the table keeps its previous entries,
        so the table in memory always matches what is on disk.

        Raises:
            HighScoreError: If the file can't be written.
        """
        previous = self.table
        self.table = []
        try:
            self.save()
        except HighScoreError:
            self.table = previous
            raise

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    def get_high_score(self) -> int:
        """Return the highest score in the table.

        Returns:
            The highest ``score`` among all entries, or 0 if the table is
            empty.
        """
        return max((entry.score for entry in self.table), default=0)

    def is_highscore(self, score: int) -> bool:
        """Check whether a score would make it into the table.

        Args:
            score: Points scored in the finished game.

        Returns:
            True if the table isn't full or the score beats the lowest entry.
            False if the score is 0 or less or the score doesn't beat the
            lowest entry.
        """
        if score <= 0:
            return False
        elif len(self.table) < MAX_ENTRIES:
            return True
        return score > self.table[-1].score

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _sort_and_trim(self) -> None:
        """Keep the table sorted high to low and at most MAX_ENTRIES long."""
        self.table.sort(key=lambda entry: entry.score, reverse=True)
        del self.table[MAX_ENTRIES:]
