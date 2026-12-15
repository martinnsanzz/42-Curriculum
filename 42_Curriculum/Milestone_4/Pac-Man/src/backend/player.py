# Local modules
from .level import Level
from .tilemap import TileMap
from .enums import Dir, PlayerState
from ..constants import TILE_PX


class Player():
    """Represent the player: its position, movement, turn buffer and death.

    Move along the tile grid, stop at walls, take buffered turns near tile
    centers and play a timed death before being reset.

    Attributes:
        pos_x: Horizontal position of the player in px relative to maze.
        pos_y: Vertical position of the player in px relative to maze.
        direction: Current movement direction, or ``Dir.NONE`` if
            the player has no direction set.
        buffer_direction: Next direction requested by the player, applied
            at the next tile center that allows it, or ``Dir.NONE``.
        view_direction: Direction the player is facing. Updated when the
            player turns and kept when it stops.
        speed: Movement speed of the player in tiles per second.
        state: Current ``PlayerState`` (idle, moving or dead).
        death_timer: Seconds elapsed since the death animation started.
        cells_reached: Cells, as ``(col, row)``, reached during the last
            update. Cleared at the start of each update.
        TURN_TOLERANCE_PX: How many px before a tile center a buffered
            turn may be taken.
        DEATH_DURATION: Length of the death animation, in seconds.
    """
    TURN_TOLERANCE_PX = 10   # How early before a center a turn may happen
    DEATH_DURATION = 1.0  # Seconds

    ZOOM_FACTOR = 1.5  # Extra speed for cheat code

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, start_pos: tuple[float, float],
                 speed: int = 5) -> None:
        """Initialize the player at a starting position.

        Start idle, with no direction and an empty turn buffer.

        Args:
            start_pos: Initial ``(x, y)`` position of the player in px.
            speed: Movement speed of the player in tiles per second.
                Defaults to 5.
        """
        self.pos_x = start_pos[0]
        self.pos_y = start_pos[1]

        self.speed = speed
        self.direction: Dir = Dir.NONE
        self.buffer_direction: Dir = Dir.NONE
        self.view_direction: Dir = self.direction

        self.state: PlayerState = PlayerState.IDLE
        self.death_timer = 0.0

        self.cells_reached: list[tuple[int, int]] = []

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float, level: Level, zoom: bool = False) -> None:
        """Move the player for a time step, stopping at walls and turning.

        Clear ``cells_reached``. If the player is dead
        (``PlayerState.DEAD``), only advance ``death_timer`` by ``dt`` and
        return. Otherwise, travel ``speed * dt`` tiles along the current
        direction in steps that never cross a tile center, setting the
        state to ``PlayerState.MOVING``.

        Before each step, stop at a wall if the player has reached the
        center of a tile with a wall ahead. Within ``TURN_TOLERANCE_PX`` of
        a tile center, and again on reaching it, take the buffered turn if
        its direction is free. The player does not move if it has no
        direction.

        Args:
            dt: Time elapsed since the previous update (assumed to be in
                seconds).
            level: Level used to look up walls.
            zoom: Boolean flag for active cheat code.
        """
        self.cells_reached.clear()

        if self.state == PlayerState.DEAD:
            self.death_timer += dt
            return
        speed = self.speed * self.ZOOM_FACTOR if zoom else self.speed
        remaining = speed * dt * TILE_PX

        while remaining > 0 and self.direction != Dir.NONE:
            if self._stop_at_wall(level):
                break

            self.state = PlayerState.MOVING
            distance, center = self._distance_to_next_center()

            if (distance <= self.TURN_TOLERANCE_PX
                    and self._try_turn(center, level)):
                continue

            step = min(remaining, distance)
            self.move(step)
            remaining -= step

            if step == distance:
                self.snap_pos_to_cell(center)
                self._try_turn(center, level)

    def move(self, distance: float) -> None:
        """Move the player in its current direction.

        Args:
            distance: Distance to move, in px. The player does not move
                if it has no direction.
        """
        match self.direction:
            case Dir.UP:
                self.pos_y -= distance
            case Dir.DOWN:
                self.pos_y += distance
            case Dir.LEFT:
                self.pos_x -= distance
            case Dir.RIGHT:
                self.pos_x += distance

    # ------------------------------------------------------------------
    # Turning
    # ------------------------------------------------------------------
    def _try_turn(self, center: tuple[float, float], level: Level) -> bool:
        """Turn into the buffered direction if the center's cell allows it.

        If there is a buffered direction and the cell at ``center`` has no
        wall that way, snap the player to the center (so an early turn does
        not leave it off-grid), make the buffered direction the current and
        facing direction, and clear the buffer. Otherwise, leave the player
        and the buffer unchanged.

        Args:
            center: The ``(x, y)`` center of the cell, in px, where the
                turn would happen.
            level: Level used to look up walls.

        Returns:
            True if the player turned, False otherwise.
        """
        if self.buffer_direction == Dir.NONE:
            return False

        col, row = TileMap.pixel_to_tile(center[0], center[1])

        if level.has_wall(col, row, self.buffer_direction):
            return False

        self.snap_pos_to_cell(center)
        self.direction = self.buffer_direction
        self.view_direction = self.direction
        self.buffer_direction = Dir.NONE
        return True

    # ------------------------------------------------------------------
    # Walls
    # ------------------------------------------------------------------
    def _stop_at_wall(self, level: Level) -> bool:
        """Stop the player at a tile center when a wall blocks its path.

        If the tile under the player has a wall in the player's current
        direction and the player has reached the center of that tile, snap
        the player to the tile center and set its direction to
        ``Dir.NONE``. Otherwise, leave the player unchanged.

        Args:
            level: Level used to look up walls.

        Returns:
            True if the player was stopped, False otherwise.
        """
        col, row = TileMap.pixel_to_tile(self.pos_x, self.pos_y)

        if not level.has_wall(col, row, self.direction):
            return False

        center = TileMap.tile_center(col, row)

        if self.has_reached(center):
            self.snap_pos_to_cell(center)
            self._reset_movement()
            return True
        return False

    def has_reached(self, point: tuple[float, float]) -> bool:
        """Check whether the player has reached or passed a point.

        The check is made along the player's direction of travel only.

        Args:
            point: The ``(x, y)`` position to test, in px.

        Returns:
            True if the player is at or beyond ``point`` along its
            direction, False otherwise or if it has no direction.
        """
        x, y = point

        match self.direction:
            case Dir.UP:
                return self.pos_y <= y
            case Dir.DOWN:
                return self.pos_y >= y
            case Dir.LEFT:
                return self.pos_x <= x
            case Dir.RIGHT:
                return self.pos_x >= x
            case _:
                return False

    # ------------------------------------------------------------------
    # Position helpers
    # ------------------------------------------------------------------
    def _distance_to_next_center(
            self) -> tuple[float, tuple[float, float]]:
        """Find the next tile center ahead of the player.

        If the player has not yet reached the center of its current tile
        along its direction, that center is the next one. If it is exactly
        on the center or past it, the next one is the center of the
        adjacent tile in the direction of travel. The distance is
        therefore greater than zero and at most ``TILE_PX``.

        Returns:
            A tuple of the distance to the next center along the direction
            of travel, and the ``(x, y)`` position of that center. If the
            player has no direction, return ``(0.0, (x, y))`` with the
            player's own position.
        """
        x, y = self.pos_x, self.pos_y
        col, row = TileMap.pixel_to_tile(x, y)
        cx, cy = TileMap.tile_center(col, row)

        match self.direction:
            case Dir.UP:
                ty = cy if y > cy else cy - TILE_PX
                return y - ty, (cx, ty)
            case Dir.DOWN:
                ty = cy if y < cy else cy + TILE_PX
                return ty - y, (cx, ty)
            case Dir.LEFT:
                tx = cx if x > cx else cx - TILE_PX
                return x - tx, (tx, cy)
            case Dir.RIGHT:
                tx = cx if x < cx else cx + TILE_PX
                return tx - x, (tx, cy)
            case _:
                return 0.0, (x, y)

    def snap_pos_to_cell(self, center_pos: tuple[float, float]) -> None:
        """Snap the player to the center of a cell and record that cell.

        Set the player position to ``center_pos`` and append the matching
        tile to ``cells_reached``. The tile is skipped if it equals the last
        one recorded, so consecutive snaps onto the same cell count once.

        Args:
            center_pos (tuple[float, float]): The ``(x, y)`` center of the
                cell, in pixels.
        """
        self.pos_x = center_pos[0]
        self.pos_y = center_pos[1]

        cell = TileMap.pixel_to_tile(self.pos_x, self.pos_y)
        if not self.cells_reached or self.cells_reached[-1] != cell:
            self.cells_reached.append(cell)

    def respawn(self, spawnpoint: tuple[int, int]) -> None:
        """Place the player at the center of a spawn cell.

        Convert the cell to px, then reset the player's movement (no
        direction, empty buffer, ``PlayerState.IDLE``).

        Args:
            spawnpoint: The ``(col, row)`` position of the cell.
        """
        self.pos_x = (spawnpoint[0] + 0.5) * TILE_PX
        self.pos_y = (spawnpoint[1] + 0.5) * TILE_PX
        self._reset_movement()

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------
    def die(self) -> None:
        """Start the death animation. Call this on ghost collision.

        Set the state to ``PlayerState.DEAD`` and restart ``death_timer``.
        Do nothing if the player is already dead.
        """
        if self.state != PlayerState.DEAD:
            self.state = PlayerState.DEAD
            self.death_timer = 0.0

    def finish_dead(self) -> bool:
        """Finish the player's death once its animation is over.

        If the player is dead and ``death_timer`` has reached
        ``DEATH_DURATION``, clear all directions and set the state to
        ``PlayerState.IDLE``. Otherwise, leave the player unchanged.

        Returns:
            True if the death was finished and the player was reset,
            otherwise False.
        """
        is_dead = self.state is PlayerState.DEAD
        animation_finished = self.death_timer >= self.DEATH_DURATION

        if not (is_dead and animation_finished):
            return False

        self.direction = Dir.NONE
        self.buffer_direction = Dir.NONE
        self.view_direction = Dir.NONE
        self.state = PlayerState.IDLE
        return True

    def _reset_movement(self) -> None:
        """Stop the player and clear its buffered direction.

        Set the direction and the buffer to ``Dir.NONE`` and the
        state to ``PlayerState.IDLE``. The facing direction is kept.
        """
        self.direction = Dir.NONE
        self.buffer_direction = Dir.NONE
        self.state = PlayerState.IDLE
