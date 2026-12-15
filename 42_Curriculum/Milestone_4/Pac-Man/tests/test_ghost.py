# Built-in modules
import random

# Installed modules
import pytest

# Local modules
from src.constants import WALL_ALL, WALL_E, WALL_N, WALL_S, WALL_W, TILE_PX

from src.backend import (
    Ghost,
    Level,
    Dir,
    TileMap,
    GhostState,
    GhostStyle
)


# Hand-made maze
CORRIDOR = (0, 0)
DEAD_END = (1, 0)
CLOSED = (2, 0)
CROSS = (0, 1)

GRID = [
        [WALL_N | WALL_S, WALL_N | WALL_E | WALL_S, WALL_ALL],
        [0, WALL_ALL, WALL_ALL],
        ]

TRIES = 50
FEAR_SECONDS = 7.0


@pytest.fixture
def level() -> Level:
    """Level whose random maze is replaced by the hand-made GRID."""
    lvl = Level(1)
    lvl.grid = [list(row) for row in GRID]
    return lvl


@pytest.fixture
def ghost() -> Ghost:
    """Ghost with a seeded generator, so every run picks the same way."""
    return Ghost(CROSS, random.Random(0))


class TestOpenDirections:
    """Validation of ``Ghost.open_directions``."""

    def test_corridor(self, ghost: Ghost, level: Level) -> None:
        assert set(ghost.open_directions(level, *CORRIDOR)) == {
                Dir.LEFT, Dir.RIGHT
                }

    def test_intersection(self, ghost: Ghost, level: Level) -> None:
        assert set(ghost.open_directions(level, *CROSS)) == {
                Dir.UP, Dir.DOWN, Dir.LEFT, Dir.RIGHT
                }

    def test_closed(self, ghost: Ghost, level: Level) -> None:
        assert ghost.open_directions(level, *CLOSED) == []

    def test_never_none(self, ghost: Ghost, level: Level) -> None:
        assert Dir.NONE not in ghost.open_directions(level, *CROSS)


class TestChooseDirection:
    """Validation of ``Ghost.choose_direction``."""

    @pytest.mark.parametrize("current", [Dir.UP, Dir.DOWN,
                                         Dir.LEFT, Dir.RIGHT])
    def test_never_turns_back(self, ghost: Ghost, level: Level,
                              current: Dir) -> None:
        for _ in range(TRIES):
            ghost.direction = current
            choice = ghost.choose_direction(level, *CROSS, CROSS)
            assert choice is not Ghost.OPPOSITES[current]

    def test_corridor_keeps_going(self, ghost: Ghost, level: Level) -> None:
        ghost.direction = Dir.RIGHT
        for _ in range(TRIES):
            assert ghost.choose_direction(level, *CORRIDOR,
                                          CORRIDOR) is Dir.RIGHT

    def test_dead_end_turns_back(self, ghost: Ghost, level: Level) -> None:
        assert ghost.choose_direction(level, *DEAD_END,
                                      DEAD_END) is Dir.LEFT

    def test_closed_cell(self, ghost: Ghost, level: Level) -> None:
        assert ghost.choose_direction(level, *CLOSED,
                                      CLOSED) is Dir.NONE

    def test_standing_still_picks_any_exit(self, ghost: Ghost,
                                           level: Level) -> None:
        assert ghost.choose_direction(level, *CORRIDOR, CORRIDOR) in {
                Dir.LEFT, Dir.RIGHT
                }

    def test_uses_every_exit(self, ghost: Ghost, level: Level) -> None:
        picks = set()
        for _ in range(TRIES):
            ghost.direction = Dir.NONE
            picks.add(ghost.choose_direction(level, *CROSS, CROSS))
        assert picks == {Dir.UP, Dir.DOWN,
                         Dir.LEFT, Dir.RIGHT}


# Ring of cells around a wall, with HOME on the other side of a column of
# walls. Straight-line distance sends a ghost around the ring forever; the
# real path leaves the ring through (2, 3).
#
#   col:   0 1 2 3 4
#   row 0: . . . # H
#   row 1: . # . # .
#   row 2: . . . # .
#   row 3: # # . . .
RING = ["...#.",
        ".#.#.",
        "...#.",
        "##..."]
HOME = (4, 0)
RING_EXIT = (2, 2)


def grid_from_map(rows: list[str]) -> list[list[int]]:
    """Build a wall grid from a text map.

    ``#`` is a closed cell. A ``.`` cell gets a wall on every side whose
    neighbor is ``#`` or outside the map.

    Args:
        rows: Map rows, all the same length.

    Returns:
        The grid, one wall value per cell.
    """
    def blocked(col: int, row: int) -> bool:
        inside = 0 <= row < len(rows) and 0 <= col < len(rows[0])
        return not inside or rows[row][col] == "#"

    grid: list[list[int]] = []
    for row, line in enumerate(rows):
        cells: list[int] = []
        for col, char in enumerate(line):
            if char == "#":
                cells.append(WALL_ALL)
                continue
            walls = 0
            if blocked(col, row - 1):
                walls |= WALL_N
            if blocked(col + 1, row):
                walls |= WALL_E
            if blocked(col, row + 1):
                walls |= WALL_S
            if blocked(col - 1, row):
                walls |= WALL_W
            cells.append(walls)
        grid.append(cells)
    return grid


@pytest.fixture
def ring_level() -> Level:
    """Level whose maze is the RING map."""
    lvl = Level(1)
    lvl.grid = grid_from_map(RING)
    return lvl


@pytest.fixture
def ring_ghost() -> Ghost:
    """Ghost whose home is HOME, in the RING maze."""
    return Ghost(HOME, random.Random(0))


class TestPathfinding:
    """Validation of the maze distance used by ``choose_direction``."""

    def test_distances_count_steps(self, ring_ghost: Ghost,
                                   ring_level: Level) -> None:
        distances = ring_ghost._maze_distances(ring_level, HOME)
        assert distances[HOME] == 0
        assert distances[(2, 3)] == 5
        assert distances[(2, 1)] == 7

    def test_walls_are_not_cells(self, ring_ghost: Ghost,
                                 ring_level: Level) -> None:
        distances = ring_ghost._maze_distances(ring_level, HOME)
        assert (1, 1) not in distances

    def test_goes_around_the_wall(self, ring_ghost: Ghost,
                                  ring_level: Level) -> None:
        ring_ghost.direction = Dir.RIGHT
        choice = ring_ghost.choose_direction(ring_level, *RING_EXIT, HOME)
        assert choice is Dir.DOWN

    def test_flees_the_long_way(self, ring_ghost: Ghost,
                                ring_level: Level) -> None:
        ring_ghost.direction = Dir.RIGHT
        ring_ghost.frighten(FEAR_SECONDS)
        choice = ring_ghost.choose_direction(ring_level, *RING_EXIT, HOME)
        assert choice is Dir.UP

    def test_no_turn_back(self, ring_ghost: Ghost,
                          ring_level: Level) -> None:
        picks = set()
        for _ in range(TRIES):
            ring_ghost.direction = Dir.UP
            picks.add(ring_ghost.choose_direction(ring_level, *RING_EXIT,
                                                  HOME))
        assert picks == {Dir.UP, Dir.LEFT}

    def test_eyes_reach_home(self, ring_ghost: Ghost,
                             ring_level: Level) -> None:
        ring_ghost.pos_x, ring_ghost.pos_y = TileMap.tile_center(0, 2)
        ring_ghost.target = (ring_ghost.pos_x, ring_ghost.pos_y)
        ring_ghost.direction = Dir.RIGHT
        ring_ghost.eat()
        for _ in range(600):
            if ring_ghost.state is not GhostState.EATEN:
                break
            ring_ghost.update(1 / 60, ring_level, ring_ghost.home)
        assert ring_ghost.state is GhostState.CHASING


class TestChaseCell:
    """Validation of the ambusher target in ``Ghost.chase_cell``."""

    def test_ambush_clamped_right(self) -> None:
        ghost = Ghost(CROSS, random.Random(0), GhostStyle.AMBUSHER)
        assert ghost.chase_cell((10, 5), Dir.RIGHT) == (11, 5)

    def test_ambush_clamped_top(self) -> None:
        ghost = Ghost(CROSS, random.Random(0), GhostStyle.AMBUSHER)
        assert ghost.chase_cell((1, 1), Dir.UP) == (1, 0)


class TestTouches:
    """Validation of ``Ghost.touches``."""

    def test_same_position(self, ghost: Ghost) -> None:
        assert ghost.touches(ghost.pos_x, ghost.pos_y)

    def test_just_inside(self, ghost: Ghost) -> None:
        x = ghost.pos_x + Ghost.HIT_RADIUS - 1
        assert ghost.touches(x, ghost.pos_y)

    def test_exactly_at_radius(self, ghost: Ghost) -> None:
        x = ghost.pos_x + Ghost.HIT_RADIUS
        assert not ghost.touches(x, ghost.pos_y)

    def test_one_tile_away(self, ghost: Ghost) -> None:
        x = ghost.pos_x + TILE_PX
        assert not ghost.touches(x, ghost.pos_y)

    def test_diagonal_inside(self, ghost: Ghost) -> None:
        assert ghost.touches(ghost.pos_x + 10, ghost.pos_y + 10)


class TestFrightened:
    """Validation of the frightened timer."""

    def test_frighten_sets_state_and_timer(self, ghost: Ghost) -> None:
        ghost.frighten(FEAR_SECONDS)
        assert ghost.state is GhostState.FRIGHTENED
        assert ghost.frightened_timer == FEAR_SECONDS

    def test_still_frightened_before_the_end(self, level: Level) -> None:
        ghost = Ghost(CLOSED, random.Random(0))
        ghost.frighten(FEAR_SECONDS)
        ghost.update(FEAR_SECONDS - 1, level, CLOSED)
        assert ghost.state is GhostState.FRIGHTENED

    def test_back_to_chasing_after_the_end(self, level: Level) -> None:
        ghost = Ghost(CLOSED, random.Random(0))
        ghost.frighten(FEAR_SECONDS)
        ghost.update(FEAR_SECONDS + 0.1, level, CLOSED)
        assert ghost.state is GhostState.CHASING

    def test_zero_seconds_does_not_frighten(self, ghost: Ghost) -> None:
        ghost.frighten(0.0)
        assert ghost.state is GhostState.CHASING
        assert ghost.frightened_timer == 0.0


class TestEaten:
    """Validation of the eaten state: eyes run home, then respawn."""

    def test_eat_sets_state(self, ghost: Ghost) -> None:
        ghost.eat()
        assert ghost.state is GhostState.EATEN
        assert ghost.frightened_timer == 0.0

    def test_eat_stops_the_fear(self, ghost: Ghost) -> None:
        ghost.frighten(FEAR_SECONDS)
        ghost.eat()
        assert ghost.state is GhostState.EATEN
        assert ghost.frightened_timer == 0.0

    @pytest.mark.parametrize("style", list(GhostStyle))
    def test_eaten_chases_home(self, style: GhostStyle) -> None:
        ghost = Ghost(CROSS, random.Random(0), style)
        ghost.eat()
        assert ghost.chase_cell((5, 5), Dir.RIGHT) == ghost.home

    def test_respawns_at_home(self, ghost: Ghost, level: Level) -> None:
        ghost.eat()
        ghost.update(0.01, level, ghost.home)
        assert ghost.state is GhostState.CHASING

    def test_frighten_ignores_eaten(self, ghost: Ghost) -> None:
        ghost.eat()
        ghost.frighten(FEAR_SECONDS)
        assert ghost.state is GhostState.EATEN


# Straight corridor of 4 cells, closed at both ends:
#   (0, 0) only exit RIGHT ... (3, 0) only exit LEFT
LINE = [[WALL_N | WALL_S | WALL_W, WALL_N | WALL_S,
         WALL_N | WALL_S, WALL_N | WALL_S | WALL_E]]


@pytest.fixture
def line_level() -> Level:
    """Level whose maze is the straight LINE corridor."""
    lvl = Level(1)
    lvl.grid = [list(row) for row in LINE]
    return lvl


@pytest.fixture
def line_ghost() -> Ghost:
    """Ghost standing still at the left end of the LINE corridor."""
    return Ghost((0, 0), random.Random(0))


def tiles(ghost: Ghost, count: float) -> float:
    """Return the seconds the ghost needs to travel `count` tiles."""
    return count / ghost.speed


class TestUpdate:
    """Validation of ``Ghost.update`` movement."""

    def test_one_tile(self, line_ghost: Ghost, line_level: Level) -> None:
        line_ghost.update(tiles(line_ghost, 1), line_level, line_ghost.home)
        assert (line_ghost.pos_x, line_ghost.pos_y) == \
            TileMap.tile_center(1, 0)
        assert line_ghost.direction is Dir.RIGHT

    def test_half_tile(self, line_ghost: Ghost, line_level: Level) -> None:
        start_x, start_y = TileMap.tile_center(0, 0)
        next_x, _ = TileMap.tile_center(1, 0)
        line_ghost.update(tiles(line_ghost, 0.5), line_level, line_ghost.home)
        assert line_ghost.pos_x == pytest.approx((start_x + next_x) / 2)
        assert line_ghost.pos_y == start_y

    def test_big_dt_crosses_several_centers(self, line_ghost: Ghost,
                                            line_level: Level) -> None:
        line_ghost.update(tiles(line_ghost, 3), line_level, line_ghost.home)
        assert (line_ghost.pos_x, line_ghost.pos_y) == \
            TileMap.tile_center(3, 0)

    def test_bounces_at_dead_end(self, line_ghost: Ghost,
                                 line_level: Level) -> None:
        line_ghost.update(tiles(line_ghost, 4), line_level, line_ghost.home)
        assert (line_ghost.pos_x, line_ghost.pos_y) == \
            TileMap.tile_center(2, 0)
        assert line_ghost.direction is Dir.LEFT

    def test_many_small_steps_stay_on_grid(self, line_ghost: Ghost,
                                           line_level: Level) -> None:
        for _ in range(60):
            line_ghost.update(1 / 60, line_level, line_ghost.home)
        _, center_y = TileMap.tile_center(0, 0)
        assert line_ghost.pos_y == center_y

    def test_closed_cell_stays_put(self, level: Level) -> None:
        ghost = Ghost(CLOSED, random.Random(0))
        start = (ghost.pos_x, ghost.pos_y)
        ghost.update(1.0, level, ghost.home)
        assert (ghost.pos_x, ghost.pos_y) == start
        assert ghost.direction is Dir.NONE


class TestFrightenedSettings:
    """Validation of ``Ghost.frightened_settings``."""

    @pytest.mark.parametrize("level, expected", [
        (1, (6.0, 5)),
        (5, (2.0, 5)),
        (6, (5.0, 5)),
        (9, (1.0, 3)),
        (10, (0.0, 0)),
        (19, (0.0, 0)),
        (100, (0.0, 0)),
    ])
    def test_settings_per_level(self, level: int,
                                expected: tuple[float, int]) -> None:
        assert Ghost.frightened_settings(level) == expected
