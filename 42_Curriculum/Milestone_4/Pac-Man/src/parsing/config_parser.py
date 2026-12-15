# Built-in modules
from typing import Any

# Installed modules
from pydantic import ValidationError

# Local modules
from ..backend import DevLog, LogKind
from ..validation import GameConfig


def parse_game_config(config: dict[str, Any] | None,
                      dev_log: DevLog | None = None) -> GameConfig:
    """Validate a raw configuration dictionary as a ``GameConfig``.

    Each key is checked on its own first, so every invalid value is
    reported, not only the first one. Unknown keys are ignored and missing
    keys take their default value. This function never raises: invalid
    input always falls back to defaults.

    Args:
        config: Raw configuration data, as returned by ``load_json``.
        dev_log: Log that receives one warning per invalid value and a note
            when defaults are loaded.

    Returns:
        The validated configuration, or a default ``GameConfig`` if
        ``config`` is empty, ``dev_log`` is missing or any value is invalid.
    """
    if not config or not dev_log:
        return GameConfig()

    errors = log_errors(config)

    if errors and dev_log:
        for error in errors:
            dev_log.add(error, LogKind.WARNING)
        dev_log.add("\nLoading default config values\n", LogKind.INFO)
        return GameConfig()

    return GameConfig.model_validate(config, extra="ignore")


def log_errors(config: dict[str, Any]) -> list[str] | None:
    """Validate each config key separately and collect the error messages.

    Validating key by key means one bad value doesn't hide the others.

    Args:
        config: Raw configuration data, as returned by ``load_json``.

    Returns:
        One readable message per invalid key, naming the key and the reason.
        Empty if every value is valid.
    """
    errors: list[str] = []

    for key, value in config.items():
        try:
            GameConfig.model_validate({key: value}, extra="ignore")
        except ValidationError as e:
            var = e.errors()[0]["loc"][0]
            msg = e.errors()[0]["msg"].removeprefix("Value error, ")

            real_msg = (f"Invalid value on '{var}':\n"
                        f"    {msg}")
            errors.append(real_msg)
    return errors
