# Built-in modules
import random


# Local modules
from .enums import CellRole, CollectibleType, Fruit, FruitState
from ..constants import FRUIT_LIFETIME, WALL_ALL
from ..validation import GameConfig

FRUIT_TABLE: dict[int, tuple[Fruit, int]] = {
    1: (Fruit.CHERRY, 100),
    2: (Fruit.STRAWBERRY, 300),
    3: (Fruit.ORANGE, 500),
    4: (Fruit.APPLE, 700),
    5: (Fruit.MELON, 1000),
    6: (Fruit.SHIP, 2000),
    7: (Fruit.BELL, 3000),
    8: (Fruit.KEY, 5000)
}


class Collectibles():
    """Manage the collectible items placed on a level grid.

    Track the remaining pacgums, the super gums and the fruit state, and
    resolve the player eating any of them.

    Attributes:
        config: Game configuration providing the pacgum count and the
            points awarded per pacgum and per super pacgum.
        level_grid: Tile grid of the level.
        pacgum: Remaining pacgum positions as ``(col, row)``.
        super_gums: Remaining super gum positions as ``(col, row)``.
        fruit_state: Current fruit state: ``FruitState.WAITING`` until
            half of the pacgums are eaten, ``FruitState.ACTIVE`` while the
            fruit can be eaten, and ``FruitState.DONE`` once it was eaten
            or expired.
        fruit_cell: Position of the fruit spawn cell as ``(col, row)``.
        fruit_lifetime: Remaining lifetime of the fruit in seconds. Picked
            at random within ``FRUIT_LIFETIME`` at initialization and
            decreased by ``update`` while the fruit is active.
        total_pacgum: Number of pacgums placed at initialization.
        pacgum_eaten: Number of pacgums eaten so far.
    """

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, grid: list[list[int]], config: GameConfig) -> None:
        """Initialize the collectibles for a level.

        Randomly place the pacgums on the grid, set up the super gums and
        the fruit spawn cell, and start the fruit waiting with a random
        lifetime.

        Args:
            grid: Tile grid of the level.
            config: Game configuration providing ``total_pacgum``,
                ``pacgum_points`` and ``super_pacgum_points``.
        """
        self.config = config
        self.level_grid = grid

        self.pacgum: set[tuple[int, int]] = self._init_pacgums()
        self.super_gums: set[tuple[int, int]] = set(CellRole.super_gums())

        self.fruit_state = FruitState.WAITING
        self.fruit_cell: tuple[int, int] = CellRole.FRUIT_SPAWN.value
        self.fruit_lifetime = random.uniform(*FRUIT_LIFETIME)

        self.total_pacgum = len(self.pacgum)
        self.pacgum_eaten = 0

    def _init_pacgums(self) -> set[tuple[int, int]]:
        """Pick random positions for the pacgums.

        Choose among the non-wall cells that are not reserved by a
        ``CellRole``. At most ``config.total_pacgum`` positions are
        selected, fewer if there are not enough candidate cells.

        Returns:
            Selected pacgum positions as ``(col, row)``.
        """
        reserved: set[tuple[int, int]] = {role.value for role in CellRole}
        candidates = self._get_candidates(reserved)

        count = min(self.config.total_pacgum, len(candidates))

        return set(random.sample(candidates, count))

    def _get_candidates(self, reserved: set[tuple[int, int]]) \
            -> list[tuple[int, int]]:
        """List the grid cells where a pacgum may be placed.

        Args:
            reserved (set[tuple[int, int]]): Positions, as ``(col, row)``,
                to exclude from the result.

        Returns:
            Positions, as ``(col, row)``, of every tile that is not
            ``WALL_ALL`` and not in ``reserved``.
        """
        candidates = list()

        for row, line in enumerate(self.level_grid):
            for col, tile in enumerate(line):
                if tile != WALL_ALL and (col, row) not in reserved:
                    candidates.append((col, row))
        return candidates

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        """Advance the fruit by one time step.

        Do nothing once the fruit state is ``FruitState.DONE``. While the
        fruit is active, decrease its remaining lifetime by ``dt``. Then
        move the fruit to its next state if its condition is met.

        Args:
            dt: Time elapsed since the previous update (assumed to be in
                seconds).
        """
        if self.fruit_state is FruitState.DONE:
            return
        if self.fruit_state is FruitState.ACTIVE:
            self.fruit_lifetime -= dt
        self._update_fruit()

    def _update_fruit(self) -> None:
        """Move the fruit to its next state when its condition is met.

        A waiting fruit becomes active once at least half of the pacgums
        have been eaten. An active fruit becomes done once its
        lifetime is zero or less. Log each change. In any other case,
        leave the state unchanged.
        """
        if (self.fruit_state is FruitState.WAITING
                and self.pacgum_eaten * 2 >= self.total_pacgum):
            self.fruit_state = FruitState.ACTIVE
        elif (self.fruit_state is FruitState.ACTIVE
                and self.fruit_lifetime <= 0.0):
            self.fruit_state = FruitState.DONE

    # ------------------------------------------------------------------
    # Player Interactions
    # ------------------------------------------------------------------
    def eat(self, pos: tuple[int, int],
            level: int) -> tuple[int, CollectibleType]:
        """Eat whatever is on a cell, removing it from the board.

        Args:
            pos: ``(col, row)`` cell the player has reached.
            level: Current level number, used to look up the fruit's
                score.

        Returns:
            The points earned and the kind of collectible eaten, or
            ``(0, CollectibleType.NONE)`` if the cell holds nothing. The
            fruit only counts while it is visible.
        """
        if pos in self.pacgum:
            return self._pacgum(pos)
        elif pos in self.super_gums:
            return self._super_gum(pos)
        elif pos == self.fruit_cell \
                and self.fruit_state == FruitState.ACTIVE:
            return self._fruit(level)

        return 0, CollectibleType.NONE

    def _pacgum(self, pos: tuple[int, int]) -> tuple[int, CollectibleType]:
        """Remove a pacgum and count it as eaten.

        Args:
            pos: ``(col, row)`` cell of the pacgum.

        Returns:
            The points awarded per pacgum and ``CollectibleType.PACGUM``.
        """
        self.pacgum.remove(pos)
        self.pacgum_eaten += 1
        return self.config.pacgum_points, CollectibleType.PACGUM

    def _super_gum(self, pos: tuple[int, int]) -> tuple[int, CollectibleType]:
        """Remove a super pacgum.

        A super pacgum does not count towards ``pacgum_eaten``.

        Args:
            pos: ``(col, row)`` cell of the super pacgum.

        Returns:
            The points awarded per super pacgum and
            ``CollectibleType.SUPER_PACGUM``.
        """
        self.super_gums.remove(pos)
        return self.config.super_pacgum_points, CollectibleType.SUPER_PACGUM

    def _fruit(self, level: int) -> tuple[int, CollectibleType]:
        """Eat the fruit and end its lifetime.

        Set the fruit state to ``FruitState.DONE``.

        Args:
            level: Current level number, used to look up the fruit's
                score.

        Returns:
            The score of the level's fruit and ``CollectibleType.FRUIT``.
        """
        self.fruit_state = FruitState.DONE
        _, score = self.fruit_for_level(level)
        return score, CollectibleType.FRUIT

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def fruit_for_level(level: int) -> tuple[Fruit, int]:
        """Return the fruit type for a level and its score.

        The level is clamped to the range 1 to the number of entries in
        ``FRUIT_TABLE``, so higher levels use the last entry and levels
        below 1 use the first.

        Args:
            level: Level number, starting at 1.

        Returns:
            A tuple of the ``Fruit`` for that level and the points
            awarded for eating it.
        """
        max_level = max(1, min(level, len(FRUIT_TABLE)))
        return FRUIT_TABLE[max_level]

    def is_level_cleared(self) -> bool:
        """Check whether every pacgum in the level has been eaten.

        Super pacgums are not counted.

        Returns:
            True if ``pacgum_eaten`` is greater than or equal to
            ``total_pacgum``, False otherwise.
        """
        return self.pacgum_eaten >= self.total_pacgum
