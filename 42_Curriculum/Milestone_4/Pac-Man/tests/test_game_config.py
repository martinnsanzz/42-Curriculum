# Built-in modules
import re
from typing import Any

# Installed modules
import pytest
from pydantic import ValidationError

# Local modules
from src.validation import GameConfig

VALID_CONFIG: dict[str, Any] = {
    "highscore_file_name": "highscores.json",
    "lives": 3,
    "total_levels": 9,
    "total_pacgum": 42,
    "pacgum_points": 10,
    "super_pacgum_points": 50,
    "ghost_points": 200,
    "retro_shader": "on",
}


@pytest.fixture
def valid_config() -> dict[str, Any]:
    """Fresh copy per test, so mutating it never leaks."""
    return dict(VALID_CONFIG)


def assert_rejected(config: dict[str, Any], field: str,
                    msg: str | None = None) -> None:
    """Assert that ``config`` fails validation on ``field``.

    Checks the field through ``loc`` instead of matching it in the error
    text, so the test does not depend on how Pydantic formats its output.

    Args:
        config: Raw configuration to validate.
        field: Name of the field expected to be invalid.
        msg: Optional text expected in that field's error message.
    """
    with pytest.raises(ValidationError) as exc_info:
        GameConfig.model_validate(config)
    errors = exc_info.value.errors()
    assert [error["loc"] for error in errors] == [(field,)]
    if msg is not None:
        assert re.search(re.escape(msg), errors[0]["msg"])


class TestHighscorePath:
    """Validation of ``GameConfig.highscore_file_name``."""

    FIELD = "highscore_file_name"

    @pytest.mark.parametrize("path", [
        "highscores.json",
        "a.json",                    # 1-char stem
        "HIGH_score-1.json",
        "score.v2.json",             # dots in stem
        "a..json",
        "ünï.json",                  # unicode
        "x" * 200 + ".json",         # long name
    ])
    def test_valid(self, valid_config: dict[str, Any], path: str) -> None:
        cfg = GameConfig.model_validate({**valid_config, self.FIELD: path})
        assert cfg.highscore_file_name == path

    @pytest.mark.parametrize("path, msg", [
        # extension
        ("", "must end in '.json'"),
        ("score", "must end in '.json'"),
        ("score.jso", "must end in '.json'"),
        ("score.JSON", "must end in '.json'"),     # case-sensitive
        ("score.json.bak", "must end in '.json'"),
        ("score.json ", "must end in '.json'"),    # trailing space
        # empty stem
        (".json", "name is empty"),
        # space in the file name
        ("my score.json", "invalid space"),
        (" a.json", "invalid space"),
        ("a .json", "invalid space"),
        # absolute or '..'
        ("/a.json", "relative and cannot contain"),
        ("../a.json", "relative and cannot contain"),
        ("x/../a.json", "relative and cannot contain"),
        # directories are not allowed
        ("data/a.json", "must be a file name only"),
        ("other/a.json", "must be a file name only"),
        ("database/a.json", "must be a file name only"),
        ("a/b.json", "must be a file name only"),
    ])
    def test_rejected(self, valid_config: dict[str, Any],
                      path: str, msg: str) -> None:
        assert_rejected({**valid_config, self.FIELD: path}, self.FIELD, msg)

    @pytest.mark.parametrize("path", [123, None, ["a.json"], {}, 1.5])
    def test_not_a_string(self, valid_config: dict[str, Any],
                          path: object) -> None:
        assert_rejected({**valid_config, self.FIELD: path}, self.FIELD)


class TestConfigLoading:
    """Whole-config behavior: defaults, partial input, unknown keys."""

    def test_valid(self, valid_config: dict[str, Any]) -> None:
        cfg = GameConfig.model_validate(valid_config)
        assert cfg.model_dump() == {**VALID_CONFIG, "retro_shader": True}

    def test_empty_uses_defaults(self) -> None:
        cfg = GameConfig.model_validate({})
        assert cfg == GameConfig()
        assert cfg.lives == 3
        assert cfg.highscore_file_name == "highscores.json"

    def test_partial_keeps_other_defaults(self) -> None:
        cfg = GameConfig.model_validate({"lives": 5})
        assert cfg.lives == 5
        assert cfg.total_pacgum == 42

    def test_unknown_keys_ignored(self, valid_config: dict[str, Any]) -> None:
        cfg = GameConfig.model_validate({**valid_config, "foo": "bar"})
        assert "foo" not in cfg.model_dump()


class TestRetroShader:
    """Validation of ``GameConfig.retro_shader``."""

    @pytest.mark.parametrize("raw, expected", [("on", True), ("off", False)])
    def test_accepted(self, valid_config: dict[str, Any],
                      raw: str, expected: bool) -> None:
        cfg = GameConfig.model_validate({**valid_config, "retro_shader": raw})
        assert cfg.retro_shader is expected

    @pytest.mark.parametrize("value", ["yes", "ON", "", True, None, 1])
    def test_rejected(self, valid_config: dict[str, Any], value: Any) -> None:
        assert_rejected({**valid_config, "retro_shader": value},
                        "retro_shader", "Incorrect mode")


class TestLives:
    """Validation of ``GameConfig.lives``."""

    @pytest.mark.parametrize("value", [1, 10])
    def test_bounds_accepted(self, valid_config: dict[str, Any],
                             value: int) -> None:
        cfg = GameConfig.model_validate({**valid_config, "lives": value})
        assert cfg.lives == value

    @pytest.mark.parametrize("value", [0, -1, 101, "abc", 3.5])
    def test_rejected(self, valid_config: dict[str, Any], value: Any) -> None:
        assert_rejected({**valid_config, "lives": value}, "lives")
