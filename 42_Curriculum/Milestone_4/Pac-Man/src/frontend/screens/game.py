# Built-in modules
import random

# Installed modules
import pygame

from ...backend import (
    CellRole,
    Cheat,
    CheatCodes,
    Collectibles,
    CollectibleType,
    DevLog,
    Dir,
    Fruit,
    Ghost,
    GhostState,
    GhostStyle,
    Level,
    Player,
    PlayerState,
    TileMap,
)
from ...constants import TILE_PX
from ...validation import GameConfig
from ..assets import AssetsLoader
from ..renderers import (
    CollectiblesRenderer,
    GhostRenderer,
    HudRenderer,
    MazeRenderer,
    PlayerRenderer,
)

# Local modules
from .screen import Screen, ScreenAction


class Game(Screen):
    """Game screen that will run all the core pac-man logic."""
    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader, config: GameConfig,
                 highscore: int, dev_log: DevLog, cheats: CheatCodes) -> None:
        super().__init__(assets, dev_log)
        self.config = config
        self.assets = assets

        # Renderers
        self.maze_renderer = MazeRenderer(assets)
        self.coll_renderer = CollectiblesRenderer(assets)
        self.player_renderer = PlayerRenderer(assets)
        self.ghost_renderer = GhostRenderer(assets)
        self.hud_renderer = HudRenderer(assets)

        # Game data
        self.last_level = config.total_levels
        self.current_level = 1
        self.lives = config.lives
        self.score = 0
        self.highscore = highscore
        self.fruits_collected: list[Fruit] = []
        self.cheats = cheats

        # Level
        self.level = Level(self.current_level)

        # Objects
        self.rng = random.Random()
        self.player = self.init_player()
        self.ghosts = self.init_ghosts()

        # Collectibles
        self.collectibles = Collectibles(self.level.grid,
                                         self.config)

    def init_player(self) -> Player:
        """Create the player at the level's spawn tile.

        Place the player at the center of the tile
        converted to integer pixel coordinates.

        Returns:
            A new ``Player`` positioned at the spawn tile center.
        """
        col, row = CellRole.PLAYER_SPAWN.value
        return Player(((col + 0.5) * TILE_PX,
                       (row + 0.5) * TILE_PX))

    def init_ghosts(self) -> list[Ghost]:
        """Create the four ghosts, each at its spawn cell with its style.

        Pairs ``CellRole.ghost_spawns()`` with ``GhostStyle`` in order:
        Blinky hunts, Pinky ambushes, Inky wanders and Clyde is shy.

        Returns:
            A new ``Ghost`` for every spawn cell, all sharing the
            game's random generator.
        """
        return [Ghost(home, self.rng, style)
                for home, style in
                zip(CellRole.ghost_spawns(), GhostStyle)]

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Handle a pygame event and return the resulting screen action.

        On a key press, return ``ScreenAction.PAUSE`` for the Escape key.
        Otherwise, if the player has no current direction
        (``Dir.NONE``), set the direction from the pressed key.
        Events that are not key presses are ignored.

        Args:
            event: The pygame event to handle.

        Returns:
            ``ScreenAction.PAUSE`` if Escape was pressed, otherwise
            ``ScreenAction.NONE``.
        """
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return ScreenAction.PAUSE

            self._handle_player_input(event.key)
            if event.key == pygame.K_SPACE:
                self._dig()
        return ScreenAction.NONE

    def _handle_player_input(self, key: int) -> None:
        """Steer the player, or buffer the turn if it is already moving.

        If direction is the same as player's current direction, dont do
        anything.

        Args:
            key: The pygame key code of the pressed key.
        """
        direction = self._direction_from_key(key)
        if direction is None or direction == self.player.direction:
            return
        if self.player.direction == Dir.NONE:
            self.player.direction = direction
            self.player.view_direction = direction
        else:
            self.player.buffer_direction = direction

    def _dig(self) -> None:
        """Break the wall the player is facing, while PACMINER is active.

        Uses the cell under the player and ``view_direction``, so it works
        both while moving and when stopped against a wall. The outer border
        never breaks.
        """
        if not self.cheats.is_active(Cheat.PACMINER):
            return
        elif self.player.state is PlayerState.DEAD:
            return
        col, row = TileMap.pixel_to_tile(self.player.pos_x,
                                         self.player.pos_y)
        self.level.break_wall(col, row, self.player.view_direction)

    def _direction_from_key(self, key: int) -> Dir | None:
        """Return the direction a key stands for, or None if it isn't one."""
        if key in self.UP_KEYS:
            return Dir.UP
        if key in self.DOWN_KEYS:
            return Dir.DOWN
        if key in self.LEFT_KEYS:
            return Dir.LEFT
        if key in self.RIGHT_KEYS:
            return Dir.RIGHT
        return None

    def _advance_level(self) -> ScreenAction:
        """Go to the next level, or win if the last one was just cleared.

        If ``current_level`` is already the last level, leave the state
        unchanged. Otherwise, increment ``current_level``, load a new
        ``Level`` and ``Collectibles``, recreate the ghosts, and respawn
        the player at ``CellRole.PLAYER_SPAWN``.

        Returns:
            ``ScreenAction.WIN`` if ``current_level`` is at or beyond
            ``last_level``, otherwise ``ScreenAction.NONE``.
        """
        if self.current_level >= self.last_level:
            return ScreenAction.WIN
        self.current_level += 1
        self.level = Level(self.current_level)
        self.ghosts = self.init_ghosts()
        self.collectibles = Collectibles(self.level.grid, self.config)
        self.player.respawn(CellRole.PLAYER_SPAWN.value)
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float) -> ScreenAction:
        """Advance the player, the ghosts and the level by one time step,
        then check for ghost collisions.

        Update the player first: move it, collect the pacgums at the cells
        it reached and handle its death. Then update the level and return
        its outcome.

        Args:
            dt: Time elapsed since the previous update (assumed to be in
                seconds).

        Returns:
            ``ScreenAction.GAME_OVER`` if the level time has run out or no
            lives are left; the value returned by ``_advance_level`` once
            all pacgums have been eaten; otherwise ``ScreenAction.NONE``.
        """
        action = self._apply_one_shots()
        if action is not ScreenAction.NONE:
            return action
        self._update_player(dt)
        self._update_ghosts(dt)
        self._check_collisions()
        self._update_collectibles(dt)
        return self._update_level(dt)

    def _update_player(self, dt: float) -> None:
        """Update the player, collect what it reaches and handle its death.

        Move the player, collect the collectibles at the cells it reached,
        and lose a life once its death has finished.

        Args:
            dt: Time elapsed since the previous update (assumed to be in
                seconds).
        """
        zoom = self.cheats.is_active(Cheat.ZOOMZOOM)
        self.player.update(dt, self.level, zoom)
        self._collect_reached_cells()

        if self.player.finish_dead():
            self._lose_life()

    def _update_ghosts(self, dt: float) -> None:
        """Update the ghosts.

        Move the ghosts chasing the current position of pac-man at each
        intersection.
        If pac-man death animation is on or Cheat.FREEZEUP is active the
        ghosts don't move but their fear still counts down.
        """
        if self.player.state is PlayerState.DEAD:
            return
        if self.cheats.is_active(Cheat.FREEZEUP):
            for ghost in self.ghosts:
                ghost.update_fear(dt)
            return
        player_cell = TileMap.pixel_to_tile(self.player.pos_x,
                                            self.player.pos_y)
        for ghost in self.ghosts:
            chase = ghost.chase_cell(player_cell, self.player.direction)
            ghost.update(dt, self.level, chase)

    def _check_collisions(self) -> None:
        """Resolve every ghost touching the player this frame.

        What happens depends on the ghost's state:
        CHASING: the player dies (unless IMMORTAL is on) and the check stops.
        FRIGHTENED: the ghost is eaten and ``ghost_points`` are added to the
        score. The check goes on, so more ghosts can be eaten.
        EATEN: nothing, eyes are harmless.

        Does nothing while the player is already dead, so a ghost that stays
        on top of pac-man during the death animation does not kill it again.
        """
        if self.player.state is PlayerState.DEAD:
            return
        for ghost in self.ghosts:
            if ghost.touches(self.player.pos_x, self.player.pos_y):
                if ghost.state is GhostState.FRIGHTENED:
                    ghost.eat()
                    self.score += self.config.ghost_points
                elif ghost.state is GhostState.CHASING:
                    if self.cheats.is_active(Cheat.IMMORTAL):
                        continue
                    self.player.die()
                    return

    def _update_collectibles(self, dt: float) -> None:
        """Advance the collectibles by one time step.

        Args:
            dt: Time elapsed since the previous update (assumed to be in
                seconds).
        """
        self.collectibles.update(dt)

    def _update_level(self, dt: float) -> ScreenAction:
        """Update the level and report whether the screen must change.

        Args:
            dt (float): Time elapsed since the previous update.

        Returns:
            ScreenAction: ``ScreenAction.GAME_OVER`` if the level time has
                run out or no lives are left; the value returned by
                ``_advance_level`` if all pacgums have been eaten;
                otherwise ``ScreenAction.NONE``.
        """
        self.level.update(dt)

        if self.level.time_left <= 0 or self.lives <= 0:
            return ScreenAction.GAME_OVER
        elif self.collectibles.is_level_cleared():
            return self._advance_level()
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the whole game screen onto a surface.

        Elements are drawn back to front: the level first, then the
        player, then the HUD, so the HUD is never hidden behind the maze
        or the player.

        Args:
            surface: Surface to draw onto.
        """
        """Draw all things nee"""
        self._draw_level(surface)
        self._display_collectibles(surface)
        self._draw_player(surface)
        self._draw_ghosts(surface)
        self._draw_hub(surface)

    def _draw_level(self, surface: pygame.Surface) -> None:
        """Draw the level maze on the window"""
        self.maze_renderer.display_maze(surface, self.level.grid)

    def _display_collectibles(self, surface: pygame.Surface) -> None:
        """Draw the collectibles of the level on the window"""
        self.coll_renderer.display_collectibles(surface,
                                                self.collectibles,
                                                self.current_level)

    def _draw_player(self, surface: pygame.Surface) -> None:
        """Draw the player at its current position on the window"""
        self.player_renderer.display_player(surface, self.player)

    def _draw_ghosts(self, surface: pygame.Surface) -> None:
        """Draw the ghosts at their current position on the window."""
        _, flashes = Ghost.frightened_settings(self.current_level)
        self.ghost_renderer.display_ghosts(surface, self.ghosts, flashes)

    def _draw_hub(self, surface: pygame.Surface) -> None:
        """Draw the hub on the window"""
        self.hud_renderer.display_hud(surface, self.lives,
                                      self.fruits_collected,
                                      self.score, self.highscore,
                                      self.level.time_left,
                                      self.current_level, self.last_level)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _collect_reached_cells(self) -> None:
        """Eat the collectible at each cell in ``player.cells_reached``.

        Add the points of each collectible to the score. Eating a super
        pacgum frightens every ghost. Eating a fruit adds the current
        level's fruit to ``fruits_collected``.
        """
        level = self.current_level

        for cell in self.player.cells_reached:
            points, kind = self.collectibles.eat(cell, level)
            self.score += points

            match kind:
                case CollectibleType.SUPER_PACGUM:
                    self._frighten_ghosts()
                case CollectibleType.FRUIT:
                    fruit, _ = self.collectibles.fruit_for_level(level)
                    self.fruits_collected.append(fruit)

    def _lose_life(self) -> None:
        """Remove one life and restart the round if lives remain.

        If any lives are left, respawn the player at
        ``CellRole.PLAYER_SPAWN`` and recreate the ghosts.
        """
        self.lives -= 1

        if self.lives > 0:
            self.player.respawn(CellRole.PLAYER_SPAWN.value)
            self.ghosts = self.init_ghosts()

    def _apply_one_shots(self) -> ScreenAction:
        """Apply every one-shot cheat typed since the last frame.

        Returns:
            ``ScreenAction.WIN`` if SKIPZONE was used on the last level,
            otherwise ``ScreenAction.NONE``.
        """
        for cheat in self.cheats.take_pending():
            match cheat:
                case Cheat.MORELIFE:
                    self.lives += 1
                case Cheat.SUPERPAC:
                    self._frighten_ghosts()
                case Cheat.SKIPZONE:
                    action = self._advance_level()
                    if action is not ScreenAction.NONE:
                        return action
        return ScreenAction.NONE

    def _frighten_ghosts(self) -> None:
        """Frighten every ghost for the current level's duration.

        Used by super-pacgums and the SUPERPAC cheat. Eaten ghosts are not
        affected (see ``Ghost.frighten``).
        """
        seconds, _ = Ghost.frightened_settings(self.current_level)
        for ghost in self.ghosts:
            ghost.frighten(seconds)
