# Built-in modules
from enum import Enum, IntEnum, auto

# Local modules
from ..constants import MAZE_COLS, MAZE_ROWS

LAST_COL = MAZE_COLS - 1
LAST_ROW = MAZE_ROWS - 1


class Dir(Enum):
    """Enumerate the directions in which the player can move.

    Attributes:
        UP: Towards the top of the maze.
        DOWN: Towards the bottom of the maze.
        LEFT: Towards the left of the maze.
        RIGHT: Towards the right of the maze.
        NONE: No direction; the player is standing still.
    """
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    NONE = auto()


class PlayerState(Enum):
    MOVING = auto()
    DEAD = auto()
    IDLE = auto()


class GhostStyle(Enum):
    """How a ghost picks the cell it chases at each intersection."""
    HUNTER = auto()
    AMBUSHER = auto()
    WANDERER = auto()
    SHY = auto()


class GhostState(Enum):
    """What a ghost is doing: hunting the player, fleeing from it
    or running home as eyes.
    """
    CHASING = auto()
    FRIGHTENED = auto()
    EATEN = auto()


class LogKind(Enum):
    """Category of a log entry, used by the UI to pick its color.

    Attributes:
    INFO: General information about the game.
    WARNING: Something went wrong or an input was not understood.
    CHEAT: Feedback from a successfully applied cheat code.
    MESSAGE: Plain text typed by the user.
    """
    INFO = auto()
    WARNING = auto()
    CHEAT = auto()
    MESSAGE = auto()


class Cheat(Enum):
    """Cheats that can be activated by typing their code.

    Each member's value is the code the player must type, after a
    leading ``/``. Cheats in ``CheatCodes.ONE_SHOTS`` take effect once,
    all the others are toggles.
    """
    # Toggles: stay on until typed again or cleared with NOCHEATS
    IMMORTAL = "IMMORTAL"
    ZOOMZOOM = "ZOOMZOOM"
    FREEZEUP = "FREEZEUP"
    PACMINER = "PACMINER"

    # One-shots: applied once when typed
    SKIPZONE = "SKIPZONE"
    MORELIFE = "MORELIFE"
    SUPERPAC = "SUPERPAC"
    NOCHEATS = "NOCHEATS"


class Fruit(IntEnum):
    """Enumerate the bonus items and their sprite indices."""
    CHERRY = 0
    STRAWBERRY = 1
    ORANGE = 2
    APPLE = 3
    MELON = 4
    SHIP = 5
    BELL = 6
    KEY = 7


class FruitState(Enum):
    WAITING = auto()
    ACTIVE = auto()
    DONE = auto()


class CellRole(Enum):
    """Fixed cells of the maze layout, each as a ``(col, row)`` tuple."""
    PLAYER_SPAWN = (MAZE_COLS // 2, MAZE_ROWS // 2)

    BLINKY_SPAWN = (1, 0)
    PINKY_SPAWN = (LAST_COL - 1, 0)
    INKY_SPAWN = (1, LAST_ROW)
    CLYDE_SPAWN = (LAST_COL, LAST_ROW - 1)

    SUPER_GUM_TOP_LEFT = (0, 0)
    SUPER_GUM_TOP_RIGHT = (LAST_COL, 0)
    SUPER_GUM_BOTTOM_LEFT = (0, LAST_ROW)
    SUPER_GUM_BOTTOM_RIGHT = (LAST_COL, LAST_ROW)

    FRUIT_SPAWN = (MAZE_COLS // 2, MAZE_ROWS // 2 + 2)

    @classmethod
    def super_gums(cls) -> list[tuple[int, int]]:
        """Return the cells of the four super pacgums, one per corner."""
        return [role.value for role in cls
                if role.name.startswith("SUPER_GUM_")]

    @classmethod
    def ghost_spawns(cls) -> list[tuple[int, int]]:
        """Return the spawn cells of the four ghosts, in a fixed order."""
        return [cls.BLINKY_SPAWN.value, cls.PINKY_SPAWN.value,
                cls.INKY_SPAWN.value, cls.CLYDE_SPAWN.value]


class CollectibleType(Enum):
    """Types of object the player can eat"""
    PACGUM = auto()
    SUPER_PACGUM = auto()
    FRUIT = auto()
    NONE = auto()
