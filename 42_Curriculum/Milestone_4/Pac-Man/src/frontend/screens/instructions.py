# Installed modules
import pygame

# Local modules
from ..assets import AssetsLoader
from .screen import Screen, ScreenAction

# One rendered line: (key text, description text)
Row = tuple[pygame.Surface, pygame.Surface]


class Instructions(Screen):
    """Instructions screen with controls, rules and cheat codes.

    Attributes:
        sections: Pre-rendered (header, rows) pairs, each row being a
            (key, description) pair of surfaces.
    """
    TITLE_TEXT = "INSTRUCTIONS"

    # Layout
    MARGIN_RATIO = 0.1  # Side margin, fraction of the screen width
    DESC_X_RATIO = 0.45  # Description column, fraction of the screen width
    INDENT = 5  # px the keys are indented from the margin
    LINE_HEIGHT = 32  # px between two rows
    SECTION_GAP = 24  # px between two sections
    HEADER_GAP = 8  # px between a header and its first row
    UNDERLINE_GAP = 4  # px between a header and its underline
    UNDERLINE_WIDTH = 2  # px

    # Content: section header -> (key, description) lines
    CONTENT: dict[str, tuple[tuple[str, str], ...]] = {
        "CONTROLS": (("WASD / Arrows", "Move Pac-Man"),
                     ("ESC", "Pause / resume"),
                     ("ENTER", "Select / go back")),
        "RULES": (("PAC-GUM", "Gives points"),
                  ("SUPER-GUM", "Lets you eat ghosts + points"),
                  ("FRUITS", "Gives points")),
        "CHEAT CODES": (("IMMORTAL", "Ghosts can't hurt you"),
                        ("SKIPZONE", "Skip the current level"),
                        ("MORELIFE", "Extra life"),
                        ("ZOOMZOOM", "Pac-Man moves faster"),
                        ("FREEZEUP", "Freezes the ghosts"),
                        ("SUPERPAC", "Ghosts run away"),
                        ("NOCHEATS", "Turn off all cheats"),
                        ("PACMINER", "``SPACE`` breaks walls"))
    }

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader) -> None:
        """Render every section once.

        Args:
            assets: Loader providing the fonts.
        """
        super().__init__(assets)
        self.sections = self._build_sections()

    def _build_sections(self) -> list[tuple[pygame.Surface, list[Row]]]:
        """Render every header, key and description once.

        Returns:
            One ``(header, rows)`` pair per entry in ``CONTENT``, where
            each row is a rendered ``(key, description)`` pair.
        """
        sections: list[tuple[pygame.Surface, list[Row]]] = []
        for header, rows in self.CONTENT.items():
            header_text = self.section_font.render(header, True,
                                                   self.TITLE_COLOR)
            rendered: list[Row] = []
            for key, description in rows:
                key_text = self.text_font.render(key, True,
                                                 self.ACCENT_COLOR)
                desc_text = self.text_font.render(description, True,
                                                  self.TEXT_COLOR)
                rendered.append((key_text, desc_text))
            sections.append((header_text, rendered))
        return sections

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Return BACK when Enter is pressed, NONE otherwise.

        Args:
            event: The pygame event to process.

        Returns:
            ``ScreenAction.BACK`` if Enter was pressed, otherwise
            ``ScreenAction.NONE``.
        """
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            return ScreenAction.BACK
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the title, every section and the back button.

        Each section is a header with an underline, followed by its rows:
        the key at the margin and the description in a second column.

        Args:
            surface: The pygame surface to be drawn on.
        """
        width = surface.get_width()
        margin = int(width * self.MARGIN_RATIO)
        desc_x = int(width * self.DESC_X_RATIO)

        title = self._draw_page_title(surface, self.TITLE_TEXT)
        y = title.bottom + self.TITLE_GAP

        for header, rows in self.sections:
            rect = header.get_rect(topleft=(margin, y))
            surface.blit(header, rect)

            line_y = rect.bottom + self.UNDERLINE_GAP
            pygame.draw.line(surface, self.TITLE_COLOR,
                             (margin, line_y), (width - margin, line_y),
                             self.UNDERLINE_WIDTH)
            y = rect.bottom + self.HEADER_GAP

            for key, description in rows:
                surface.blit(key, (margin + self.INDENT, y))
                surface.blit(description, (desc_x, y))
                y += self.LINE_HEIGHT
            y += self.SECTION_GAP

        self._draw_back_button(surface)
