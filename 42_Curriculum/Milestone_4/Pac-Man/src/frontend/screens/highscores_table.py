# Built-in modules
from typing import NamedTuple

# Installed modules
import pygame

# Local modules
from ...backend import Highscores
from ..assets import AssetsLoader
from .screen import Screen, ScreenAction


class Row(NamedTuple):
    """One rendered highscore row.

    Attributes:
        rank: Rendered rank text, e.g. "1.".
        name: Rendered player name.
        score: Rendered score.
    """
    rank: pygame.Surface
    name: pygame.Surface
    score: pygame.Surface


class HighscoresTable(Screen):
    """Display highscore entries as rank, name and score rows.

    Show an empty-state message when there are no entries. Rows follow the
    order of ``highscores.table``.

    Attributes:
        empty_text: Pre-rendered message shown when there are no entries.
        rows: One ``(rank, name, score)`` tuple of rendered text per entry.
    """
    TITLE_TEXT = "HIGHSCORES"
    EMPTY_TEXT = "NO SCORES YET"

    # Rows
    ROW_HEIGHT = 40  # px between two rows
    COLUMNS = (0.15, 0.30, 0.65)  # x of rank, name, score; width fractions

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader,
                 highscores: Highscores) -> None:
        """Render the empty message and the rows once.

        Args:
            assets: Loader providing the fonts.
            highscores: Source of the entries to display.
        """
        super().__init__(assets)
        self.empty_text = self.text_font.render(self.EMPTY_TEXT, True,
                                                self.TEXT_COLOR)
        self.highscores = highscores
        self.rows = self._build_rows(highscores)
        self.selected = "back"

    def _build_rows(self, highscores: Highscores) -> list[Row]:
        """Render each entry once as rank, name and score text.

        The rank is drawn in the regular text color, the name in the
        selected color and the score in the accent color.

        Args:
            highscores: Source of the entries to render.

        Returns:
            One ``(rank, name, score)`` tuple of rendered surfaces per
            entry, in table order. Ranks start at 1.
        """
        rows = []
        for rank, entry in enumerate(highscores.table, start=1):
            rank_text = self.text_font.render(f"{rank}.", True,
                                              self.TEXT_COLOR)
            name_text = self.text_font.render(entry.name, True,
                                              self.SELECTED_COLOR)
            score_text = self.text_font.render(str(entry.score), True,
                                               self.ACCENT_COLOR)
            rows.append(Row(rank_text, name_text, score_text))
        return rows

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> ScreenAction:
        """Switch between Back and Reset and activate the selected one.

        Left/Right (arrows or A/D) change the selection, Enter activates
        it and Escape always goes back.

        Args:
            event: The pygame event to process.

        Returns:
            ``ScreenAction.BACK`` to leave the screen, otherwise
            ``ScreenAction.NONE``.
        """
        if event.type != pygame.KEYDOWN:
            return ScreenAction.NONE

        if event.key in self.LEFT_KEYS:
            self.selected = "back"
        elif event.key in self.RIGHT_KEYS:
            self.selected = "reset"
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self._activate_selected()
        return ScreenAction.NONE

    def _activate_selected(self) -> ScreenAction:
        """Run the action of the selected button."""
        if self.selected == "back":
            return ScreenAction.BACK
        self.highscores.reset()
        self.rows = self._build_rows(self.highscores)
        return ScreenAction.NONE

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        """Draw the title, the rows or an empty message, and the back button.

        Args:
            surface: Surface to draw on.
        """
        title = self._draw_page_title(surface, self.TITLE_TEXT)

        if self.rows:
            self._draw_rows(surface, title.bottom + self.TITLE_GAP)
        else:
            width, height = surface.get_size()
            surface.blit(self.empty_text, self.empty_text.get_rect(
                center=(width // 2, height // 2)))

        back_offset, reset_offset = self._button_offsets()
        self._draw_button(surface, "Back", (back_offset, 0),
                          self.selected == "back")
        self._draw_button(surface, "Reset", (reset_offset, 0),
                          self.selected == "reset")

    def _draw_rows(self, surface: pygame.Surface, top: int) -> None:
        """Draw every row's rank, name and score in aligned columns.

        Column positions are fractions of the surface width (``COLUMNS``).
        Rows are spaced ``ROW_HEIGHT`` apart and centered vertically in
        their slot.

        Args:
            surface: Surface to draw on.
            top: Vertical position of the top of the first row.
        """
        width = surface.get_width()
        center_y = top + self.ROW_HEIGHT // 2

        for row in self.rows:
            for text, ratio in zip(row, self.COLUMNS):
                surface.blit(text, text.get_rect(
                    midleft=(int(width * ratio), center_y)))
            center_y += self.ROW_HEIGHT

    def _draw_reset_button(self, surface: pygame.Surface,
                           offset: tuple[int, int]) -> None:
        x = surface.get_width() // 2 + offset[0]
        y = surface.get_height() - self.BACK_BUTTON_MARGIN + offset[1]
        color = (self.SELECTED_COLOR if self.selected == "reset"
                 else self.TEXT_COLOR)
        text = self.button_font.render("Reset", True, color)
        rect = text.get_rect(center=(x, y))
        box = rect.inflate(self.BOX_PADDING_X, self.BOX_PADDING_Y)
        pygame.draw.rect(surface, color, box, width=2)
        surface.blit(text, rect)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _button_offsets(self) -> tuple[int, int]:
        """Horizontal offsets from the screen center for Back and Reset.

        Returns:
            ``(back_dx, reset_dx)``, chosen so the two boxes are centered
            together with ``BUTTON_GAP`` between them.
        """
        back_w = self._button_box_width("Back")
        reset_w = self._button_box_width("Reset")
        total = back_w + self.BUTTON_GAP_X + reset_w
        back_dx = total // 2 - back_w // 2
        reset_dx = -total // 2 + reset_w // 2
        return back_dx, reset_dx
