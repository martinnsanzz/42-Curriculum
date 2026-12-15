# Installed modules
try:
    import mazegen  # type: ignore [unused-ignore]
except (ModuleNotFoundError, ImportError):
    mazegen = None

# Local modules
from ..exceptions import MazegenError
from .enums import Dir
from .tilemap import TileMap

from ..constants import (MAZE_COLS,
                         MAZE_ROWS,
                         WALL_ALL,
                         WALL_E,
                         WALL_N,
                         WALL_S,
                         WALL_W
                         )


class Level():
    """Represent a game level with a generated maze and a countdown timer.

    The maze is generated on construction through the ``mazegen``
    library. The remaining time is decreased in whole seconds by
    accumulating frame deltas in ``update``.

    Attributes:
        time_left: Remaining time for the level, initialised to
            120 seconds and decremented by 1 per elapsed second.
        grid: Two-dimensional maze grid produced by ``gen_maze``.
        start_time: Time in seconds accumulated towards the next
            one-second timer tick.
    """

    # Wall bit of each direction in a cell value. NONE maps to every wall.
    WALL_BIT: dict[Dir, int] = {
        Dir.UP: WALL_N,
        Dir.DOWN: WALL_S,
        Dir.LEFT: WALL_W,
        Dir.RIGHT: WALL_E,
        Dir.NONE: WALL_ALL
    }
    OFFSETS: dict[Dir, tuple[int, int]] = {
            Dir.UP: (0, -1),
            Dir.DOWN: (0, 1),
            Dir.LEFT: (-1, 0),
            Dir.RIGHT: (1, 0)
    }
    OPPOSITE_WALL: dict[Dir, int] = {
            Dir.UP: WALL_S,
            Dir.DOWN: WALL_N,
            Dir.LEFT: WALL_E,
            Dir.RIGHT: WALL_W
    }

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, level: int) -> None:
        """Initialize the level timer and generate its maze.

        Args:
            level: Level number used to select the maze seed. Level 1
                always gets the same maze, any other level a random one.

        Raises:
            MazegenError: If the ``mazegen`` library is not available.
        """
        self.time_left = 120
        self.grid = self.gen_maze(level)
        self.start_time = 0.0

    # ------------------------------------------------------------------
    # Timer
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        """Update the level state for a time step.

        Args:
            dt: Time elapsed since the previous update in seconds.
        """
        self._decrease_timer(dt)

    def _decrease_timer(self, dt: float) -> None:
        """Advance the level timer by a time delta.

        Accumulate ``dt`` in ``start_time``. Once at least one second has
        accumulated, subtract one second from the accumulator (keeping the
        remainder) and decrease ``time_left`` by 1.

        Args:
            dt: Time elapsed since the previous call, in seconds.
        """
        self.start_time += dt

        if self.start_time >= 1.0:
            self.start_time -= 1.0
            self.time_left -= 1

    # ------------------------------------------------------------------
    # Maze generation
    # ------------------------------------------------------------------
    @staticmethod
    def gen_maze(level: int) -> list[list[int]]:
        """Generate a maze grid for the given level.

        Use a fixed seed (42) for level 1 so that its maze is
        reproducible. For any other value, the generator
        receives no seed.

        Args:
            level: Level number.

        Returns:
            The generated maze as a two-dimensional list of integers, with
            ``MAZE_ROWS`` x ``MAZE_COLS`` dimensions as passed to the
            generator.

        Raises:
            MazegenError: If the ``mazegen`` library is not available.
        """
        if not mazegen:
            raise MazegenError("Level can't be loaded. Missing mazegen "
                               "library on 'venv'")
        seed = 42 if level == 1 else None
        generator = mazegen.MazeGenerator(MAZE_COLS, MAZE_ROWS,
                                          (0, 0), (1, 1), False,
                                          seed)
        generator.generate()
        grid: list[list[int]] = generator.maze
        return grid

    # ------------------------------------------------------------------
    # Walls
    # ------------------------------------------------------------------
    def has_wall(self, col: int, row: int, direction: Dir) -> bool:
        """Return True if the cell has a wall on the given side.

        Cells outside the grid count as fully walled in.

        Args:
            col: Column index of the cell.
            row: Row index of the cell.
            direction: Side of the cell to check. ``Dir.NONE``
                counts as blocked.

        Returns:
            True if the cell has a wall on that side, False otherwise.
        """
        tile = TileMap.get_tile(self.grid, col, row)
        return bool(tile & self.WALL_BIT[direction])

    def break_wall(self, col: int, row: int, direction: Dir) -> bool:
        """Remove the wall on one side of a cell from both cells it separates.

        Walls on the edge of the grid are never removed, so the maze stays
        closed.

        Args:
            col: Column index of the cell.
            row: Row index of the cell.
            direction: Side of the cell to open.

        Returns:
            True if the wall was removed, False if it is on the border.
        """
        if direction is Dir.NONE:
            return False
        col_step, row_step = self.OFFSETS[direction]
        next_col, next_row = col + col_step, row + row_step
        if not (0 <= next_col < len(self.grid[0])
                and 0 <= next_row < len(self.grid)):
            return False
        self.grid[row][col] &= ~self.WALL_BIT[direction]
        self.grid[next_row][next_col] &= ~self.OPPOSITE_WALL[direction]
        return True
