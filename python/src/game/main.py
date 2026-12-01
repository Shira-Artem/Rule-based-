"""Top-down stealth demonstration with an explainable AI sidebar."""

from __future__ import annotations

import math

import pygame

from .scenarios_run import RESULTS
from .world import HEIGHT, WALLS, WIDTH, World, line_of_sight

SCREEN_W, SCREEN_H = 1460, 820
PANEL_X = 920
BG = (12, 19, 29)
FLOOR = (26, 39, 52)
WALL = (67, 83, 97)
WHITE = (231, 237, 239)
MUTED = (173, 190, 202)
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
        4: ((450, 90), (250, 300), (780, 480), 0.0, math.pi, True, "04 · Потеря цели → поиск → патруль"),
        5: ((450, 90), (180, 300), (780, 480), 0.0, math.pi, True, "05 · Дверь создаёт шум"),
        7: ((450, 90), (120, 120), (780, 480), 0.0, math.pi, True, "07 · Завершение тревоги"),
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
    if number == 7:
        world.alarm = True
        for guard in world.guards.values():
            guard.alarm_handled = True
    elif number == 4:
        guard = world.guards["g1"]
        guard.state = "chase"
        guard.last_seen = (250, 300)
        guard.alarm_handled = True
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
    radius, half_angle = (300 if visible else 65), math.radians(58)
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    color = STATE_COLORS[guard.state]
    points = [(guard.x, guard.y)]
    for i in range(25):
        angle = guard.heading - half_angle + 2 * half_angle * i / 24
        end = (guard.x + math.cos(angle) * radius, guard.y + math.sin(angle) * radius)
        if not line_of_sight(guard.pos, end):
            lo, hi = 0.0, float(radius)
            for _ in range(10):
                middle = (lo + hi) / 2
                point = (guard.x + math.cos(angle) * middle, guard.y + math.sin(angle) * middle)
                if line_of_sight(guard.pos, point):
                    lo = middle
                else:
                    hi = middle
            end = (guard.x + math.cos(angle) * lo, guard.y + math.sin(angle) * lo)
        points.append(end)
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
    top = "ОБЩАЯ ТРЕВОГА" if world.alarm else "ОБЪЕКТ · СЕКТОР 04"
    pygame.draw.rect(screen, (112, 34, 45) if world.alarm else (21, 34, 45), (20, 18, 230, 34), border_radius=9)
    label(screen, small, top, (33, 27), (255, 160, 158) if world.alarm else ACCENT)


REASONS = {
    "see_player": "Игрок в секторе зрения, стены не мешают.",
    "raise_alarm": "Игрок обнаружен: передаю сигнал напарнику.",
    "alarm_join": "Получен сигнал напарника: проверяю место.",
    "hear_noise": "Слышу шум: иду проверять его источник.",
    "lost_sight": "Игрок исчез: иду к последней позиции.",
    "dark_cover": "Свет выключен: цель скрылась в темноте.",
    "search_noise": "Во время поиска услышал новый шум.",
    "light_out": "Погас свет: проверяю выключатель.",
    "search_expired": "Поиск завершён: возвращаюсь на маршрут.",
    "investigate_arrived": "Проверка завершена: возвращаюсь на маршрут.",
    "search_arrived": "Проверил последнюю известную позицию.",
}


def template_name(rule: str) -> str:
    return rule.rsplit("_", 1)[0] if rule.endswith(("_g1", "_g2")) else rule


def draw_panel(screen: pygame.Surface, world: World, font: pygame.font.Font, small: pygame.font.Font) -> None:
    pygame.draw.rect(screen, (17, 27, 39), (PANEL_X, 0, SCREEN_W - PANEL_X, SCREEN_H))
    x, width = PANEL_X + 22, SCREEN_W - PANEL_X - 44
    label(screen, font, "ОХРАНА / ЛОГИКА РЕШЕНИЙ", (x, 22), ACCENT)
    label(screen, small, world.scenario_name, (x, 57), WHITE)
    color = STATE_COLORS["chase"] if world.alarm else ACCENT
    pygame.draw.rect(screen, (32, 45, 59), (x, 91, width, 43), border_radius=10)
    label(screen, small, "ТРЕВОГА: " + ("общая · напарник предупреждён" if world.alarm else "нет · штатный режим"), (x + 13, 103), color)
    for index, guard in enumerate(world.guards.values()):
        y = 152 + index * 190
        color = STATE_COLORS[guard.state]
        pygame.draw.rect(screen, (27, 42, 56), (x, y, width, 174), border_radius=14)
        pygame.draw.rect(screen, color, (x, y + 15, 4, 144), border_radius=2)
        label(screen, font, guard.name.upper(), (x + 16, y + 12), color)
        label(screen, small, STATE_NAMES[guard.state], (x + 78, y + 15), color)
        reason = REASONS.get(template_name(guard.latest_rule), "Следую по точкам патрульного маршрута.")
        label(screen, small, reason, (x + 16, y + 48), WHITE)
        label(screen, small, "Правило: " + guard.latest_rule, (x + 16, y + 75), MUTED)
        label(screen, small, "Факты: " + ", ".join(world.facts_known_by(guard)), (x + 16, y + 103), MUTED)
        target = f"Цель: {int(guard.goal[0])}, {int(guard.goal[1])}" if guard.goal else "Цель: маршрут патруля"
        if guard.state == "search":
            target += f"   · осталось {max(0, 6 - (world.elapsed - guard.state_since)):.1f} с"
        label(screen, small, target, (x + 16, y + 132), color)
    label(screen, small, "ЦЕПОЧКА ВЫВОДА · последнее решение", (x, 540), ACCENT)
    for index, entry in enumerate(world.last_engine_log[-3:]):
        rule = entry.split(" [P", 1)[0]
        effect = RULE_EFFECTS.get(template_name(rule), "обновление фактов")
        label(screen, small, f"{rule} → {effect}", (x, 569 + index * 24), WHITE)
    label(screen, small, "ЖУРНАЛ СОБЫТИЙ", (x, 659), ACCENT)
    for index, event in enumerate(world.events[:4]):
        label(screen, small, event, (x, 688 + index * 24), MUTED)
    label(screen, small, "F5 · сохранить полный журнал в results/", (x, 790), MUTED)


def save_session(world: World) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "last_session.log").write_text(
        world.scenario_name + "\n" + "\n".join(world.trace) + f"\nfinal: {[(g.name, g.state) for g in world.guards.values()]}\n", encoding="utf-8"
    )


def draw_footer(screen: pygame.Surface, world: World, font: pygame.font.Font, small: pygame.font.Font) -> None:
    label(screen, font, "УПРАВЛЕНИЕ", (30, 629), ACCENT)
    label(screen, small, "WASD · движение   SPACE · шум   E · дверь   L · свет", (30, 668), WHITE)
    label(screen, small, "1–7 · сценарии   ENTER · начать   P · пауза   R · заново   ESC · выход", (30, 701), MUTED)
    label(screen, small, "Зелёный: патруль  ·  Жёлтый: проверка  ·  Красный: погоня  ·  Синий: поиск", (30, 749), MUTED)
    label(
        screen,
        small,
        "Свет: " + ("ВКЛ · дальность 300" if world.lights_on else "ВЫКЛ · дальность 65") + "   |   Время: " + f"{world.elapsed:.1f} с",
        (30, 785),
        ACCENT,
    )


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Stealth / Rule AI — лабораторная №3")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.SCALED)
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("segoeui", 20, bold=True)
    small = pygame.font.SysFont("segoeui", 17)
    world = World()
    paused = True
    demo = 1
    load_demo(world, demo)
    player_speed = 180
    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_session(world)
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    save_session(world)
                    pygame.quit()
                    return
                if event.key == pygame.K_RETURN:
                    paused = False
                elif event.key == pygame.K_r:
                    load_demo(world, demo)
                    paused = True
                elif event.key == pygame.K_p:
                    paused = not paused
                elif event.key == pygame.K_F5:
                    save_session(world)
                    world.events.insert(0, "Журнал сохранён: results/last_session.log")
                elif pygame.K_1 <= event.key <= pygame.K_7:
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
        if (dx or dy) and not paused:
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
        draw_footer(screen, world, font, small)
        if paused:
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((5, 10, 18, 105))
            screen.blit(veil, (0, 0))
            pygame.draw.rect(screen, (17, 28, 40), (151, 225, 600, 165), border_radius=20)
            pygame.draw.rect(screen, (61, 89, 100), (151, 225, 600, 165), 1, border_radius=20)
            label(screen, font, "ЛАБОРАТОРНАЯ №3 · ЛОГИЧЕСКИЙ ИИ", (175, 252), WHITE)
            label(screen, small, "Нажмите ENTER, чтобы начать. Сценарии: 1–7. Пауза: P.", (175, 294), MUTED)
            label(screen, small, "Смотрите на панель справа: правило объясняет каждый переход.", (175, 331), ACCENT)
        pygame.display.flip()


if __name__ == "__main__":
    main()
