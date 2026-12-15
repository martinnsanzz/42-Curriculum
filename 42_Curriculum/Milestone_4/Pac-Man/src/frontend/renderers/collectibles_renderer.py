# Built-in modules
import time

# Installed modules
import pygame

from ...backend import Collectibles, FruitState, TileMap
from ...constants import MAZE_HEIGHT_PX, MAZE_WIDTH_PX

# Local modules
from ..assets import AssetsLoader


class CollectiblesRenderer():
    """Draw the collectibles of a level on top of the maze.

    Attributes:
        assets: Loader providing the collectible sprites.
    """
    ANIMATION_FPS = 10
    PACGUM_COLOR = (233, 235, 204)
    SUPER_GUM_PAD = 10
    PAC_GUM_PAD = 15
    FRUIT_PAD = 8

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader) -> None:
        """Store the assets used to draw the collectibles.

        Args:
            assets: Loader providing the collectible sprites.
        """
        self.assets = assets
        self.super_gum_sprite = self.assets.sprites["SUPER_GUM"]
        self.last_index = 0

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def display_collectibles(self, surface: pygame.Surface,
                             collectibles: Collectibles,
                             level: int) -> None:
        """Draw every collectible that is still on the board.

        Args:
            surface: Surface to draw on.
            collectibles: Collectibles of the current level.
        """
        self._display_pacgums(surface, collectibles.pacgum)
        self._display_supergums(surface, collectibles.super_gums)

        if collectibles.fruit_state == FruitState.ACTIVE:
            self._display_fruit(surface, collectibles, level)

    def _display_pacgums(self, surface: pygame.Surface,
                         pacgums: set[tuple[int, int]]) -> None:
        """Render all active pacgums onto the given surface.

        Args:
            surface: Surface to draw on.
            pacgums: ``(col, row)`` cells that still have a pacgum.
        """
        origin_x, origin_y = self._maze_origin(surface)
        sprite = self.assets.sprites["PAC_GUM"][0]
        scaled_sprite = pygame.transform.scale_by(sprite, 0.5)

        for col, row in pacgums:
            tile_x, tile_y = TileMap.tile_to_pixel(col, row)
            screen_x = origin_x + tile_x + self.PAC_GUM_PAD
            screen_y = origin_y + tile_y + self.PAC_GUM_PAD
            surface.blit(scaled_sprite, (screen_x, screen_y))

    def _display_supergums(self, surface: pygame.Surface,
                           super_gums: set[tuple[int, int]]) -> None:
        """Draw the current animation frame on every super pacgum cell.

        Args:
            surface: Surface to draw on.
            super_gums: ``(col, row)`` cells that still have a super pacgum.
        """
        origin_x, origin_y = self._maze_origin(surface)
        frame = self._current_frame()

        for col, row in super_gums:
            tile_x, tile_y = TileMap.tile_to_pixel(col, row)
            screen_x = origin_x + tile_x + self.SUPER_GUM_PAD
            screen_y = origin_y + tile_y + self.SUPER_GUM_PAD
            surface.blit(frame, (screen_x, screen_y))

    def _display_fruit(self, surface: pygame.Surface,
                       collectibles: Collectibles,
                       level: int) -> None:
        origin_x, origin_y = self._maze_origin(surface)
        col, row = collectibles.fruit_cell
        tile_x, tile_y = TileMap.tile_to_pixel(col, row)
        fruit, _ = collectibles.fruit_for_level(level)
        sprite = self.assets.fruit_sprites[fruit]

        screen_x = origin_x + tile_x + self.FRUIT_PAD
        screen_y = origin_y + tile_y + self.FRUIT_PAD

        surface.blit(sprite, (screen_x, screen_y))

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _maze_origin(self, surface: pygame.Surface) -> tuple[int, int]:
        """Top-left of the maze when centered on the surface.

        Args:
            surface: Surface the maze is drawn on.

        Returns:
            The ``(x, y)`` pixel of the maze's top-left corner on the
            surface.
        """
        return ((surface.get_width() - MAZE_WIDTH_PX) // 2,
                (surface.get_height() - MAZE_HEIGHT_PX) // 2)

    # ------------------------------------------------------------------
    # Frame selection
    # ------------------------------------------------------------------
    def _current_frame(self) -> pygame.Surface:
        """Return the frame to draw for the player's current state.

        Each state picks its frame differently:

        - MOVING: follows the clock at ``ANIMATION_FPS`` and loops.
        - IDLE: keeps the last frame shown, so the player freezes in place.
        - DEAD: plays once from the first to the last frame, spread over
            ``Player.DEATH_DURATION`` seconds according to
            ``player.death_timer``. It also resets ``last_index`` so the
            player starts from the first frame after respawning.

        Frames are oriented with `player.view_direction`

        Args:
            player: Player whose state, directions and death timer decide
                the frame.

        Returns:
            The frame, already flipped or rotated to face the player's
            direction.
        """
        frames = self.assets.sprites["SUPER_GUM"]

        last_frame = frames[self.last_index % len(frames)]

        ticks = int(time.monotonic() * 1000)
        self.last_index = ticks * self.ANIMATION_FPS // 1000 % len(frames)
        return last_frame
