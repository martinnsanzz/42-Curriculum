# Built-in modules
from abc import ABC, abstractmethod
from enum import Enum, auto

# Installed modules
import pygame

# Local modules
from ...backend import DevLog
from ..assets import AssetsLoader

# RGB color, and RGB with an alpha channel
Color = tuple[int, int, int]
RGBA = tuple[int, int, int, int]


class ScreenAction(Enum):
    """Possible selections from the game menus.

    A screen returns one of these to ask the app to react, for example to
    switch to another screen. ``NONE`` means no change is requested.
    """
    # Application
    QUIT = auto()

    # Main menu
    START_GAME = auto()
    HIGHSCORES = auto()
    INSTRUCTIONS = auto()

    # Pause menu
    PAUSE = auto()
    RESUME = auto()
    MAIN_MENU = auto()

    # Navigation
    BACK = auto()

    # End of game
    GAME_OVER = auto()
    WIN = auto()
    NAME_SUBMITTED = auto()

    # Dev mode
    DEV_MODE = auto()

    # No request
    NONE = auto()


class Screen(ABC):
    """Base screen class for all screens in game.

    Subclasses must implement ``handle_event`` and ``draw``. ``update``
    does nothing by default and can be overridden by screens with moving
    parts.

    The class also holds the style shared by every menu, so they all look
    the same. Colors have one role each: ``TITLE_COLOR`` for titles and
    headers, ``ACCENT_COLOR`` for keys and values, ``SELECTED_COLOR`` for
    the selected or primary item and ``TEXT_COLOR`` for regular text.
    Titles and buttons use the ``HEADING_FONT`` and regular text uses the
    ``TEXT_FONT``. Only the logo has a font of its own.

    Attributes:
        assets: Loader used to get fonts and images.
        dev_log: Dev log of the game, or None if the screen has none.
        title_font: Font for the logo.
        heading_font: Font for the page titles.
        section_font: Font for the section headers.
        button_font: Font for menu options and buttons.
        text_font: Font for regular text.
    """
    # Input keys (arrows and WASD both work)
    UP_KEYS = (pygame.K_UP, pygame.K_w)
    DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
    LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
    RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)

    # Fonts (names are the keys of ``FontsPaths``)
    HEADING_FONT = "SNOWBELL"
    BUTTON_FONT = "SNOWBELL"
    TEXT_FONT = "CAIROPIXEL"

    # Font sizes
    PAGE_TITLE_SIZE = 64
    SECTION_TITLE_SIZE = 32
    BUTTON_FONT_SIZE = 32
    TEXT_FONT_SIZE = 32

    # Colors
    TITLE_COLOR: Color = (255, 255, 0)  # Titles and headers
    TITLE_SHADOW: Color = (99, 91, 2)  # Drop shadow of the titles
    ACCENT_COLOR: Color = (0, 255, 255)  # Keys and values
    SELECTED_COLOR: Color = (255, 255, 255)  # Selected or primary items
    TEXT_COLOR: Color = (150, 150, 150)  # Regular and secondary text
    HIGHLIGHT_FILL: Color = (28, 32, 38)  # Background of the selected button

    # Page title layout
    TITLE_Y_RATIO = 0.05  # Top of the page title, fraction of the height
    TITLE_GAP = 42  # Gap between the page title and the content, px

    # Button box layout (pixels)
    BOX_PADDING_X = 80
    BOX_PADDING_Y = 20
    BUTTON_GAP_X = 40
    BACK_BUTTON_MARGIN = 50  # Distance of the back button from the edge

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader,
                 dev_log: DevLog | None = None) -> None:
        """Store the assets and load the fonts shared by all screens.

        Args:
            assets: Loader used to get fonts and images.
            dev_log: Dev log of the game. Defaults to None.
        """
        self.assets = assets
        self.dev_log = dev_log
        self.heading_font = assets.get_font(self.HEADING_FONT,
                                            self.PAGE_TITLE_SIZE)
        self.section_font = assets.get_font(self.HEADING_FONT,
                                            self.SECTION_TITLE_SIZE)
        self.button_font = assets.get_font(self.BUTTON_FONT,
                                           self.BUTTON_FONT_SIZE)
        self.text_font = assets.get_font(self.TEXT_FONT,
                                         self.TEXT_FONT_SIZE)

    # ------------------------------------------------------------------
    # Interface for subclasses
    # ------------------------------------------------------------------
    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Handle a single pygame event for the current screen.

        The keys accepted will be personalized for each screen.

        Args:
            event: The pygame event to process.

        Returns:
            The action of the selected option in the screen.
        """

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the current screen design on the surface.

        Args:
            surface: The pygame surface to be drawn on.
        """

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt: float) -> ScreenAction:
        """Advance the screen state by dt seconds.

        Does nothing by default; screens with moving parts override it.

        Args:
            dt: Seconds elapsed since the previous frame.

        Returns:
            The action the screen asks the app to take, or
            ``ScreenAction.NONE`` if it has nothing to request.
        """
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------
    def _draw_page_title(self, surface: pygame.Surface,
                         text: str) -> pygame.Rect:
        """Draw a page title in the shared style, centered near the top.

        Args:
            surface: The pygame surface to be drawn on.
            text: Title text.

        Returns:
            The rect of the title, so the caller can place the content
            below it.
        """
        width, height = surface.get_size()
        return self.draw_title(surface, text, self.heading_font,
                               self.TITLE_COLOR,
                               (width // 2, int(height * self.TITLE_Y_RATIO)),
                               shadow_color=self.TITLE_SHADOW)

    def _button_box_width(self, label: str) -> int:
        """Width of a button's box for ``label``, padding included."""
        return self.button_font.size(label)[0] + self.BOX_PADDING_X

    def _draw_button(self, surface: pygame.Surface, label: str,
                     offset: tuple[int, int] = (0, 0),
                     selected: bool = True) -> None:
        """Draw a bottom-aligned button, shifted by ``offset``.

        Like the back button, the offset is subtracted from the centered
        position, so a positive x moves the button to the left.

        Args:
            surface: The pygame surface to be drawn on.
            label: Text of the button.
            offset: Shift from the bottom-center position, in pixels.
            selected: Draw it highlighted (``SELECTED_COLOR``) or muted
                (``TEXT_COLOR``).
        """
        x = surface.get_width() // 2
        y = surface.get_height() - self.BACK_BUTTON_MARGIN
        color = self.SELECTED_COLOR if selected else self.TEXT_COLOR
        text = self.button_font.render(label, True, color)
        rect = text.get_rect(center=(x - offset[0], y - offset[1]))
        box = rect.inflate(self.BOX_PADDING_X, self.BOX_PADDING_Y)
        pygame.draw.rect(surface, color, box, width=2)
        surface.blit(text, rect)

    def _draw_back_button(self, surface: pygame.Surface,
                          offset: tuple[int, int] = (0, 0),
                          selected: bool = True) -> None:
        """Draw a centered "Back" button near the bottom of the surface.

        Args:
            surface: The pygame surface to be drawn on.
            offset: Shift from the default position, in pixels.
            selected: Draw it highlighted or muted.
        """
        self._draw_button(surface, "Back", offset, selected)

    def draw_title(self, surface: pygame.Surface, text: str,
                   font: pygame.font.Font, color: Color,
                   midtop: tuple[int, int],
                   shadow_color: Color | None = None,
                   shadow_offset: int = 4) -> pygame.Rect:
        """Draw ``text`` centered on ``midtop``, with an optional shadow.

        Args:
            surface: The pygame surface to be drawn on.
            text: Title text.
            font: Font to render it with.
            color: Text color.
            midtop: Position of the title's top-center point.
            shadow_color: Color of the drop shadow, or None for no shadow.
            shadow_offset: Shadow offset in pixels in x and y.

        Returns:
            The rect of the title, so the caller can place other elements
            below it.
        """
        title = font.render(text, True, color)
        rect = title.get_rect(midtop=midtop)
        if shadow_color is not None:
            shadow = font.render(text, True, shadow_color)
            surface.blit(shadow, rect.move(shadow_offset, shadow_offset))
        surface.blit(title, rect)
        return rect
