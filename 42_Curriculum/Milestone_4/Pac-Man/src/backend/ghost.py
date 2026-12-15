# Built-in modules
from collections import deque
import random

# Local modules
from ..constants import MAZE_COLS, MAZE_ROWS, TILE_PX, FRIGHTENED_TABLE
from .enums import Dir, GhostState, GhostStyle
from .level import Level
from .tilemap import TileMap


class Ghost:
    """A ghost that roams the maze on its own.

    Moves from tile center to tile center. At each center it picks a new
    direction, so it never stops and never walks into a wall.

    Attributes:
        home: Corner cell ``(col, row)`` where the ghost spawns.
        style: Style from GhostStyle to decide how the ghost will approach
            the player.
        rng: Random generator for direction choices, injected so
            tests are repeatable.
        speed: Movement speed in tiles per second.
        direction: Current movement direction.
        pos_x: Horizontal position in px, relative to the maze.
        pos_y: Vertical position in px, relative to the maze.
        target: Center ``(x, y)`` in px of the cell the ghost walks to.
        state: State of the ghost as GhostState.
        frightened_timer: Time left as frightened mode for the ghost to flee.
    """
    DEFAULT_SPEED = 3.75
    HIT_RADIUS = TILE_PX // 2
    EATEN_SPEED = 6

    UNREACHABLE = MAZE_COLS * MAZE_ROWS
    OPPOSITES = {Dir.UP: Dir.DOWN,
                 Dir.DOWN: Dir.UP,
                 Dir.LEFT: Dir.RIGHT,
                 Dir.RIGHT: Dir.LEFT}
    OFFSETS: dict[Dir, tuple[int, int]] = {
            Dir.UP: (0, -1),
            Dir.DOWN: (0, 1),
            Dir.LEFT: (-1, 0),
            Dir.RIGHT: (1, 0)}
    AMBUSH_DISTANCE = 4
    SHY_DISTANCE = 4
    FLEE_RANGE = 6

    def __init__(self, home: tuple[int, int], rng: random.Random,
                 style: GhostStyle = GhostStyle.HUNTER,
                 speed: float = DEFAULT_SPEED) -> None:
        """Initialize the ghost at a starting position."""
        self.home = home
        self.style = style
        self.rng = rng
        self.speed = speed
        self.direction = Dir.NONE
        x, y = TileMap.tile_center(*home)
        self.pos_x: float = x
        self.pos_y: float = y
        self.target: tuple[float, float] = (self.pos_x, self.pos_y)

        self.state = GhostState.CHASING
        self.frightened_timer = 0.0

    def _pick_next_target(self, level: Level,
                          chase_cell: tuple[int, int]) -> None:
        """Choose a direction at the current center and aim at the next one.

        If no direction is open, the ghost keeps its current target and
        stays still.

        Args:
            level: Level used to look up walls.
        """
        col, row = TileMap.pixel_to_tile(self.pos_x, self.pos_y)
        if self.state is GhostState.EATEN and (col, row) == self.home:
            self.state = GhostState.CHASING
        self.direction = self.choose_direction(level, col, row, chase_cell)
        if self.direction is Dir.NONE:
            return
        dc, dr = self.OFFSETS[self.direction]
        self.target = TileMap.tile_center(col + dc, row + dr)

    def _move(self, distance: float) -> None:
        """Move the ghost along its current direction.

        Args:
            distance: Distance to move, in px.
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

    @staticmethod
    def _distance_squared(from_cell: tuple[int, int],
                          to_cell: tuple[int, int]) -> int:
        """Return the squared straight-line distance between two cells.

        The square root is skipped because the result is only used to compare
        distances and squaring keeps their order.

        Args:
            from_cell: Starting cell as ``(col, row)``.
            to_cell: Destination cell as ``(col, row)``.

        Returns:
            The squared distance between the two cells.
        """
        col_gap = to_cell[0] - from_cell[0]
        row_gap = to_cell[1] - from_cell[1]
        return col_gap * col_gap + row_gap * row_gap

    @staticmethod
    def frightened_settings(level: int) -> tuple[float, int]:
        """Return how long ghosts stay frightened on ``level`` and how often
        they flash.

        Levels past the end of ``FRIGHTENED_TABLE`` use its last entry.

        Args:
            level: Current level, starting at 1.

        Returns:
            A tuple ``(seconds, flashes)``. ``0`` seconds means ghosts are
            not frightened at all on that level.
        """
        index = min(level, len(FRIGHTENED_TABLE)) - 1
        return FRIGHTENED_TABLE[index]

    def _maze_distances(self,
                        level: Level,
                        start: tuple[int, int]) -> dict[tuple[int, int], int]:
        """Return how many steps each reachable cell is from ``start``.

        BFS through the open sides of the cells, so a distance is the length
        of the shortest path in the maze.

        Args:
            level: Level used to look up walls.
            start: Cell the distances are measured from, as ``(col, row)``.

        Returns:
            A dict from each reachable cell to its number of steps from
            ``start``. Cells that cannot be reached are not in it.
        """
        distances = {start: 0}
        queue = deque([start])
        while queue:
            cell = queue.popleft()
            for direction in self.open_directions(level, *cell):
                col_step, row_step = self.OFFSETS[direction]
                next_cell = (cell[0] + col_step, cell[1] + row_step)
                if next_cell not in distances:
                    distances[next_cell] = distances[cell] + 1
                    queue.append(next_cell)
        return distances

    def chase_cell(self, player_cell: tuple[int, int],
                   player_direction: Dir) -> tuple[int, int]:
        """Return the cell this ghost heads for, based on its style.

        HUNTER chases the player's cell, AMBUSHER the cell ``AMBUSH_DISTANCE``
        steps ahead of the player, WANDERER a random cell of the maze and
        SHY the player when farther than ``SHY_DISTANCE`` cells or its home
        corner when closer.

        Args:
            player_cell: Player's current cell as ``(col, row)``.
            player_direction: Direction the player is moving in.

        Returns:
            The cell to chase as ``(col, row)``. It may lie outside the maze
            for AMBUSHER.
        """
        if self.state is GhostState.EATEN:
            return self.home
        match self.style:
            case GhostStyle.HUNTER:
                return player_cell
            case GhostStyle.AMBUSHER:
                col_step, row_step = self.OFFSETS.get(player_direction,
                                                      (0, 0))
                player_col, player_row = player_cell

                column = player_col + col_step * self.AMBUSH_DISTANCE
                row = player_row + row_step * self.AMBUSH_DISTANCE
                column = min(max(column, 0), MAZE_COLS - 1)
                row = min(max(row, 0), MAZE_ROWS - 1)
                return (column, row)
            case GhostStyle.WANDERER:
                return (self.rng.randrange(MAZE_COLS),
                        self.rng.randrange(MAZE_ROWS))
            case GhostStyle.SHY:
                ghost_cell = TileMap.pixel_to_tile(self.pos_x, self.pos_y)
                if self._distance_squared(
                        ghost_cell,
                        player_cell) > self.SHY_DISTANCE * self.SHY_DISTANCE:
                    return player_cell
                return self.home

    def open_directions(self, level: Level,
                        col: int, row: int) -> list[Dir]:
        """Return the directions without a wall from a cell.

        Args:
            level: Level used to look up walls.
            col: Column of the cell.
            row: Row of the cell.

        Returns:
            Every direction the ghost could move in, never NONE.
        """
        open_directions: list[Dir] = []
        for direction in Dir:
            if direction == Dir.NONE:
                continue
            if not level.has_wall(col, row, direction):
                open_directions.append(direction)
        return open_directions

    def choose_direction(self, level: Level,
                         col: int, row: int,
                         chase_cell: tuple[int, int]) -> Dir:
        """Pick the direction that brings the ghost closest to a cell.

        Excludes the way back unless it is the only exit (dead end).
        Among the remaining directions, keeps the ones whose next cell is
        closest to ``chase_cell``. Frightened ghosts flee only when player is
        whitin ``FLEE_RANGE`` steps, otherwise they wander randomly.

        Args:
            level: Level used to look up walls.
            col: Column of the current cell.
            row: Row of the current cell.
            chase_cell: Cell the ghost is chasing.

        Returns:
            The chosen direction or ``Dir.NONE`` if none is open.
        """
        candidates = self.open_directions(level, col, row)
        if not candidates:
            return Dir.NONE
        back = self.OPPOSITES.get(self.direction, Dir.NONE)
        if len(candidates) > 1 and back in candidates:
            candidates.remove(back)

        maze = self._maze_distances(level, chase_cell)
        player_far = maze.get((col, row), self.UNREACHABLE) > self.FLEE_RANGE
        if self.state is GhostState.FRIGHTENED and player_far:
            return self.rng.choice(candidates)
        distances: dict[Dir, int] = {}
        for direction in candidates:
            col_step, row_step = self.OFFSETS[direction]
            next_cell = (col + col_step, row + row_step)
            distances[direction] = maze.get(next_cell, self.UNREACHABLE)

        pick = max if self.state is GhostState.FRIGHTENED else min
        best = pick(distances.values())
        best_directions = [direction for direction, distance in
                           distances.items() if distance == best]
        return self.rng.choice(best_directions)

    def eat(self) -> None:
        """Turn the ghost into eyes that run back home.

        Ends any fear. The ghost chases again once it reaches ``home``.
        """
        self.state = GhostState.EATEN
        self.frightened_timer = 0.0

    def touches(self, x: float, y: float) -> bool:
        """Return whether a point is close enough to hit this ghost.

        Compares the squared distance between the point and the ghost's center
        to ``HIT_RADIUS`` squared, so no square root is needed.

        Args:
            x: Horizontal position of the point, in px.
            y: Vertical position of the point, in px.

        Returns:
            True if the point is closer than ``HIT_RADIUS`` to the ghost.
        """
        gap_x = x - self.pos_x
        gap_y = y - self.pos_y
        return (gap_x * gap_x + gap_y * gap_y
                < self.HIT_RADIUS * self.HIT_RADIUS)

    def frighten(self, seconds: float) -> None:
        """Make the ghosts flee for ``seconds`` seconds.

        Calling it again while already frightened restarts the timer. EATEN
        ghosts are not affected and ``seconds <= 0`` does nothing (levels
        where ghosts are no longer frightened).

        Args:
            seconds: How long the fear lasts, from ``frightened_settings``.
        """
        if self.state is GhostState.EATEN:
            return
        if seconds <= 0:
            return
        self.state = GhostState.FRIGHTENED
        self.frightened_timer = seconds

    def update_fear(self, dt: float) -> None:
        """Count down the fear and go back to chasing when it runs out.

        Called by ``update`` every step and on its own while the ghosts are
        frozen, so frozen ghosts don't stay frightened forever.

        Args:
            dt: Time elapsed since the previous update, in seconds.
        """
        if self.state is GhostState.FRIGHTENED:
            self.frightened_timer -= dt
            if self.frightened_timer <= 0:
                self.state = GhostState.CHASING

    def update(self, dt: float, level: Level,
               chase_cell: tuple[int, int]) -> None:
        """Move the ghost for a time step.

        Travels ``speed * dt`` tiles, choosing a new direction at every tile
        center it reaches.

        Args:
            dt: Time elapsed since the previous update, in seconds.
            level: Level used to look up walls.
        """
        self.update_fear(dt)

        speed = (self.EATEN_SPEED if self.state is GhostState.EATEN
                 else self.speed)
        remaining = speed * dt * TILE_PX
        while remaining > 0:
            dx = abs(self.target[0] - self.pos_x)
            dy = abs(self.target[1] - self.pos_y)
            distance = dx + dy
            if distance == 0:
                self._pick_next_target(level, chase_cell)
                if self.direction is Dir.NONE:
                    break
                continue

            step = min(remaining, distance)
            self._move(step)
            remaining -= step

            if step == distance:
                self.pos_x, self.pos_y = self.target
