# Built-in modules
import time

# Installed modules
import pygame

from ...backend import Dir, Player, PlayerState
from ...constants import MAZE_HEIGHT_PX, MAZE_WIDTH_PX

# Local modules
from ..assets import AssetsLoader


class PlayerRenderer():
    """Draw the player with its animation, centered on the maze.

    Attributes:
        assets: Loader providing the player sprites.
        last_index: Index of the last moving frame shown, kept so the
            player freezes on it while idle.
        frames: Animation frames of each ``PlayerState``.
    """
    ANIMATION_FPS = 10        # frames per second of the moving animation

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader) -> None:
        """Store the assets and the frames of each player state.

        Args:
            assets: Loader providing the player sprites.
        """
        self.assets = assets
        self.last_index = 0
        self.frames = {
            PlayerState.MOVING: assets.sprites["PAC_MAN_MOVING"],
            PlayerState.IDLE: assets.sprites["PAC_MAN_MOVING"],
            PlayerState.DEAD: assets.sprites["PAC_MAN_DEAD"],
        }

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def display_player(self, surface: pygame.Surface,
                       player: Player) -> None:
        """Draw the player's current frame at its position in the maze.

        Args:
            surface: Surface to draw on.
            player: Player to draw.
        """
        origin_x, origin_y = self._maze_origin(surface)
        center = (origin_x + player.pos_x, origin_y + player.pos_y)

        sprite = self._current_frame(player)
        surface.blit(sprite, sprite.get_rect(center=center))

    # ------------------------------------------------------------------
    # Frame selection
    # ------------------------------------------------------------------
    def _current_frame(self, player: Player) -> pygame.Surface:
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
        frames = self.frames[player.state]

        if player.state == PlayerState.DEAD:
            progress = player.death_timer / player.DEATH_DURATION
            index = min(int(progress * len(frames)), len(frames) - 1)
            self.last_index = 0
            return self._flip_sprite(frames[index], player.view_direction)
        elif player.state == PlayerState.IDLE:
            last_frame = frames[self.last_index % len(frames)]
            sprite = self._flip_sprite(last_frame, player.view_direction)
            return sprite

        ticks = int(time.monotonic() * 1000)
        self.last_index = ticks * self.ANIMATION_FPS // 1000 % len(frames)
        return self._flip_sprite(frames[self.last_index],
                                 player.view_direction)

    # ------------------------------------------------------------------
    # Sprite orientation
    # ------------------------------------------------------------------
    def _flip_sprite(self, sprite: pygame.Surface,
                     dir: Dir) -> pygame.Surface:
        """Orient a sprite so it faces the given direction.

        The source sprites are assumed to face right. UP and DOWN rotate
        the sprite by 90 and -90 degrees, LEFT mirrors it horizontally,
        and RIGHT leaves it as it is. Any other direction (e.g. ``NONE``)
        returns the sprite unchanged.

        Args:
            sprite: Frame to orient, facing right.
            dir: Direction the player should face.

        Returns:
            A new surface with the transform applied, or the original
            sprite if no transform is needed.
        """
        match dir:
            case Dir.UP:
                return pygame.transform.rotate(sprite, 90)
            case Dir.DOWN:
                return pygame.transform.rotate(sprite, -90)
            case Dir.LEFT:
                return pygame.transform.flip(sprite, True, False)
            case Dir.RIGHT:
                return pygame.transform.flip(sprite, False, False)
            case _:
                return sprite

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
