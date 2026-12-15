# Installed modules
import pygame

# Local modules
from ...assets import AssetsLoader
from ..game import Game
from ..screen import ScreenAction
from .overlay_menu import OverlayMenu


class Pause(OverlayMenu):
    """Overlay menu shown while the game is paused.

    Offers returning to the main menu, resuming, or quitting. Pressing
    Escape also resumes the game, and Ctrl + T opens the dev mode.
    """
    # Title
    TITLE_TEXT = "PAUSE"

    # Options
    OPTIONS = (("Menu", ScreenAction.MAIN_MENU),
               ("Resume", ScreenAction.RESUME),
               ("Quit", ScreenAction.QUIT))

    # Hint
    HINT_TEXT = "CTRL+T  DEV MODE"

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, screen_w: int, screen_h: int,
                 assets: AssetsLoader, game: Game) -> None:
        """Create the pause menu and render the dev mode hint.

        Args:
            screen_w: Width in pixels of the target surface.
            screen_h: Height in pixels of the target surface.
            assets: Loader providing the fonts.
            game: The paused game, drawn behind the menu.
        """
        super().__init__(screen_w, screen_h, assets, game)
        self._hint = self.text_font.render(self.HINT_TEXT, True,
                                           self.TEXT_COLOR)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Resume on Escape, open dev mode on Ctrl + T, else delegate.

        Args:
            event: The pygame event to process.

        Returns:
            ``ScreenAction.RESUME`` if Escape was pressed,
            ``ScreenAction.DEV_MODE`` if Ctrl + T was pressed, otherwise
            the action returned by the parent overlay menu.
        """
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return ScreenAction.RESUME
            if event.key == pygame.K_t and event.mod & pygame.KMOD_CTRL:
                return ScreenAction.DEV_MODE
        return super().handle_event(event)

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def _draw_content(self, surface: pygame.Surface) -> None:
        """Draw the dev mode hint, then the regular menu buttons.

        Args:
            surface: Surface to draw on.
        """
        surface.blit(self._hint, self._hint.get_rect(
            center=(self.panel.centerx,
                    self.panel.centery + self.CENTER_OFFSET)))
        super()._draw_content(surface)
