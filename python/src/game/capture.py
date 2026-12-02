"""Capture free play and seven real pygame frames; --headless is suitable for CI."""

from __future__ import annotations

import argparse
import os


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    if args.headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame

    from .main import SCREEN_H, SCREEN_W, draw_footer, draw_panel, draw_scene, load_demo
    from .scenarios_run import ROOT
    from .world import World

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    font = pygame.font.SysFont("segoeui", 20, bold=True)
    small = pygame.font.SysFont("segoeui", 17)
    output = ROOT / "docs" / "img"
    output.mkdir(parents=True, exist_ok=True)
    for number in range(0, 8):
        world = World()
        load_demo(world, number)
        world.update(1 / 60)
        draw_scene(screen, world, font, small)
        draw_panel(screen, world, font, small)
        draw_footer(screen, world, font, small)
        pygame.display.flip()
        pygame.event.pump()
        pygame.image.save(screen, str(output / f"scenario-{number:02}.png"))
    pygame.quit()
    print("Rendered free play and seven scenarios successfully.")


if __name__ == "__main__":
    main()
