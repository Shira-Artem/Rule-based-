"""Top-down stealth demonstration with an explainable AI sidebar."""

from __future__ import annotations

import math

import pygame

from .world import HEIGHT, WALLS, WIDTH, World

SCREEN_W, SCREEN_H = 1380, 700
PANEL_X = 920
BG = (12, 19, 29)
FLOOR = (26, 39, 52)
WALL = (67, 83, 97)
WHITE = (231, 237, 239)
MUTED = (148, 164, 176)
ACCENT = (90, 219, 190)
STATE_COLORS = {
    "patrol": (83, 194, 139),
    "investigate": (246, 190, 83),
    "chase": (242, 93, 102),
    "search": (128, 158, 245),
}
STATE_NAMES = {
    "patrol": "PATROL · маршрут",
    "investigate": "INVESTIGATE · шум",
    "chase": "CHASE · преследование",
    "search": "SEARCH · поиск",
}
RULE_EFFECTS = {
    "see_player": "CHASE",
    "raise_alarm": "тревога",
    "alarm_join": "SEARCH",
    "hear_noise": "INVESTIGATE",
    "lost_sight": "SEARCH",
    "dark_cover": "SEARCH",
    "door_noise": "шум у двери",
    "light_out": "проверка света",
    "search_noise": "INVESTIGATE",
    "search_expired": "PATROL",
    "investigate_arrived": "PATROL",
    "search_arrived": "PATROL",
    "alarm_reset": "тревога снята",
}


def label(surface: pygame.Surface, font: pygame.font.Font, text: str, pos: tuple[int, int], color=WHITE) -> None:
    surface.blit(font.render(text, True, color), pos)


def load_demo(world: World, number: int) -> None:
    world.__dict__.update(World().__dict__)
    presets = {
        1: ((295, 300), (140, 300), (760, 470), 0.0, math.pi, True, "01 · Заметил игрока → тревога"),
        2: ((440, 300), (100, 100), (700, 300), 0.0, math.pi / 2, True, "02 · Шум в правом крыле"),
        3: ((450, 300), (120, 120), (780, 480), 0.0, math.pi, False, "03 · Игрок в тёмной зоне"),
        4: ((450, 300), (250, 300), (780, 480), 0.0, math.pi, True, "04 · Потеря цели → поиск → патруль"),
        5: ((450, 90), (180, 300), (780, 480), 0.0, math.pi, True, "05 · Дверь создаёт шум"),
        6: ((450, 300), (120, 120), (700, 180), 0.0, math.pi, True, "06 · Выключатель освещения"),
    }
    player, g1, g2, h1, h2, lights, name = presets[number]
    world.player = player
    world.guards["g1"].x, world.guards["g1"].y = g1
    world.guards["g2"].x, world.guards["g2"].y = g2
    world.guards["g1"].heading, world.guards["g2"].heading = h1, h2
    world.guards["g1"].route_index = 0
    world.guards["g2"].route_index = 0
    world.lights_on = lights
    world.scenario_name = name
    if number == 4:
        guard = world.guards["g1"]
        guard.state = "chase"
        guard.last_seen = (250, 300)
        guard.heading = math.pi
        world.alarm = True
    elif number == 2:
        world.set_noise((750, 320))
    elif number == 3:
        guard = world.guards["g1"]
        guard.state = "chase"
        guard.last_seen = (450, 300)
        guard.goal = (450, 300)
    elif number == 5:
        world.open_door()
    elif number == 6:
        world.toggle_light()


def draw_cone(screen: pygame.Surface, guard, visible: bool) -> None:
    radius, half_angle = (300 if visible else 100), math.radians(58)
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    color = STATE_COLORS[guard.state]
    points = [(guard.x, guard.y)]
    for i in range(25):
        angle = guard.heading - half_angle + 2 * half_angle * i / 24
        points.append((guard.x + math.cos(angle) * radius, guard.y + math.sin(angle) * radius))
    pygame.draw.polygon(overlay, (*color, 24 if visible else 12), points)
    pygame.draw.lines(overlay, (*color, 75), False, points, 1)
    screen.blit(overlay, (0, 0))


def draw_scene(screen: pygame.Surface, world: World, font: pygame.font.Font, small: pygame.font.Font) -> None:
    screen.fill(BG)
    pygame.draw.rect(screen, FLOOR, (0, 0, WIDTH, HEIGHT), border_radius=14)
    # Light pools make the visibility model immediately legible.
    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    if world.lights_on:
        for center in ((160, 150), (450, 300), (740, 160), (730, 460)):
            pygame.draw.circle(glow, (242, 197, 119, 15), center, 142)
    else:
        pygame.draw.rect(glow, (2, 5, 12, 132), (0, 0, WIDTH, HEIGHT))
        pygame.draw.circle(glow, (242, 197, 119, 25), (450, 300), 115)
    screen.blit(glow, (0, 0))
    for guard in world.guards.values():
        draw_cone(screen, guard, world.lights_on)
    # Room grid and zone labels
    for x in range(38, WIDTH, 40):
        pygame.draw.line(screen, (33, 47, 59), (x, 22), (x, HEIGHT - 22), 1)
    for y in range(38, HEIGHT, 40):
        pygame.draw.line(screen, (33, 47, 59), (22, y), (WIDTH - 22, y), 1)
    label(screen, small, "ЗАПАДНОЕ КРЫЛО", (45, 35), (91, 117, 132))
    label(screen, small, "ЦЕНТРАЛЬНЫЙ КОРИДОР", (350, 240), (91, 117, 132))
    label(screen, small, "ВОСТОЧНОЕ КРЫЛО", (650, 35), (91, 117, 132))
    for x, y, w, h in WALLS:
        pygame.draw.rect(screen, WALL, (x, y, w, h), border_radius=4)
        pygame.draw.rect(screen, (91, 110, 124), (x, y, w, h), 1, border_radius=4)
    # Door / interactive switch
    door_color = ACCENT if world.door_is_open else (218, 166, 92)
    pygame.draw.rect(screen, door_color, (390, 278, 20, 44), border_radius=4)
    pygame.draw.circle(screen, (248, 201, 109), (460, 180), 9)
    pygame.draw.circle(screen, (248, 201, 109), (460, 180), 16, 1)
    label(screen, small, "E · дверь", (410, 282), MUTED)
    label(screen, small, "L · свет", (478, 170), MUTED)
    # Patrol paths and positions
    for _name, route in (
        ("g1", ((105, 110), (205, 110), (205, 480), (105, 480))),
        ("g2", ((680, 110), (800, 110), (800, 480), (680, 480))),
    ):
        pygame.draw.lines(screen, (72, 100, 111), True, route, 2)
        for point in route:
            pygame.draw.circle(screen, (112, 139, 144), point, 3)
    # Noise wave and player
    if world.noise:
        phase = int(world.elapsed * 5) % 3
        pygame.draw.circle(screen, (250, 194, 86), (int(world.noise[0]), int(world.noise[1])), 17 + phase * 8, 2)
        pygame.draw.circle(screen, (250, 194, 86), (int(world.noise[0]), int(world.noise[1])), 5)
    px, py = map(int, world.player)
    pygame.draw.circle(screen, (87, 187, 255), (px, py), 14)
    pygame.draw.circle(screen, (192, 229, 255), (px, py), 14, 2)
    label(screen, small, "ИГРОК", (px + 18, py - 8), (125, 203, 255))
    for guard in world.guards.values():
        color = STATE_COLORS[guard.state]
        if guard.last_seen and guard.state == "search":
            pygame.draw.circle(screen, (242, 190, 83), guard.last_seen, 13, 2)
            pygame.draw.line(screen, (242, 190, 83), guard.last_seen, (guard.last_seen[0] + 8, guard.last_seen[1] - 8), 2)
        pygame.draw.circle(screen, (7, 13, 21), (int(guard.x), int(guard.y)), 17)
        pygame.draw.circle(screen, color, (int(guard.x), int(guard.y)), 13)
        pygame.draw.line(
            screen,
            WHITE,
            (guard.x, guard.y),
            (guard.x + math.cos(guard.heading) * 21, guard.y + math.sin(guard.heading) * 21),
            3,
        )
        label(screen, small, guard.name.upper(), (int(guard.x) - 15, int(guard.y) + 19), WHITE)
    top = "ОТРЯД НА СЛУЖБЕ" if world.alarm else "ОБЪЕКТ · СЕКТОР 04"
    pygame.draw.rect(screen, (112, 34, 45) if world.alarm else (21, 34, 45), (20, 18, 230, 34), border_radius=9)
    label(screen, small, top, (33, 27), (255, 160, 158) if world.alarm else ACCENT)


def draw_panel(screen: pygame.Surface, world: World, font: pygame.font.Font, small: pygame.font.Font) -> None:
    pygame.draw.rect(screen, (17, 27, 39), (PANEL_X, 0, SCREEN_W - PANEL_X, SCREEN_H))
    pygame.draw.line(screen, (45, 63, 77), (PANEL_X, 0), (PANEL_X, SCREEN_H), 1)
    x = PANEL_X + 24
    label(screen, font, "STEALTH / RULE AI", (x, 20), ACCENT)
    label(screen, small, world.scenario_name[:47], (x, 56), MUTED)
    label(screen, small, "СОСТОЯНИЯ ОХРАНЫ", (x, 94), (129, 151, 165))
    y = 120
    for guard in world.guards.values():
        color = STATE_COLORS[guard.state]
        pygame.draw.rect(screen, (26, 40, 53), (x, y, 405, 86), border_radius=12)
        pygame.draw.rect(screen, color, (x, y, 4, 86), border_radius=2)
        label(screen, font, guard.name.upper(), (x + 16, y + 12))
        label(screen, small, STATE_NAMES[guard.state], (x + 94, y + 14), color)
        label(screen, small, "Последнее правило: " + guard.latest_rule[:39], (x + 16, y + 47), MUTED)
        y += 98
    label(screen, small, "ФАКТЫ ИИ", (x, y + 4), (129, 151, 165))
    y += 29
    for guard in world.guards.values():
        facts = ", ".join(world.facts_known_by(guard))
        label(screen, small, f"{guard.name}: {facts[:53]}", (x, y), WHITE)
        y += 22
    y += 6
    alarm_text = "АКТИВНА · охрана обменялась сигналом" if world.alarm else "нет"
    label(screen, small, f"ОБЩАЯ ТРЕВОГА: {alarm_text}", (x, y), (255, 139, 142) if world.alarm else ACCENT)
    y += 34
    label(screen, small, "ПОСЛЕДНИЙ ВЫВОД ПРАВИЛ", (x, y), (129, 151, 165))
    y += 25
    for entry in world.last_engine_log[-3:]:
        rule = entry.split(" [P", 1)[0]
        template = rule.rsplit("_", 1)[0] if rule.endswith(("_g1", "_g2")) else rule
        effect = RULE_EFFECTS.get(template, "обновление фактов")
        label(screen, small, f"{rule} → {effect}"[:54], (x, y), (222, 209, 173))
        y += 20
    y = max(y + 9, 493)
    label(screen, small, "СОБЫТИЯ", (x, y), (129, 151, 165))
    y += 23
    for event in world.events[:4]:
        label(screen, small, event[:59], (x, y), WHITE)
        y += 20
    controls_y = 642
    pygame.draw.line(screen, (45, 63, 77), (x, controls_y - 10), (SCREEN_W - 22, controls_y - 10), 1)
    label(screen, small, "WASD двигаться · SPACE шум · E дверь · L свет", (x, controls_y), MUTED)
    label(screen, small, "1–7 сценарии · R перезапуск · ESC выход", (x, controls_y + 23), MUTED)


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Stealth / Rule AI — лабораторная №3")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("segoeui", 20, bold=True)
    small = pygame.font.SysFont("segoeui", 14)
    world = World()
    paused = True
    demo = 1
    load_demo(world, demo)
    player_speed = 180
    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return
                if event.key == pygame.K_RETURN:
                    paused = False
                elif event.key == pygame.K_r:
                    load_demo(world, demo)
                    paused = True
                elif pygame.K_1 <= event.key <= pygame.K_6:
                    demo = event.key - pygame.K_0
                    load_demo(world, demo)
                    paused = True
                elif event.key == pygame.K_SPACE:
                    world.set_noise(world.player)
                elif event.key == pygame.K_e:
                    world.open_door()
                elif event.key == pygame.K_l:
                    world.toggle_light()
        keys = pygame.key.get_pressed()
        dx = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        dy = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
        if dx or dy:
            length = math.hypot(dx, dy)
            candidate = (
                world.player[0] + dx / length * player_speed * dt,
                world.player[1] + dy / length * player_speed * dt,
            )
            if not any(x <= candidate[0] <= x + w and y <= candidate[1] <= y + h for x, y, w, h in WALLS):
                world.player = candidate
        if not paused:
            world.update(dt)
        draw_scene(screen, world, font, small)
        draw_panel(screen, world, font, small)
        if paused:
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((5, 10, 18, 105))
            screen.blit(veil, (0, 0))
            pygame.draw.rect(screen, (17, 28, 40), (201, 225, 500, 150), border_radius=20)
            pygame.draw.rect(screen, (61, 89, 100), (201, 225, 500, 150), 1, border_radius=20)
            label(screen, font, "ЛАБОРАТОРНАЯ №3 · ЛОГИЧЕСКИЙ ИИ", (239, 252), WHITE)
            label(screen, small, "Нажмите ENTER, чтобы начать. Сценарии 1–6 доступны сразу.", (239, 294), MUTED)
            label(screen, small, "Смотрите на панель справа: правило объясняет каждый переход.", (239, 321), ACCENT)
        pygame.display.flip()


if __name__ == "__main__":
    main()
