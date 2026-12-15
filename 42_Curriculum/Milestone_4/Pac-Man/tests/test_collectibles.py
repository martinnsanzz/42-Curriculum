# Built-in modules
from typing import Any
import math

# Installed modules
import pytest

# Local modules
from src.validation import GameConfig
from src.backend import Collectibles, CollectibleType
from src.backend.enums import CellRole, Fruit, FruitState
from src.constants import MAZE_COLS, MAZE_ROWS, WALL_ALL, FRUIT_LIFETIME

VALID_CONFIG: dict[str, Any] = {
    "highscores_path": "data/highscores.json",
    "lives": 3,
    "total_levels": 9,
    "total_pacgum": 42,
    "pacgum_points": 10,
    "super_pacgum_points": 50,
    "ghost_points": 200,
    "level_time_limit": 90,
    "retro_shader": "on",
}

Cell = tuple[int, int]

CORNERS = {(0, 0), (MAZE_COLS - 1, 0),
           (0, MAZE_ROWS - 1), (MAZE_COLS - 1, MAZE_ROWS - 1)}


def make_config(total_pacgum: int = 42) -> GameConfig:
    """Build a valid config with a custom pacgum count."""
    return GameConfig(**{**VALID_CONFIG, "total_pacgum": total_pacgum})


def open_grid() -> list[list[int]]:
    """Maze-sized grid where no cell is blocked."""
    return [[0] * MAZE_COLS for _ in range(MAZE_ROWS)]


def grid_with_open_cells(open_cells: set[Cell]) -> list[list[int]]:
    """Maze-sized grid where only ``open_cells`` are not fully blocked."""
    return [[0 if (col, row) in open_cells else WALL_ALL
             for col in range(MAZE_COLS)]
            for row in range(MAZE_ROWS)]


def build(grid: list[list[int]], total_pacgum: int = 42) -> Collectibles:
    return Collectibles(grid, make_config(total_pacgum))


def eat_pacgums(collectibles: Collectibles, count: int) -> None:
    """Eat up to ``count`` of the remaining pacgums."""
    for pos in list(collectibles.pacgum)[:count]:
        collectibles.eat(pos, 1)


def activate_fruit(collectibles: Collectibles) -> None:
    """Eat half of the pacgums and update until the fruit is active."""
    eat_pacgums(collectibles, collectibles.total_pacgum // 2)
    collectibles.update(0.0)
    assert collectibles.fruit_state is FruitState.ACTIVE


def state_of(collectibles: Collectibles) -> FruitState:
    """Return the current fruit state without mypy narrowing it."""
    return collectibles.fruit_state


class TestPacGums:
    def test_count_matches_config(self) -> None:
        collectibles = build(open_grid(), total_pacgum=42)
        assert len(collectibles.pacgum) == 42

    def test_total_pacgum_attribute_matches_placed(self) -> None:
        collectibles = build(open_grid(), total_pacgum=30)
        assert collectibles.total_pacgum == len(collectibles.pacgum) == 30

    def test_never_on_fixed_cells(self) -> None:
        reserved = {role.value for role in CellRole}
        collectibles = build(open_grid(), total_pacgum=100)
        assert collectibles.pacgum.isdisjoint(reserved)

    def test_never_on_fully_blocked_cells(self) -> None:
        reserved = {role.value for role in CellRole}
        free = {(col, row) for col in range(MAZE_COLS)
                for row in range(MAZE_ROWS)} - reserved
        open_cells = set(sorted(free)[:20])
        collectibles = build(grid_with_open_cells(open_cells),
                             total_pacgum=100)
        assert collectibles.pacgum <= open_cells

    def test_count_clamped_to_available_cells(self) -> None:
        reserved = {role.value for role in CellRole}
        free = {(col, row) for col in range(MAZE_COLS)
                for row in range(MAZE_ROWS)} - reserved
        open_cells = set(sorted(free)[:5])
        collectibles = build(grid_with_open_cells(open_cells),
                             total_pacgum=100)
        assert collectibles.pacgum == open_cells

    def test_no_open_cells_gives_no_pacgums(self) -> None:
        collectibles = build(grid_with_open_cells(set()), total_pacgum=10)
        assert collectibles.pacgum == set()

    def test_all_pacgums_inside_the_grid(self) -> None:
        collectibles = build(open_grid(), total_pacgum=100)
        assert all(0 <= col < MAZE_COLS and 0 <= row < MAZE_ROWS
                   for col, row in collectibles.pacgum)

    def test_positions_are_unique(self) -> None:
        collectibles = build(open_grid(), total_pacgum=100)
        assert len(collectibles.pacgum) == 100

    @pytest.mark.parametrize("count", [2, 10, 50, 100])
    def test_various_counts(self, count: int) -> None:
        collectibles = build(open_grid(), total_pacgum=count)
        assert len(collectibles.pacgum) == count


class TestSuperGums:
    def test_4_super_gums(self) -> None:
        collectibles = build(open_grid())
        assert len(collectibles.super_gums) == 4

    def test_super_gums_are_the_four_corners(self) -> None:
        collectibles = build(open_grid())
        assert collectibles.super_gums == CORNERS

    def test_match_the_cell_roles(self) -> None:
        collectibles = build(open_grid())
        assert collectibles.super_gums == set(CellRole.super_gums())

    def test_placed_even_when_every_cell_is_blocked(self) -> None:
        collectibles = build(grid_with_open_cells(set()))
        assert collectibles.super_gums == CORNERS

    def test_never_share_a_cell_with_a_pacgum(self) -> None:
        collectibles = build(open_grid(), total_pacgum=100)
        assert collectibles.super_gums.isdisjoint(collectibles.pacgum)

    def test_not_affected_by_pacgum_count(self) -> None:
        collectibles = build(open_grid(), total_pacgum=2)
        assert collectibles.super_gums == CORNERS

    @pytest.mark.parametrize("corner", sorted(CORNERS))
    def test_eat_returns_points_and_kind(self, corner: Cell) -> None:
        collectibles = build(open_grid())
        points, kind = collectibles.eat(corner, 1)
        assert points == VALID_CONFIG["super_pacgum_points"]
        assert kind == CollectibleType.SUPER_PACGUM

    @pytest.mark.parametrize("corner", sorted(CORNERS))
    def test_eat_removes_only_that_super_gum(self, corner: Cell) -> None:
        collectibles = build(open_grid())
        collectibles.eat(corner, 1)
        assert collectibles.super_gums == CORNERS - {corner}

    def test_eating_twice_gives_nothing(self) -> None:
        collectibles = build(open_grid())
        collectibles.eat((0, 0), 1)
        assert collectibles.eat((0, 0), 1) == (0, CollectibleType.NONE)

    def test_does_not_count_as_a_pacgum_eaten(self) -> None:
        collectibles = build(open_grid())
        collectibles.eat((0, 0), 1)
        assert collectibles.pacgum_eaten == 0


class TestFruits:
    @pytest.fixture
    def collectibles(self) -> Collectibles:
        collectibles = build(open_grid())
        assert collectibles.total_pacgum >= 2
        return collectibles

    @pytest.mark.parametrize("level,expected", [
        (0, (Fruit.CHERRY, 100)),
        (1, (Fruit.CHERRY, 100)),
        (2, (Fruit.STRAWBERRY, 300)),
        (3, (Fruit.ORANGE, 500)),
        (4, (Fruit.APPLE, 700)),
        (5, (Fruit.MELON, 1000)),
        (6, (Fruit.SHIP, 2000)),
        (7, (Fruit.BELL, 3000)),
        (8, (Fruit.KEY, 5000)),
        (10, (Fruit.KEY, 5000)),
        (100, (Fruit.KEY, 5000)),
    ])
    def test_fruit_per_level(self, level: int,
                             expected: tuple[Fruit, int]) -> None:
        collectibles = build(open_grid())
        assert collectibles.fruit_for_level(level) == expected

    def test_starts_waiting_with_lifetime_in_range(
            self, collectibles: Collectibles) -> None:
        low, high = FRUIT_LIFETIME
        assert collectibles.fruit_state is FruitState.WAITING
        assert low <= collectibles.fruit_lifetime <= high

    def test_lifetime_is_random_within_range(self) -> None:
        low, high = FRUIT_LIFETIME
        lifetimes = {build(open_grid()).fruit_lifetime for _ in range(30)}
        assert all(low <= lifetime <= high for lifetime in lifetimes)
        assert len(lifetimes) > 1

    def test_does_not_spawn_before_half_eaten(
            self, collectibles: Collectibles) -> None:
        half = math.ceil(collectibles.total_pacgum / 2)
        eat_pacgums(collectibles, half - 1)
        collectibles.update(0.0)
        assert collectibles.fruit_state is FruitState.WAITING

    def test_spawns_once_half_eaten(
            self, collectibles: Collectibles) -> None:
        half = collectibles.total_pacgum // 2
        eat_pacgums(collectibles, half)
        collectibles.update(0.0)
        assert collectibles.fruit_state is FruitState.ACTIVE

    def test_lifetime_is_frozen_while_waiting(
            self, collectibles: Collectibles) -> None:
        before = collectibles.fruit_lifetime
        collectibles.update(5.0)
        assert collectibles.fruit_lifetime == before
        assert collectibles.fruit_state is FruitState.WAITING

    @pytest.mark.parametrize("lifetime", [9.0, 9.5, 10.0])
    def test_expires_when_lifetime_runs_out(
            self, collectibles: Collectibles, lifetime: float) -> None:
        activate_fruit(collectibles)
        collectibles.fruit_lifetime = lifetime

        collectibles.update(lifetime - 0.01)
        assert state_of(collectibles) is FruitState.ACTIVE

        collectibles.update(0.02)
        assert state_of(collectibles) is FruitState.DONE

    def test_never_respawns_after_expiring(
            self, collectibles: Collectibles) -> None:
        activate_fruit(collectibles)
        collectibles.update(FRUIT_LIFETIME[1] + 1.0)
        assert collectibles.fruit_state is FruitState.DONE

        eat_pacgums(collectibles, collectibles.total_pacgum)
        collectibles.update(0.0)
        assert collectibles.fruit_state is FruitState.DONE

    def test_cannot_be_eaten_while_waiting(
            self, collectibles: Collectibles) -> None:
        result = collectibles.eat(collectibles.fruit_cell, 1)
        assert result == (0, CollectibleType.NONE)
        assert collectibles.fruit_state is FruitState.WAITING

    @pytest.mark.parametrize("level,points", [(1, 100), (4, 700), (8, 5000)])
    def test_eating_active_fruit_scores_and_ends_it(
            self, collectibles: Collectibles, level: int,
            points: int) -> None:
        activate_fruit(collectibles)
        eaten_before = collectibles.pacgum_eaten

        result = collectibles.eat(collectibles.fruit_cell, level)

        assert result == (points, CollectibleType.FRUIT)
        assert collectibles.fruit_state is FruitState.DONE
        assert collectibles.pacgum_eaten == eaten_before

    def test_can_only_be_eaten_once(
            self, collectibles: Collectibles) -> None:
        activate_fruit(collectibles)
        collectibles.eat(collectibles.fruit_cell, 1)

        result = collectibles.eat(collectibles.fruit_cell, 1)

        assert result == (0, CollectibleType.NONE)

    def test_cannot_be_eaten_after_expiring(
            self, collectibles: Collectibles) -> None:
        activate_fruit(collectibles)
        collectibles.update(FRUIT_LIFETIME[1] + 1.0)

        result = collectibles.eat(collectibles.fruit_cell, 1)

        assert result == (0, CollectibleType.NONE)

    def test_eaten_fruit_does_not_respawn(
            self, collectibles: Collectibles) -> None:
        activate_fruit(collectibles)
        collectibles.eat(collectibles.fruit_cell, 1)

        eat_pacgums(collectibles, collectibles.total_pacgum)
        collectibles.update(0.0)

        assert collectibles.fruit_state is FruitState.DONE
