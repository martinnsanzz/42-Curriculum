# Built-in modules
from typing import Any, Iterator

# Installed modules
import pygame

# Local modules
from .paths import FontsPaths, HudPaths, SpritesPaths, TilemapPath
from ..exceptions import LoadAssetsError
from ..backend import Fruit

from ..constants import (
    FRUIT_SHEET_COLS,
    HUD_PX,
    SPRITE_PX,
    SPRITE_SRC_PX,
    TILE_PX,
    TILE_SRC_PX,
    TILEMAP_SHEET_COLS,
)


def _public_attrs(cls: type) -> Iterator[tuple[str, Any]]:
    """Yield (name, value) for each public, non-callable class attribute.

    Args:
        cls: Class whose attributes are listed, such as a paths class.

    Yields:
        ``(name, value)`` pairs, in definition order.
    """
    for key, value in vars(cls).items():
        if not key.startswith("__") and not callable(value):
            yield key, value


class AssetsLoader():
    """Load all files inside assets/ and converts them to pygame fonts
    or surface

    Attributes:
        tiles: List containing all 16 tiles within the tilemap as pygame
            surfaces, scaled to ``TILE_PX``.
        sprites: dict containing all sprites for the game as pygame Surfaces.
        hud_icons: dict containing the HUD icons as pygame Surfaces.
        fruit_sprites: Fruit sprites for the game, one per ``Fruit``.
        fruit_icons: Fruit icons for the HUD, one per ``Fruit``.
        fonts: dict containing all fonts for the game as pygame Font,
            keyed by ``(name, size)``.
        sounds: dict containing the sound effects as pygame Sound. Empty
            if there is no audio device.
    """

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self) -> None:
        """Declare the attributes and initialize them to nothing"""
        self.tiles: list[pygame.Surface] = []
        self.sprites: dict[str, list[pygame.Surface]] = {}
        self.hud_icons: dict[str, pygame.Surface] = {}
        self.fruit_sprites: dict[Fruit, pygame.Surface] = {}
        self.fruit_icons: dict[Fruit, pygame.Surface] = {}
        self.fonts: dict[tuple[str, int], pygame.font.Font] = {}

    @staticmethod
    def validate_assets() -> None:
        """Raise LoadAssetsError listing every missing asset.

        Raises:
            LoadAssetsError: If any font, sprite, tilemap, sound or HUD
                file is missing.
        """
        missing: list[str] = []
        for paths in (FontsPaths, SpritesPaths, TilemapPath, HudPaths):
            missing += paths.validate()
        if missing:
            raise LoadAssetsError(
                "Missing assets needed to run pac-man:\n - "
                + "\n - ".join(missing))

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def load(self) -> None:
        """Loads all assets independently. It modifies class attributes
        directly. Fonts are not loaded here, ``get_font`` creates them on
        first use.
        """
        self._load_tiles()
        self._load_sprites()
        self._load_hud_icons()
        self._load_fruits()

    def _load_tiles(self) -> None:
        """Cut the tilemap into 16 tiles, in reading order."""
        tilemap = pygame.image.load(TilemapPath.TILEMAP).convert_alpha()
        for v in range(16):
            tile = self._cut(tilemap, v, TILEMAP_SHEET_COLS, TILE_SRC_PX)
            self.tiles.append(self._scale(tile, TILE_PX))

    def _load_sprites(self) -> None:
        """Load the in-game sprites as lists of frames.

        Each sprite sheet is cut into ``SPRITE_SRC_PX`` squares, in reading
        order, and every frame is scaled to ``SPRITE_PX``. A sheet with a
        single cell gives a list with one frame. The fruit sheet is handled
        separately.
        """
        for key, path in _public_attrs(SpritesPaths):
            if key == "FRUITS":
                continue
            sheet = pygame.image.load(path).convert_alpha()
            cols = sheet.get_width() // SPRITE_SRC_PX
            rows = sheet.get_height() // SPRITE_SRC_PX
            self.sprites[key] = [
                self._scale(self._cut(sheet, i, cols, SPRITE_SRC_PX),
                            SPRITE_PX)
                for i in range(rows * cols)
            ]

    def _load_hud_icons(self) -> None:
        """Load one HUD icon per attribute of HudPaths."""
        for key, path in _public_attrs(HudPaths):
            icon = pygame.image.load(path).convert_alpha()
            self.hud_icons[key] = self._scale(icon, HUD_PX)

    def _load_fruits(self) -> None:
        """Cut the fruit sheet once, scaling each fruit for game and HUD."""
        sheet = pygame.image.load(SpritesPaths.FRUITS).convert_alpha()
        for fruit in Fruit:
            cell = self._cut(sheet, fruit.value,
                             FRUIT_SHEET_COLS, SPRITE_SRC_PX)
            self.fruit_sprites[fruit] = self._scale(cell, SPRITE_PX)
            self.fruit_icons[fruit] = self._scale(cell, HUD_PX)

    # ------------------------------------------------------------------
    # Access
    # ------------------------------------------------------------------
    def get_font(self, name: str, size: int) -> pygame.font.Font:
        """Return the font `name` at `size`, creating it on first use.

        Args:
            name: Attribute name of the font in ``FontsPaths``.
            size: Font size in pixels.

        Returns:
            The cached font for ``(name, size)``.
        """
        key = (name, size)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.Font(getattr(FontsPaths, name), size)
        return self.fonts[key]

    # ------------------------------------------------------------------
    # Image helpers
    # ------------------------------------------------------------------
    def _cut(self, sheet: pygame.Surface, index: int,
             cols: int, cell_px: int) -> pygame.Surface:
        """Return cell `index` of a sheet of `cell_px` squares.

        Args:
            sheet: Sprite sheet to cut from.
            index: Cell number, counted left to right, top to bottom.
            cols: Number of cells per row in the sheet.
            cell_px: Width and height of one cell in the sheet, in px.

        Returns:
            A subsurface of the sheet holding that cell.
        """
        rect = pygame.Rect((index % cols) * cell_px,
                           (index // cols) * cell_px,
                           cell_px, cell_px)
        return sheet.subsurface(rect)

    @staticmethod
    def _scale(surface: pygame.Surface, size: int | float) -> pygame.Surface:
        """Return `surface` scaled to `size` x `size` pixels.

        Args:
            surface: Image to scale.
            size: Target width and height in pixels.

        Returns:
            A new, scaled surface.
        """
        return pygame.transform.scale(surface, (size, size))
