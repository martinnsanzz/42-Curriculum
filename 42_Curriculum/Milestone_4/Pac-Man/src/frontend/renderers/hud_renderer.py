# Built-in modules
from math import ceil

# Installed modules
import pygame

# Local modules
from ...backend import Fruit
from ...constants import HUD_PX
from ..assets import AssetsLoader


class HudRenderer():
    """Draw the in-game HUD: lives, collected fruits, score and timer.

    Args:
        assets: Loader providing the font, HUD icons and fruit icons.

    Attributes:
        assets: Loader providing the font, HUD icons and fruit icons.
        text_font: Font used for the labels.
        num_font: Font used for numbers and counters.
    """
    # Layout (pixels)
    PAD = 10                  # spacing between HUD elements
    COUNTER_Y_OFFSET = 5      # vertical nudge for the counters

    # Fonts (names are the keys of ``FontsPaths``)
    TEXT_FONT = "DIGITAL808"
    NUMBERS_FONT = "DIGITAL808"

    # Font sizes
    TEXT_FONT_SIZE = 32
    NUM_FONT_SIZE = 64

    # Colors
    TEXT_COLOR = (255, 255, 255)

    # Icon limits
    MAX_LIFE_ICONS = 3        # most life icons drawn
    MAX_FRUITS_ICONS = 7      # most fruit icons drawn

    # Where the value sits under its label: (value anchor, label point)
    STAT_ALIGN = {
        "topleft": ("topleft", "bottomleft"),
        "midtop": ("midtop", "midbottom"),
        "topright": ("topright", "bottomright"),
    }

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def __init__(self, assets: AssetsLoader) -> None:
        """Store the assets and load the HUD fonts.

        Args:
            assets: Loader providing the fonts, HUD icons and fruit icons.
        """
        self.assets = assets
        self.text_font = assets.get_font(self.TEXT_FONT, self.TEXT_FONT_SIZE)
        self.num_font = assets.get_font(self.NUMBERS_FONT, self.NUM_FONT_SIZE)

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def display_hud(self, surface: pygame.Surface, lives: int,
                    fruits: list[Fruit], score: int, high_score: int,
                    time_left: int, current_level: int,
                    last_level: int) -> None:
        """Draw every HUD element onto `surface`.

        Args:
            surface: Surface to draw on.
            lives: Number of remaining lives.
            fruits: Collected fruits in collection order, oldest first.
            score: Current score.
            high_score: Highest score reached.
            time_left: Time remaining, in seconds.
            current_level: Number of the level being played.
            last_level: Number of the final level.
        """
        self._display_lives(surface, lives)
        self._display_fruits(surface, fruits)
        self._display_level(surface, current_level, last_level)
        self._display_score(surface, score)
        self._display_high_score(surface, high_score)
        self._display_time_left(surface, time_left)

    # ------------------------------------------------------------------
    # Bottom row: lives, level, fruits
    # ------------------------------------------------------------------
    def _display_lives(self, surface: pygame.Surface, lives: int) -> None:
        """Draw the remaining lives in the bottom-left corner.

        Draw one life icon per remaining life, left to right, up to
        ``MAX_LIFE_ICONS``. If ``lives`` exceeds that limit, draw a text
        counter (``x<lives>``) before the icons.

        Args:
            surface: Surface to draw on.
            lives: Number of remaining lives.
        """
        icon = self.assets.hud_icons["LIVE"]
        step = HUD_PX + self.PAD
        x = self.PAD
        y = surface.get_height() - step

        if lives > self.MAX_LIFE_ICONS:
            counter = self.num_font.render(f"x{lives}", True, self.TEXT_COLOR)
            surface.blit(counter, (x, y - self.COUNTER_Y_OFFSET))
            x += counter.get_width() + self.PAD

        for _ in range(min(lives, self.MAX_LIFE_ICONS)):
            surface.blit(icon, (x, y))
            x += step

    def _display_level(self, surface: pygame.Surface,
                       current_level: int, last_level: int) -> None:
        """Draw the level as ``current/last`` at the bottom-centre.

        Args:
            surface: Surface to draw on.
            current_level: Number of the level being played.
            last_level: Number of the final level.
        """
        level_txt = f"{current_level}/{last_level}"
        level_info = self.num_font.render(level_txt, True, self.TEXT_COLOR)

        x = surface.get_width() // 2
        y = surface.get_height() - ((self.PAD * 2) + HUD_PX)

        surface.blit(level_info, level_info.get_rect(midbottom=(x, y)))

    def _display_fruits(self, surface: pygame.Surface,
                        collected_fruits: list[Fruit]) -> None:
        """Draw the most recently collected fruits in the bottom-right corner.

        Draw at most ``MAX_FRUITS_ICONS`` icons, right to left, starting
        with the most recently collected fruit at the right edge.

        Args:
            surface: Surface to draw on.
            collected_fruits: Collected fruits in collection order, oldest
                first.
        """
        step = HUD_PX + self.PAD
        x = surface.get_width() - step
        y = surface.get_height() - step

        for fruit in reversed(collected_fruits[-self.MAX_FRUITS_ICONS:]):
            surface.blit(self.assets.fruit_icons[fruit], (x, y))
            x -= step

    # ------------------------------------------------------------------
    # Top row: score, high score, time left
    # ------------------------------------------------------------------
    def _draw_stat(self, surface: pygame.Surface, label: str, value: str,
                   anchor: str, pos: tuple[int, int]) -> None:
        """Draw a label with its value right below it, on the same edge.

        The value is aligned to the label the same way the label is
        aligned to ``pos``: left-aligned for ``"topleft"``, centred for
        ``"midtop"`` and right-aligned for ``"topright"``. A long value
        therefore grows away from the screen edge instead of off it.

        Args:
            surface: Surface to draw on.
            label: Text drawn at ``pos``.
            value: Text drawn below the label.
            anchor: ``pygame.Rect`` attribute that ``pos`` refers to
                (``"topleft"``, ``"midtop"`` or ``"topright"``).
            pos: Position of the label's ``anchor`` point, in pixels.
        """
        label_surf = self.text_font.render(label, True, self.TEXT_COLOR)
        value_surf = self.num_font.render(value, True, self.TEXT_COLOR)
        label_rect = label_surf.get_rect(**{anchor: pos})

        value_anchor, label_point = self.STAT_ALIGN[anchor]
        value_rect = value_surf.get_rect(
            **{value_anchor: getattr(label_rect, label_point)})

        surface.blit(label_surf, label_rect)
        surface.blit(value_surf, value_rect)

    def _display_score(self, surface: pygame.Surface, score: int) -> None:
        """Draw the score label and current score at the top-left.

        Args:
            surface: Surface to draw on.
            score: Current score.
        """
        self._draw_stat(surface, "Score", str(score),
                        "topleft", (self.PAD, self.PAD))

    def _display_high_score(self, surface: pygame.Surface,
                            high_score: int) -> None:
        """Draw the high score label and value at the top-centre.

        Args:
            surface: Surface to draw on.
            high_score: Highest score reached.
        """
        self._draw_stat(surface, "High Score", str(high_score),
                        "midtop", (surface.get_width() // 2, self.PAD))

    def _display_time_left(self, surface: pygame.Surface,
                           time_left: float) -> None:
        """Draw the time-left label and countdown at the top-right.

        Args:
            surface: Surface to draw on.
            time_left: Time remaining, in seconds. Rounded up for display
                and never shown below 0.
        """
        seconds = max(0, ceil(time_left))
        self._draw_stat(surface, "Time left", str(seconds),
                        "topright", (surface.get_width() - self.PAD, self.PAD))
