# Built-in modules
import math

# Installed modules
import pygame
from pydantic import ValidationError

# Local modules
from ....validation import HighscoreEntry
from ...assets import AssetsLoader
from ..game import Game
from ..screen import ScreenAction
from .overlay_menu import OverlayMenu


class EndMenu(OverlayMenu):
    """Base overlay shown when a game ends, with optional name entry.

    If the score is a highscore, the menu first shows a "NEW HIGHSCORE"
    label, the score and a text input for the player's name. Once the name
    is submitted (or skipped), it falls back to the regular overlay menu
    options.

    Attributes:
        is_highscore: Whether the player still has to be offered name
            entry. Set to False once the entry step is finished.
        entering_name: Whether the name input is currently displayed.
        name: Name typed so far, at most ``MAX_NAME_LEN`` characters.
        shake_start: Tick (ms) when the current shake began, or None
            when the input box is not shaking.
    """
    # Name rules
    MAX_NAME_LEN = 10

    # Texts
    HIGHSCORE_TEXT = "NEW HIGHSCORE !!"
    INPUT_TEXT = "ENTER NAME:"
    LABEL_GAP = 4

    # Input box
    INPUT_BOX_WIDTH = 180
    INPUT_BOX_HEIGHT = 35
    INPUT_BORDER_WIDTH = 3
    INPUT_RADIUS = 6
    INPUT_BG_COLOR = (0, 0, 0)

    # Cursor
    CURSOR_BLINK_MS = 500

    # Shake
    SHAKE_DURATION_MS = 300
    SHAKE_AMPLITUDE_PX = 8
    SHAKE_FREQUENCY = 0.05  # radians per millisecond

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, screen_w: int, screen_h: int,
                 assets: AssetsLoader, game: Game,
                 is_highscore: bool) -> None:
        """Create the menu and render its fixed labels.

        Args:
            screen_w: Width in pixels of the target surface.
            screen_h: Height in pixels of the target surface.
            assets: Loader providing the fonts.
            game: The finished game, used for its score.
            is_highscore: Whether the score earns a name entry step.
        """
        super().__init__(screen_w, screen_h, assets, game)
        self.is_highscore = is_highscore
        self.entering_name = is_highscore
        self.name = ""
        self.shake_start: int | None = None

        # The highscore label always uses the shared yellow, even when the
        # headline of the subclass is red or green.
        self._highscore_label = self.button_font.render(
            self.HIGHSCORE_TEXT, True, self.TITLE_COLOR)
        self._input_label = self.button_font.render(
            self.INPUT_TEXT, True, self.SELECTED_COLOR)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Process an event, editing the name or delegating to the menu.

        While entering a name, only ``KEYDOWN`` events are handled:
        Backspace deletes the last character, Enter submits, and
        printable ASCII characters are appended up to ``MAX_NAME_LEN``.
        Otherwise the event goes to the parent overlay menu.

        Args:
            event: The pygame event to process.

        Returns:
            ``ScreenAction.NAME_SUBMITTED`` when a valid name is
            submitted, the parent menu's action when not entering a
            name, or ``ScreenAction.NONE`` if no screen change is
            requested.
        """
        if not self.entering_name:
            return super().handle_event(event)
        if event.type != pygame.KEYDOWN:
            return ScreenAction.NONE
        if event.key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        elif event.key == pygame.K_RETURN:
            return self._submit()
        elif (
            len(self.name) < self.MAX_NAME_LEN
            and event.unicode
            and event.unicode.isascii()
            and event.unicode.isprintable()
        ):
            self.name += event.unicode
        return ScreenAction.NONE

    def _submit(self) -> ScreenAction:
        """Validate the typed name and leave name-entry mode.

        A non-empty invalid name is cleared and entry continues. An
        empty name ends entry without saving anything.

        Returns:
            ``ScreenAction.NAME_SUBMITTED`` if a valid name was
            entered, otherwise ``ScreenAction.NONE``.
        """
        if self.name and not self._is_valid():
            self.name = ""
            self.shake_start = pygame.time.get_ticks()
            return ScreenAction.NONE
        self.entering_name = False
        self.is_highscore = False
        if self.name:
            return ScreenAction.NAME_SUBMITTED
        return ScreenAction.NONE

    def _is_valid(self) -> bool:
        """Check the name and game score against ``HighscoreEntry``.

        Returns:
            True if a ``HighscoreEntry`` can be built from the current
            name and score, False if validation fails.
        """
        try:
            HighscoreEntry(name=self.name, score=self.game.score)
        except ValidationError:
            return False
        return True

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def _draw_content(self, surface: pygame.Surface) -> None:
        """Draw the name input, or the regular menu once entry is done.

        Args:
            surface: Surface to draw on.
        """
        if self.entering_name:
            self._draw_input(surface)
        else:
            super()._draw_content(surface)

    def _draw_input(self, surface: pygame.Surface) -> None:
        """Draw the highscore header and the name input box.

        The box sits at the bottom of the panel. Only the box and its
        text shake, the labels stay on the unshaken position.

        Args:
            surface: Surface to draw on.
        """
        base = pygame.Rect(0, 0, self.INPUT_BOX_WIDTH, self.INPUT_BOX_HEIGHT)
        base.midbottom = (self.panel.centerx + self.BUTTON_GAP,
                          self.panel.bottom - self.BUTTON_GAP)
        box = base.move(self._shake_offset(), 0)

        self._draw_header(surface)
        surface.blit(self._input_label, self._input_label.get_rect(
            midright=(base.left - self.LABEL_GAP, base.centery)))
        self._draw_box(surface, box)
        self._draw_text(surface, box)

    def _draw_header(self, surface: pygame.Surface) -> None:
        """Draw the highscore label with the final score below it.

        Args:
            surface: Surface to draw on.
        """
        label_rect = self._highscore_label.get_rect(
            center=(self.panel.centerx,
                    self.panel.centery + self.CENTER_OFFSET))
        surface.blit(self._highscore_label, label_rect)

        score = self.button_font.render(str(self.game.score), True,
                                        self.ACCENT_COLOR)
        surface.blit(score, score.get_rect(
            midtop=(self.panel.centerx, label_rect.bottom + self.LABEL_GAP)))

    def _draw_box(self, surface: pygame.Surface, box: pygame.Rect) -> None:
        """Draw the filled input box and its rounded border.

        Args:
            surface: Surface to draw on.
            box: Rectangle of the input box, shake offset included.
        """
        pygame.draw.rect(surface, self.INPUT_BG_COLOR, box,
                         border_radius=self.INPUT_RADIUS)
        pygame.draw.rect(surface, self.SELECTED_COLOR, box,
                         width=self.INPUT_BORDER_WIDTH,
                         border_radius=self.INPUT_RADIUS)

    def _draw_text(self, surface: pygame.Surface, box: pygame.Rect) -> None:
        """Draw the typed name and the blinking cursor inside the box.

        Args:
            surface: Surface to draw on.
            box: Rectangle of the input box, shake offset included.
        """
        text = self.text_font.render(self.name, True, self.SELECTED_COLOR)
        text_rect = text.get_rect(center=box.center)
        surface.blit(text, text_rect)

        if pygame.time.get_ticks() // self.CURSOR_BLINK_MS % 2 == 0:
            cursor = pygame.Rect(0, 0, 2, text.get_height() - 6)
            cursor.midleft = (text_rect.right + 2, box.centery)
            pygame.draw.rect(surface, self.SELECTED_COLOR, cursor)

    # ------------------------------------------------------------------
    # Shake effect
    # ------------------------------------------------------------------
    def _shake_offset(self) -> int:
        """Return the current horizontal shake offset in pixels.

        The offset oscillates and fades out over ``SHAKE_DURATION_MS``.
        Resets ``shake_start`` once the shake has finished.

        Returns:
            Horizontal offset in pixels, or 0 when not shaking.
        """
        if self.shake_start is None:
            return 0
        elapsed = pygame.time.get_ticks() - self.shake_start
        if elapsed >= self.SHAKE_DURATION_MS:
            self.shake_start = None
            return 0
        fade = 1 - elapsed / self.SHAKE_DURATION_MS
        return int(self.SHAKE_AMPLITUDE_PX * fade
                   * math.sin(elapsed * self.SHAKE_FREQUENCY))


class GameOver(EndMenu):
    """Overlay menu shown when the player loses.

    Offers returning to the main menu, retrying, or quitting.
    """
    # Title
    TITLE_TEXT = "GAME OVER"
    HEADLINE_COLOR = (255, 40, 40)
    HEADLINE_SHADOW = (90, 0, 0)

    # Options
    OPTIONS = (("Menu", ScreenAction.MAIN_MENU),
               ("Retry", ScreenAction.START_GAME),
               ("Quit", ScreenAction.QUIT))


class Win(EndMenu):
    """Overlay menu shown when the player wins.

    Offers returning to the main menu, playing again, or quitting.
    """
    # Title
    TITLE_TEXT = "VICTORY"
    HEADLINE_COLOR = (60, 255, 110)
    HEADLINE_SHADOW = (0, 80, 30)

    # Options
    OPTIONS = (("Menu", ScreenAction.MAIN_MENU),
               ("Play again", ScreenAction.START_GAME),
               ("Quit", ScreenAction.QUIT))
