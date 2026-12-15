# Built-in modules
from pathlib import Path
import sys


class PathsBase():
    """Base class for groups of asset path constants.

    Subclasses declare ``pathlib.Path`` class attributes. Call
    ``validate()`` on a subclass to check that those files exist on disk.
    """

    ROOT = Path(getattr(sys, "_MEIPASS", Path.cwd()))
    ASSETS = ROOT / "assets"
    FONTS = ASSETS / "fonts"
    HUD = ASSETS / "hud"

    @classmethod
    def validate(cls) -> list[str]:
        """Return a description of each missing path declared on the class.

        Inspect only the ``Path`` attributes defined directly on ``cls`;`
        attributes inherited from a parent class are not checked.

        Returns:
            A list of ``"NAME: relative/path"`` strings, one per path that does
            not exist, with the path relative to ``ROOT`` in POSIX form. The
            list is empty when every path exists.
        """
        return [f"{name}: {value.relative_to(cls.ROOT).as_posix()}"
                for name, value in vars(cls).items()
                if isinstance(value, Path) and not value.exists()]


class FontsPaths(PathsBase):
    """Paths to the font files used by the game.

    Attributes:
        DIGITAL808: Path to the Digital808 ``.TTF`` font.
        CAIROPIXEL: Path to the CairoPixel ``.ttf`` font.
        SNOWBELL: Path to the SnowBell ``.ttf`` font.
    """
    DIGITAL808 = (PathsBase.FONTS / "digital808" / "Digital808") \
        .with_suffix(".TTF")
    CAIROPIXEL = (PathsBase.FONTS / "cairopixel" / "Cairopixel") \
        .with_suffix(".ttf")
    SNOWBELL = (PathsBase.FONTS / "snowbell" / "Snowbell-Wp4g9") \
        .with_suffix(".ttf")


class TilemapPath(PathsBase):
    """Path to the tilemap image.

    Attributes:
        TILEMAP: Path to the tilemap ``.png`` file.
    """
    TILEMAP = (PathsBase.ASSETS / "tilemap" / "tilemap").with_suffix(".png")


class HudPaths(PathsBase):
    """Paths to HUD files.

    Attributes:
        LIVE: Path to hud live symbol ``.png`` file.
    """

    LIVE = (PathsBase.HUD / "live").with_suffix(".png")


class SpritesPaths(PathsBase):
    """Paths to sprite files.

    Attributes:
        PAC_MAN_MOVING: Path to the Pac-Man moving spritesheet ``.png``
            file.
        PAC_MAN_DEAD: Path to the Pac-Man dying spritesheet ``.png`` file.
        FRUITS: Path to the fruits spritesheet ``.png`` file.
        PAC_GUM: Path to the super_gum spritesheet ``.png`` file.
        SUPER_GUM: Path to the super_gum spritesheet ``.png`` file.
        BLINKY: Path to the Blinky ghost spritesheet ``.png`` file.
        CLYDE: Path to the Clyde ghost spritesheet ``.png`` file.
        INKY: Path to the Inky ghost spritesheet ``.png`` file.
        PINKY: Path to the Pinky ghost spritesheet ``.png`` file.
        GHOST_SCARED: Path to the scared ghost spritesheet ``.png`` file.
        GHOST_EATEN: Path to the eaten ghost spritesheet ``.png`` file.
    """
    PAC_MAN_MOVING = (PathsBase.ASSETS / "player" /
                      "PacMan-Moving-SpriteSheet").with_suffix(".png")
    PAC_MAN_DEAD = (PathsBase.ASSETS / "player" /
                    "PacMan-Dead-SpriteSheet").with_suffix(".png")
    FRUITS = (PathsBase.ASSETS / "collectibles" /
              "Fruits-SpriteSheet").with_suffix(".png")
    PAC_GUM = (PathsBase.ASSETS / "collectibles" / "Pac-Gum") \
        .with_suffix(".png")
    SUPER_GUM = (PathsBase.ASSETS / "collectibles" /
                 "Super-Gum-SpriteSheet").with_suffix(".png")
    BLINKY = (PathsBase.ASSETS / "ghost" / "Blinky-SpriteSheet") \
        .with_suffix(".png")
    CLYDE = (PathsBase.ASSETS / "ghost" / "Clyde-SpriteSheet") \
        .with_suffix(".png")
    INKY = (PathsBase.ASSETS / "ghost" / "Inky-SpriteSheet") \
        .with_suffix(".png")
    PINKY = (PathsBase.ASSETS / "ghost" / "Pinky-SpriteSheet") \
        .with_suffix(".png")
    GHOST_SCARED = (PathsBase.ASSETS / "ghost" /
                    "Ghost-Scared-SpriteSheet") \
        .with_suffix(".png")
    GHOST_EATEN = (PathsBase.ASSETS / "ghost" /
                   "Ghost-Eaten-SpriteSheet") \
        .with_suffix(".png")
