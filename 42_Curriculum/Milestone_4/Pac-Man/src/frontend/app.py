# Built-in modules
import time
from pathlib import Path

# Installed modules
import pygame

# Local modules
from .assets import AssetsLoader
from .cheats_panel import CheatsPanel
from .crt_filter import CrtFilter
from .log_panel import LogInput, LogPanel
from ..validation import GameConfig
from ..exceptions import HighScoreError
from ..constants import ARCADE_HEIGHT, ARCADE_WIDTH
from ..backend import CheatCodes, DevLog, Highscores, LogKind

from .screens import (
    EndMenu,
    Game,
    GameOver,
    HighscoresTable,
    Instructions,
    MainMenu,
    Pause,
    Screen,
    ScreenAction,
    Win,
)


class App:
    """Pygame window that plays the game and handles user input.

    The window shows a fixed-height canvas split into three areas: the dev
    log on the left, the arcade in the middle and the cheat info panel on
    the right. The canvas is scaled to fit the window.

    Attributes:
        game_config: Configuration of game extracted from config.json.
        screen: Pygame window to hold the drawings.
        arcade_screen: Surface the current screen draws on, scaled into
            the arcade area of the canvas.
        cheat_info_screen: Surface for the cheat info panel, drawn in the
            side area of the canvas.
        canvas: Surface ``CANVAS_H`` tall and ``canvas_w`` wide, where all
            areas are drawn before being scaled to the window.
        canvas_w: Width of the canvas surface.
        canvas_size: Size the canvas is scaled to, to fit the window.
        log_rect: Rect for the log area, in canvas coordinates.
        arcade_rect: Rect for the arcade area, in canvas coordinates.
        side_rect: Rect for the side area, in canvas coordinates.
        assets: Loader holding every font, sprite and sound.
        dev_log: Warnings, messages and the input line of the dev log.
        cheats: Cheat code lookup and the toggles currently active.
        log_panel: Draws the dev log on the left side of the canvas.
        highscores: Persistent highscore table, loaded at startup.
        main_menu: Main menu window to return to.
        current_screen: Current menu or window to be displayed.
        game: Running game, or None when no game is in progress.
        running: False once the main loop must stop.
        on_dev_mode: True while dev mode is open and keys go to the log.
    """
    # Canvas
    CANVAS_H = 1080
    LOG_GAP = 16
    ARCADE_W = int(ARCADE_WIDTH * CANVAS_H / ARCADE_HEIGHT)
    ARCADE_DIM = 60

    # Display
    FPS = 60
    FRAME_TIME = 1 / FPS
    MAX_DT = 0.05
    BACKGROUND = (12, 14, 16)
    INFO_COLOR = (12, 14, 16)

    # Screens
    ENDMENUS: dict[ScreenAction, type[EndMenu]] = {
        ScreenAction.GAME_OVER: GameOver,
        ScreenAction.WIN: Win,
    }

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, game_config: GameConfig,
                 dev_log: DevLog) -> None:
        """Open the window, load the assets and the highscores.

        Args:
            game_config: Configuration of the game.
            dev_log: Dev log that receives warnings and messages.
        """
        AssetsLoader.validate_assets()
        self.game_config = game_config

        # Window and drawing surfaces
        pygame.init()
        self.screen = self._create_window()

        # Set by ``_build_canvas``, which also runs on every resize.
        self.canvas_w: int
        self.canvas: pygame.Surface
        self.canvas_size: tuple[int, int]
        self.log_rect: pygame.Rect
        self.arcade_rect: pygame.Rect
        self.side_rect: pygame.Rect
        self._build_canvas()
        self.crt_filter = CrtFilter(self.arcade_rect.size)

        self.arcade_screen = pygame.Surface((ARCADE_WIDTH, ARCADE_HEIGHT))

        # Assets
        self.assets = AssetsLoader()
        self.assets.load()

        # Dev tools
        self.dev_log = dev_log
        self.cheats = CheatCodes()
        self.log_panel = LogPanel(self.assets, self.dev_log)
        self.cheat_panel = CheatsPanel(self.assets)
        self.on_dev_mode = False

        # Game state
        self.highscores = self._load_highscores()
        self.main_menu: Screen = MainMenu(self.assets)
        self.current_screen: Screen = self.main_menu
        self.game: Game | None = None
        self.running = True

    # ------------------------------------------------------------------
    # Window and Canvas
    # ------------------------------------------------------------------
    @staticmethod
    def _create_window() -> pygame.Surface:
        """Open the full screen window, set its title and hide the cursor.

        Returns:
            The window surface.
        """
        pygame.display.set_caption("Pac-Man")
        pygame.mouse.set_visible(False)
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

    def _build_canvas(self) -> None:
        """Size the canvas to the window ratio and split it into areas.

        Called at startup and on every resize so the arcade always fills the
        window height and the side panels absorb the extra width. Do nothing
        if the window has no area (for example when it is minimized), so the
        previous layout is kept.
        """
        win_w, win_h = self.screen.get_size()
        if win_w <= 0 or win_h <= 0:
            return

        self.canvas_w = max(int(win_w / win_h * self.CANVAS_H),
                            self.ARCADE_W)
        self.canvas = pygame.Surface((self.canvas_w, self.CANVAS_H))
        self.log_rect, self.arcade_rect, self.side_rect = \
            self._compute_layout()
        self.canvas_size = self._compute_canvas_size()

    def _compute_layout(self) -> tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
        """Split the canvas into the log, arcade and side areas.

        The arcade keeps its ratio and fills the canvas height. The log and
        side panels share the space left on each side.

        Returns:
            The log, arcade and side rects, in canvas coordinates.
        """
        arcade_x = (self.canvas_w - self.ARCADE_W) // 2

        arcade = pygame.Rect(arcade_x, 0, self.ARCADE_W, self.CANVAS_H)
        log = pygame.Rect(0, 0, arcade.left - self.LOG_GAP, self.CANVAS_H)
        side = pygame.Rect(arcade.right, 0, self.canvas_w - arcade.right,
                           self.CANVAS_H)
        return log, arcade, side

    def _compute_canvas_size(self) -> tuple[int, int]:
        """Return the canvas size scaled to fit the window.

        Returns:
            The ``(width, height)`` in px, keeping the canvas ratio.
        """
        win_w, win_h = self.screen.get_size()
        factor = min(win_w / self.canvas_w, win_h / self.CANVAS_H)
        return int(self.canvas_w * factor), int(self.CANVAS_H * factor)

    # ------------------------------------------------------------------
    # Main Loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        """Run the main loop until the window is closed.

        Measure the time between frames with ``time.perf_counter`` and pass
        it to the screens in seconds, clamped to ``MAX_DT`` so a long stall
        (for example while dragging the window) does not make the game jump
        ahead. Sleep at the end of each frame to hold ``FPS``.
        """
        last = time.perf_counter()
        while self.running:
            frame_start = time.perf_counter()
            dt = min(frame_start - last, self.MAX_DT)
            last = frame_start

            self._run_frame(dt)
            self._wait_for_next_frame(frame_start)
        pygame.quit()

    def _run_frame(self, dt: float) -> None:
        """Run one frame: events, update, screen switch and drawing.

        Args:
            dt: Time elapsed since the previous frame, in seconds.
        """
        action = self._handle_events()

        if action is ScreenAction.NONE:
            action = self.current_screen.update(dt)
        self._switch(action)
        self._draw()

    def _wait_for_next_frame(self, frame_start: float) -> None:
        """Sleep for what is left of the frame to hold ``FPS``.

        Args:
            frame_start: ``time.perf_counter`` value at the frame start.
        """
        remaining = self.FRAME_TIME - (time.perf_counter() - frame_start)
        if remaining > 0:
            time.sleep(remaining)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def _handle_events(self) -> ScreenAction:
        """Forward events to the current screen.

        Window events (quit, resize) are handled here. In dev mode every
        event goes to the dev log and the current screen gets none.

        Returns:
            The first action a screen asked for, or NONE.
        """
        action = ScreenAction.NONE
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE:
                self._build_canvas()

            if self.on_dev_mode:
                self._handle_dev_input(event)
                continue

            result = self.current_screen.handle_event(event)
            if action is ScreenAction.NONE:
                action = result
        return action

    def _handle_dev_input(self, event: pygame.event.Event) -> None:
        """Pass an event to the log panel and act on what it asks.

        Args:
            event: Event to forward to the log panel.
        """
        match self.log_panel.handle_event(event):
            case LogInput.CLOSE:
                self.dev_log.text = ""
                self.on_dev_mode = False
            case LogInput.SUBMIT:
                self.dev_log.process(self.cheats)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def _draw(self) -> None:
        """Draw every area into the canvas and fit it to the window."""
        self.screen.fill((0, 0, 0))
        self.canvas.fill((0, 0, 0))

        self.log_panel.draw(self.canvas, self.log_rect, self.on_dev_mode)
        self.cheat_panel.draw(self.canvas, self.side_rect, self.on_dev_mode)

        self._draw_arcade()
        self._present()

    def _draw_arcade(self) -> None:
        """Draw the current screen into the arcade area of the canvas.

        The arcade is dimmed while dev mode is open. The CRT filter is drawn
        on top unless ``retro_shader`` is off.
        """
        self.arcade_screen.fill(self.BACKGROUND)
        self.current_screen.draw(self.arcade_screen)

        if self.on_dev_mode:
            dim = self.ARCADE_DIM
            self.arcade_screen.fill((dim, dim, dim),
                                    special_flags=pygame.BLEND_RGB_MULT)

        arcade = pygame.transform.scale(self.arcade_screen,
                                        self.arcade_rect.size)
        self.canvas.blit(arcade, self.arcade_rect)
        if self.game_config.retro_shader:
            self.crt_filter.apply(self.canvas, self.arcade_rect.topleft)

    def _present(self) -> None:
        """Scale the canvas to the window, center it and show the frame."""
        scaled = pygame.transform.scale(self.canvas, self.canvas_size)
        self.screen.blit(scaled,
                         scaled.get_rect(
                             center=self.screen.get_rect().center))
        pygame.display.flip()

    # ------------------------------------------------------------------
    # Screen Switching
    # ------------------------------------------------------------------
    def _switch(self, action: ScreenAction) -> None:
        """Change the current screen according to the action.

        Actions without a case below are ignored.

        Args:
            action: Action requested by a screen.
        """
        match action:
            case ScreenAction.QUIT:
                self.running = False
            case ScreenAction.BACK | ScreenAction.MAIN_MENU:
                self._show_main_menu()
            case ScreenAction.START_GAME:
                self._start_game()
            case ScreenAction.HIGHSCORES:
                self._show_highscores()
            case ScreenAction.INSTRUCTIONS:
                self._show_instructions()
            case ScreenAction.PAUSE:
                self._show_pause()
            case ScreenAction.GAME_OVER | ScreenAction.WIN:
                self._show_end_menu(action)
            case ScreenAction.NAME_SUBMITTED:
                self._insert_high_score()
            case ScreenAction.DEV_MODE:
                self.on_dev_mode = True
            case ScreenAction.RESUME:
                self._resume()

    def _show_main_menu(self) -> None:
        """Drop the current game and go back to the main menu."""
        self.game = None
        self.current_screen = self.main_menu

    def _start_game(self) -> None:
        """Create a new game and make it the current screen."""
        self.cheats.reset()
        self.game = Game(self.assets, self.game_config,
                         self.highscores.get_high_score(),
                         self.dev_log, self.cheats)
        self.current_screen = self.game

    def _show_highscores(self) -> None:
        """Show the highscore table."""
        self.current_screen = HighscoresTable(self.assets,
                                              self.highscores)

    def _show_instructions(self) -> None:
        """Show the instructions screen."""
        self.current_screen = Instructions(self.assets)

    def _show_pause(self) -> None:
        """Open the pause menu over the running game.

        Do nothing if there is no game in progress.
        """
        if self.game is None:
            return
        self.current_screen = Pause(ARCADE_WIDTH, ARCADE_HEIGHT, self.assets,
                                    self.game)

    def _show_end_menu(self, action: ScreenAction) -> None:
        """Open the game over or win menu over the finished game.

        Do nothing if there is no game in progress.

        Args:
            action: ``ScreenAction.GAME_OVER`` or ``ScreenAction.WIN``,
                selecting the menu from ``ENDMENUS``.
        """
        if self.game is None:
            return
        menu = self.ENDMENUS[action]
        is_highscore = self.highscores.is_highscore(self.game.score)
        self.current_screen = menu(ARCADE_WIDTH, ARCADE_HEIGHT, self.assets,
                                   self.game, is_highscore)

    def _resume(self) -> None:
        """Close the pause menu and go back to the game.

        Do nothing if there is no game in progress.
        """
        if self.game is not None:
            self.current_screen = self.game

    # ------------------------------------------------------------------
    # Highscores
    # ------------------------------------------------------------------
    def _load_highscores(self) -> Highscores:
        """Load the highscore table; on failure warn in the dev log.

        Returns:
            The highscore table, empty or partial if loading failed.
        """
        highscores = Highscores(Path(self.game_config.highscore_file_name))
        try:
            highscores.load()
        except HighScoreError as e:
            self.dev_log.add(str(e), LogKind.WARNING)
        return highscores

    def _save_highscores(self) -> None:
        """Save the highscore table. On failure warn and keep playing.

        The error is shown in the dev log, so the game never crashes over
        a file it cannot write.
        """
        try:
            self.highscores.save()
        except HighScoreError as e:
            self.dev_log.add(str(e), LogKind.WARNING)

    def _insert_high_score(self) -> None:
        """Insert the finished game's score into the table and save it.

        Do nothing unless the current screen is an end menu.
        """
        screen = self.current_screen
        if not isinstance(screen, EndMenu):
            return

        self.highscores.insert(screen.name, screen.game.score)
        self._save_highscores()
