# Installed modules
import pygame


class CrtFilter:
    """Makes the arcade look like an old CRT screen.

    Attributes:
        overlay: Image multiplied over the screen. White keeps a pixel
        unchanged, darker colors dim it.
    """
    LINE_GAP = 3  # px between dark lines
    LINE_COLOR = (150, 150, 150)
    VIGNETTE_SIZE = 64
    CORNER_LIGHT = 100

    def __init__(self, size: tuple[int, int]) -> None:
        self.overlay = self._build_overlay(size)

    def _build_overlay(self, size: tuple[int, int]) -> pygame.Surface:
        """Build the overlay: scanlines plus dark corners.

        Args:
            size: Width and height of the area to cover, in px.

        Returns:
            The finished overlay.
        """
        overlay = pygame.Surface(size)
        overlay.fill((255, 255, 255))

        width, height = size
        for y in range(0, height, self.LINE_GAP):
            pygame.draw.line(overlay, self.LINE_COLOR,
                             (0, y), (width - 1, y))
        overlay.blit(self._build_vignette(size), (0, 0),
                     special_flags=pygame.BLEND_RGB_MULT)
        return overlay

    def _build_vignette(self, size: tuple[int, int]) -> pygame.Surface:
        """Build a white image that gets darker towards the corners.

        Drawn small and stretched to ``size``, so it is fast to build and the
        gradient is smooth.

        Args:
            size: Width and height of the area to cover, in px.

        Returns:
            The vignette, ready to multiply over the overlay.
        """
        small = pygame.Surface((self.VIGNETTE_SIZE, self.VIGNETTE_SIZE))
        last = self.VIGNETTE_SIZE - 1
        for x in range(self.VIGNETTE_SIZE):
            for y in range(self.VIGNETTE_SIZE):
                # -1 left, 0 middle, 1 right
                from_center_x = 2 * x / last - 1
                from_center_y = 2 * y / last - 1
                distance = (from_center_x ** 2 + from_center_y ** 2) / 2
                light = int(255 - (255 - self.CORNER_LIGHT) * distance ** 2)
                small.set_at((x, y), (light, light, light))
        return pygame.transform.smoothscale(small, size)

    def apply(self, surface: pygame.Surface,
              topleft: tuple[int, int]) -> None:
        """Draw the filter over part of a surface.

        Args:
            surface: Surface to darken.
            topleft: Top left corner of the area to cover.
        """
        surface.blit(self.overlay, topleft,
                     special_flags=pygame.BLEND_RGB_MULT)
