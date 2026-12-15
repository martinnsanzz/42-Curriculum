# Installed modules
import pygame

# Local modules
from ...assets import AssetsLoader
from ..game import Game
from ..screen import Color, Screen, ScreenAction


class OverlayMenu(Screen):
    """Base for menus drawn as a panel over the frozen game screen.

    Subclasses must define ``TITLE_TEXT`` and ``OPTIONS``. Each option is a
    (label, action) pair shown as a button in a row at the bottom of the
    panel. The headline uses the shared title colors unless a subclass
    overrides ``HEADLINE_COLOR`` and ``HEADLINE_SHADOW``, which status
    menus such as game over or victory do.

    Attributes:
        game: Game whose current frame is drawn behind the menu.
        overlay: Semi-transparent surface covering the whole screen.
        panel: Rectangle of the centred menu panel.
        selected: Index in ``OPTIONS`` of the highlighted button.
        buttons: Button rectangles, in ``OPTIONS`` order, left to right.
    """
    # Defined by subclasses
    TITLE_TEXT: str
    OPTIONS: tuple[tuple[str, ScreenAction], ...]

    # Headline colors (override for status menus)
    HEADLINE_COLOR: Color = Screen.TITLE_COLOR
    HEADLINE_SHADOW: Color = Screen.TITLE_SHADOW

    # Panel
    PANEL_SIZE = (500, 250)
    PANEL_COLOR: Color = (20, 20, 40)
    BORDER_COLOR: Color = (43, 95, 255)  # Same blue as the maze walls
    BORDER_WIDTH = 4
    PANEL_RADIUS = 24
    OVERLAY_COLOR = (0, 0, 0, 150)
    CENTER_OFFSET = 15  # Content starts this far below the panel center

    # Title
    TITLE_TOP_PAD = 5
    OVERLAY_TITLE_FONT = "DIGITAL808"
    OVERLAY_TITLE_SIZE = 128

    # Buttons
    BUTTON_HEIGHT = 40
    BUTTON_MIN_WIDTH = 100
    BUTTON_PAD_X = 20
    BUTTON_PAD_Y = 25
    BUTTON_GAP = 20
    BORDER_RADIUS = 10

    # Fonts
    BUTTON_FONT = "DIGITAL808"
    BUTTON_FONT_SIZE = 32

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, screen_w: int, screen_h: int,
                 assets: AssetsLoader, game: Game) -> None:
        """Create the overlay, the centred panel and the buttons.

        Args:
            screen_w: Width in pixels of the target surface.
            screen_h: Height in pixels of the target surface.
            assets: Loader providing the fonts.
            game: Game whose current frame is drawn behind the menu.
        """
        super().__init__(assets)
        self.game = game

        self.overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        self.overlay.fill(self.OVERLAY_COLOR)
        self.panel = pygame.Rect((0, 0), self.PANEL_SIZE)
        self.panel.center = (screen_w // 2, screen_h // 2)

        self.button_font = assets.get_font(self.BUTTON_FONT,
                                           self.BUTTON_FONT_SIZE)
        self.heading_font = assets.get_font(self.OVERLAY_TITLE_FONT,
                                            self.OVERLAY_TITLE_SIZE)

        # Render every label once, in its normal and its selected color.
        self._labels = [
            (self.button_font.render(label, True, self.TEXT_COLOR),
             self.button_font.render(label, True, self.SELECTED_COLOR))
            for label, _ in self.OPTIONS]

        self.selected = 1
        self.buttons = self._init_buttons()

    def _init_buttons(self) -> list[pygame.Rect]:
        """Build one rectangle per option, sized to its label, in a row.

        Returns:
            The button rectangles in ``OPTIONS`` order, centred
            horizontally at the bottom of the panel.
        """
        widths = [max(self.BUTTON_MIN_WIDTH,
                      normal.get_width() + 2 * self.BUTTON_PAD_X)
                  for normal, _ in self._labels]
        total = sum(widths) + (len(widths) - 1) * self.BUTTON_GAP
        x = self.panel.centerx - total // 2
        y = self.panel.bottom - self.BUTTON_PAD_Y

        buttons = []
        for width in widths:
            rect = pygame.Rect(0, 0, width, self.BUTTON_HEIGHT)
            rect.bottomleft = (x, y)
            buttons.append(rect)
            x += width + self.BUTTON_PAD_X
        return buttons

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def navigate(self, step: int) -> None:
        """Move the selection by ``step``, clamped to the first/last button.

        Args:
            step: Number of buttons to move, negative for left.
        """
        self.selected = max(0, min(self.selected + step,
                                   len(self.OPTIONS) - 1))

    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Left/right move the selection; Enter triggers the selected option.

        Args:
            event: The pygame event to process.

        Returns:
            The selected option's action on Enter, otherwise ``NONE``.
        """
        if event.type == pygame.KEYDOWN:
            if event.key in self.LEFT_KEYS:
                self.navigate(-1)
            elif event.key in self.RIGHT_KEYS:
                self.navigate(1)
            elif event.key == pygame.K_RETURN:
                return self.OPTIONS[self.selected][1]
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the game, the dimmed overlay, the panel, title and buttons.

        Args:
            surface: Surface to draw on.
        """
        self.game.draw(surface)
        surface.blit(self.overlay, (0, 0))
        pygame.draw.rect(surface, self.PANEL_COLOR, self.panel,
                         border_radius=self.PANEL_RADIUS)
        pygame.draw.rect(surface, self.BORDER_COLOR, self.panel,
                         width=self.BORDER_WIDTH,
                         border_radius=self.PANEL_RADIUS)

        self.draw_title(surface, self.TITLE_TEXT, self.heading_font,
                        self.HEADLINE_COLOR,
                        (self.panel.centerx,
                         self.panel.top + self.TITLE_TOP_PAD),
                        shadow_color=self.HEADLINE_SHADOW)
        self._draw_content(surface)

    def _draw_content(self, surface: pygame.Surface) -> None:
        """Draw what sits below the title. Subclasses can override.

        Args:
            surface: Surface to draw on.
        """
        self._display_buttons(surface)

    def _display_buttons(self, surface: pygame.Surface) -> None:
        """Draw every button, highlighting the selected one.

        The selected button gets a lighter fill and a white border, the
        same look as the main menu.

        Args:
            surface: Surface to draw on.
        """
        for index, rect in enumerate(self.buttons):
            is_selected = index == self.selected
            normal, highlighted = self._labels[index]
            label = highlighted if is_selected else normal
            color = self.SELECTED_COLOR if is_selected else self.TEXT_COLOR

            if is_selected:
                pygame.draw.rect(surface, self.HIGHLIGHT_FILL, rect,
                                 border_radius=self.BORDER_RADIUS)
            pygame.draw.rect(surface, color, rect, width=2,
                             border_radius=self.BORDER_RADIUS)
            surface.blit(label, label.get_rect(center=rect.center))
