# Installed modules
import pygame


# Local modules
from .screen import Screen, ScreenAction
from ..assets import AssetsLoader


class MainMenu(Screen):
    """Main menu screen shown at game start.

    Attributes:
        options: Menu entries as (label, action) pairs, in display order.
        selected: Index of the currently highlighted option.
    """
    # Keys
    UP_KEYS = (pygame.K_UP, pygame.K_w)
    DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)

    # Title panel
    TITLE_COLOR = (255, 255, 0)
    TITLE_SHADOW = (120, 100, 0)
    TITLE_Y = 0.20              # panel centre height, fraction of the screen
    PANEL_SIZE = (600, 280)     # (width, height) in pixels

    # Fonts
    TITLE_FONT = "SNOWBELL"
    SUBTITLE_FONT = "SNOWBELL"

    # Title text
    TITLE_LABEL = "PAC-MAN"
    TITLE_FONT_SIZE = 80
    TITLE_SHADOW_OFFSET = 6
    TITLE_TEXT_Y = 0.38         # text centre, fraction of the panel height

    # Subtitle
    SUBTITLE_LABEL = "Daniel & Martin"
    SUBTITLE_FONT_SIZE = 32
    SUBTITLE_TEXT_Y = 0.68      # text centre, fraction of the panel height

    # Options
    OPTIONS_Y = 0.55          # first option height, fraction of the screen
    LINE_HEIGHT = Screen.BUTTON_FONT_SIZE + 50
    BUTTON_SIZE = (350, 60)

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader) -> None:
        """Create the menu with its options and the first one selected.

        Args:
            assets: Loader providing the fonts.
        """
        super().__init__(assets)
        self.options: tuple[tuple[str, ScreenAction], ...] = (
            ("Start", ScreenAction.START_GAME),
            ("Highscores", ScreenAction.HIGHSCORES),
            ("Instructions", ScreenAction.INSTRUCTIONS),
            ("Exit", ScreenAction.QUIT))
        self.selected: int = 0

        # Logo Setup
        big = assets.get_font(self.TITLE_FONT, self.TITLE_FONT_SIZE)
        small = assets.get_font(self.SUBTITLE_FONT, self.SUBTITLE_FONT_SIZE)
        self._title = big.render(self.TITLE_LABEL, True, self.TITLE_COLOR)
        self._title_shadow = big.render(self.TITLE_LABEL, True,
                                        self.TITLE_SHADOW)
        self._subtitle = small.render(self.SUBTITLE_LABEL, True,
                                      self.TEXT_COLOR)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def navigate(self, step: int) -> None:
        """Move the selection by `step`, clamped to the first/last option.

        Args:
            step: Offset to add to the current position (negative moves up,
                positive moves down).
        """
        self.selected = max(0, min(self.selected + step,
                                   len(self.options) - 1))

    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Handle a single pygame event for the main menu.

        Arrow or 'W/S' keys move the selection, Enter confirms it.

        Args:
            event: The pygame event to process.

        Returns:
            The action of the selected option when Enter is pressed,
            otherwise ``ScreenAction.NONE``.
        """
        if event.type != pygame.KEYDOWN:
            return ScreenAction.NONE

        if event.key in self.UP_KEYS:
            self.navigate(-1)
        elif event.key in self.DOWN_KEYS:
            self.navigate(1)
        elif event.key == pygame.K_RETURN:
            return self.options[self.selected][1]
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the title and the menu options on the surface.

        Args:
            surface: The pygame surface to be drawn on.
        """
        self._draw_banner(surface)
        self._draw_options(surface)

    def _draw_banner(self, surface: pygame.Surface) -> None:
        """Draw the title panel in the same style as the buttons.

        Args:
            surface: The pygame surface to be drawn on.
        """
        width, height = surface.get_size()
        panel = pygame.Rect((0, 0), self.PANEL_SIZE)
        panel.center = (width // 2, int(height * self.TITLE_Y))
        pygame.draw.rect(surface, self.TITLE_COLOR, panel, width=2)

        off = self.TITLE_SHADOW_OFFSET
        title_rect = self._title.get_rect(
            center=(panel.centerx, panel.top + int(panel.height * 0.38)))
        surface.blit(self._title_shadow, title_rect.move(off, off))
        surface.blit(self._title, title_rect)

        surface.blit(self._subtitle, self._subtitle.get_rect(
            center=(panel.centerx, panel.top + int(panel.height * 0.68))))

    def _draw_options(self, surface: pygame.Surface) -> None:
        """Draw every option as an outlined button, highlighting the
        selected one.

        Args:
            surface: The pygame surface to be drawn on.
        """
        width, height = surface.get_size()
        start_y = int(height * self.OPTIONS_Y)

        for index, (label, _) in enumerate(self.options):
            selected = index == self.selected
            color = self.SELECTED_COLOR if selected else self.TEXT_COLOR
            text = self.button_font.render(label, True, color)

            box = pygame.Rect((0, 0), self.BUTTON_SIZE)
            box.center = (width // 2, start_y + index * self.LINE_HEIGHT)

            pygame.draw.rect(surface, color, box, width=2)
            surface.blit(text, text.get_rect(center=box.center))
