# Built-in modules
from argparse import ArgumentError
import sys

from .backend import DevLog

# Local moodules
from .exceptions import PacManError
from .frontend import App
from .parsing import load_arguments, load_json, parse_game_config

ERROR = "------ERROR FOUND------"
RED = "\033[0;31m"
RESET = "\033[0m"


def main() -> None:
    """Run the program."""
    try:
        run_program()
    except (PacManError, ArgumentError) as e:
        message = f"{ERROR}\n{e}"
        if sys.stderr.isatty():
            message = f"{RED}{message}{RESET}"
        print(message, file=sys.stderr)


def run_program() -> None:
    """Build the GameConfig and run the app.

    When running as a frozen executable (e.g. PyInstaller), no CLI arguments
    are available, so the default configuration is used. Otherwise the config
    file path is read from the command line and loaded from JSON.
    """
    devlog = DevLog()

    if getattr(sys, "frozen", False):
        config = parse_game_config(None)
    else:
        args = load_arguments()
        config = parse_game_config(load_json(args.file, devlog), devlog)

    App(config, devlog).run()
