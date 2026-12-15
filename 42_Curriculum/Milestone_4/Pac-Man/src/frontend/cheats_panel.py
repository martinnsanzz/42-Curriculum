# Installed modules
import pygame

# Local modules
from .assets import AssetsLoader
from ..constants import CHEAT_INFO_HEIGHT, CHEAT_INFO_WIDTH


class CheatsPanel:
    """Draw the list of cheat codes in a box on the side of the canvas.

    The box has a translucent background, rounded corners and a border in
    the maze wall color. It shows a title and, under it, one line per cheat
    in ``CONTENT``: the code followed by its description. The content is
    static, so the box is rendered once and only rendered again when its
    size changes.

    Attributes:
        assets: Loader that provides the fonts.
        title_font: Font of the title.
        text_font: Font of the cheat rows.
    """

    # Title text
    TITLE = "Cheat Codes"
    TIP = "Use '/' to start a command"

    # Content: cheat code and what it does, in display order
    CONTENT: dict[str, str] = {
        "IMMORTAL": "Ghosts can't hurt you",
        "FREEZEUP": "Freeze all the ghosts",
        "SKIPZONE": "Skip the current level",
        "MORELIFE": "Extra life",
        "ZOOMZOOM": "Pac-Man moves faster",
        "SUPERPAC": "Ghosts run away",
        "NOCHEATS": "Turn off all cheats",
        "PACMINER": "``SPACE`` breaks walls"
    }

    # Fonts
    TITLE_FONT = "SNOWBELL"
    TITLE_SIZE = 32
    TEXT_FONT = "CAIROPIXEL"
    TEXT_SIZE = 32

    # Colors
    PANEL_COLOR = (20, 20, 40)
    BORDER_COLOR = (43, 95, 255)
    TITLE_COLOR = (255, 255, 0)
    SHADOW_COLOR = (99, 91, 2)
    KEY_COLOR = (0, 255, 255)
    TEXT_COLOR = (150, 150, 150)
    TIP_COLOR = (100, 100, 100)

    # Layout: box
    MARGIN_X = 24
    MARGIN_Y = 16
    BORDER_WIDTH = 4
    CORNER_RADIUS = 24

    # Layout: title
    TITLE_Y_RATIO = 0.05
    SHADOW_OFFSET = 4

    # Layout: cheat rows
    PADDING_X = 32
    TITLE_GAP = 16
    TIP_GAP = 28
    COLUMN_GAP = 24
    ROW_GAP = 16

    def __init__(self, assets: AssetsLoader) -> None:
        """Load the fonts used by the panel.

        Args:
            assets: Loader that provides the fonts.
        """
        self.assets = assets
        self.title_font = self.assets.get_font(self.TITLE_FONT,
                                               self.TITLE_SIZE)
        self.text_font = self.assets.get_font(self.TEXT_FONT,
                                              self.TEXT_SIZE)
        self._panel: pygame.Surface | None = None

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, side_rect: pygame.Rect,
             on_dev_mode: bool) -> None:
        """Draw the cheats box in the top left corner of the side area.

        Do nothing until dev mode is open.

        Args:
            surface: Surface to draw on, the canvas.
            side_rect: Side area of the canvas, in canvas coordinates.
            on_dev_mode: True while dev mode is open.
        """
        if not on_dev_mode:
            return
        box = self._box_rect(side_rect)

        # The content never changes, so render it again only on a resize.
        if self._panel is None or self._panel.get_size() != box.size:
            self._panel = self._render_panel(box.size)
        surface.blit(self._panel, box.topleft)

    def _render_panel(self, size: tuple[int, int]) -> pygame.Surface:
        """Render the box: background, title, tip, cheats and border.

        Args:
            size: Width and height of the box, in px.

        Returns:
            A transparent surface holding the finished box.
        """
        panel = pygame.Surface(size, pygame.SRCALPHA)
        area = panel.get_rect()

        pygame.draw.rect(panel, self.PANEL_COLOR, area,
                         border_radius=self.CORNER_RADIUS)

        title_rect = self._draw_title(panel)
        tip_rect = self._draw_tip(panel, title_rect)
        self._draw_cheats(panel, tip_rect)

        pygame.draw.rect(panel, self.BORDER_COLOR, area,
                         width=self.BORDER_WIDTH,
                         border_radius=self.CORNER_RADIUS)
        return panel

    def _draw_title(self, surface: pygame.Surface) -> pygame.Rect:
        """Draw the centered title with a drop shadow.

        Args:
            surface: Box surface to draw on.

        Returns:
            The rect of the title text, in the surface coordinates. The
            shadow is not included.
        """
        width, height = surface.get_size()

        title = self.title_font.render(self.TITLE, True, self.TITLE_COLOR)
        shadow = self.title_font.render(self.TITLE, True, self.SHADOW_COLOR)
        rect = title.get_rect(
            midtop=(width // 2, int(height * self.TITLE_Y_RATIO)))

        surface.blit(shadow,
                     rect.move(self.SHADOW_OFFSET, self.SHADOW_OFFSET))
        surface.blit(title, rect)
        return rect

    def _draw_tip(self, surface: pygame.Surface,
                  rect: pygame.Rect) -> pygame.Rect:
        """Draw the centered tip below the title.

        Args:
            surface: Box surface to draw on.
            rect: Rect of the title, in the surface coordinates. The tip
                starts below it.

        Returns:
            The rect of the tip text, in the surface coordinates.
        """
        tip = self.text_font.render(self.TIP, True, self.TIP_COLOR)
        tip_rect = tip.get_rect(
            midtop=(surface.get_width() // 2, rect.bottom + self.TITLE_GAP))

        surface.blit(tip, tip_rect)
        return tip_rect

    def _draw_cheats(self, surface: pygame.Surface,
                     rect: pygame.Rect) -> None:
        """Draw each cheat code with its description next to it.

        Every cheat takes one line: the code in ``KEY_COLOR`` and, to its
        right, the description in ``TEXT_COLOR``. All descriptions start at
        the same x, after the widest code. Anything that does not fit in
        the surface is cut off.

        Args:
            surface: Box surface to draw on.
            rect: Rect of the title, in the surface coordinates. The cheats
                start below it.
        """
        rows = [(self.text_font.render(comm, True, self.KEY_COLOR),
                 self.text_font.render(desc, True, self.TEXT_COLOR))
                for comm, desc in self.CONTENT.items()]

        x = self.PADDING_X
        desc_x = x + max(comm_s.get_width() for comm_s, _ in rows) \
            + self.COLUMN_GAP
        y = rect.bottom + self.TITLE_GAP

        for comm_s, desc_s in rows:
            row_height = max(comm_s.get_height(), desc_s.get_height())
            center_y = y + row_height // 2

            surface.blit(comm_s, comm_s.get_rect(midleft=(x, center_y)))
            surface.blit(desc_s, desc_s.get_rect(midleft=(desc_x, center_y)))
            y += row_height + self.ROW_GAP

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _box_rect(self, side_rect: pygame.Rect) -> pygame.Rect:
        """Return the area of the box inside the side area.

        Place the box ``MARGIN_X`` and ``MARGIN_Y`` px from the top left
        corner of the side area. Shrink it if the side area is smaller than
        the box plus its margins.

        Args:
            side_rect: Side area of the canvas, in canvas coordinates.

        Returns:
            The box rect, in canvas coordinates. Its width or height is 0
            if there is no room for it.
        """
        width = min(CHEAT_INFO_WIDTH, side_rect.width - 2 * self.MARGIN_X)
        height = min(CHEAT_INFO_HEIGHT, side_rect.height - 2 * self.MARGIN_Y)
        return pygame.Rect(side_rect.x + self.MARGIN_X,
                           side_rect.y + self.MARGIN_Y,
                           max(width, 0), max(height, 0))
