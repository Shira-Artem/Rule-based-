"""Top-down stealth demonstration with an explainable AI sidebar."""

from __future__ import annotations

import math

import pygame

from .scenarios_run import RESULTS
from .world import COVER, DOOR, HEIGHT, INTERACT_DISTANCE, ROUTES, SECTOR_NAMES, SECTORS, SWITCHES, WALLS, WIDTH, World, line_of_sight, sector_at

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
    if number == 0:
        world.scenario_name = "00 · Свободная игра — спрячься от охраны"
        return
    presets = {
        1: ((295, 300), (140, 300), (760, 470), 0.0, math.pi, True, "01 · Заметил игрока → тревога"),
        2: ((440, 300), (100, 100), (700, 300), 0.0, math.pi / 2, True, "02 · Шум в правом крыле"),
        3: ((450, 300), (120, 120), (780, 480), 0.0, math.pi, False, "03 · Игрок в тёмной зоне"),
        4: ((450, 90), (250, 300), (780, 480), 0.0, math.pi, True, "04 · Потеря цели → поиск → патруль"),
        5: ((450, 340), (180, 300), (780, 480), math.pi, math.pi, True, "05 · Дверь создаёт шум"),
        7: ((450, 90), (120, 120), (780, 480), 0.0, math.pi, True, "07 · Завершение тревоги"),
        6: ((450, 340), (120, 120), (700, 300), 0.0, math.pi, True, "06 · Выключатель освещения"),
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


def draw_cone(screen: pygame.Surface, guard, world: World) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    color = STATE_COLORS[guard.state]
    for zone, rect in SECTORS.items():
        radius = 300 if world.lights_on and world.zone_lights[zone] else 65
        points = [guard.pos]
        for i in range(49):
            angle = guard.heading - math.radians(58) + math.radians(116) * i / 48
            lo, hi = 0.0, float(radius)
            for _ in range(10):
                middle = (lo + hi) / 2
                point = (guard.x + math.cos(angle) * middle, guard.y + math.sin(angle) * middle)
                if line_of_sight(guard.pos, point):
                    lo = middle
                else:
                    hi = middle
            points.append((guard.x + math.cos(angle) * lo, guard.y + math.sin(angle) * lo))
        overlay.set_clip(rect)
        pygame.draw.polygon(overlay, (*color, 36), points)
        pygame.draw.lines(overlay, (*color, 100), False, points, 1)
    overlay.set_clip(None)
    screen.blit(overlay, (0, 0))


def draw_scene(screen: pygame.Surface, world: World, font: pygame.font.Font, small: pygame.font.Font) -> None:
    screen.fill(BG)
    pygame.draw.rect(screen, FLOOR, (0, 0, WIDTH, HEIGHT), border_radius=14)
    # Visible sector boundaries reflect the actual target illumination model.
    for zone, rect in SECTORS.items():
        on = world.lights_on and world.zone_lights[zone]
        pygame.draw.rect(screen, (37, 46, 54) if on else (12, 22, 38), rect)
        label(screen, small, SECTOR_NAMES[zone].upper() + (" · СВЕТ" if on else " · ТЕНЬ"), (rect[0] + 14, 77), MUTED)
    for guard in world.guards.values():
        draw_cone(screen, guard, world)
    # Room grid and zone labels
    for x in range(38, WIDTH, 40):
        pygame.draw.line(screen, (33, 47, 59), (x, 22), (x, HEIGHT - 22), 1)
    for y in range(38, HEIGHT, 40):
        pygame.draw.line(screen, (33, 47, 59), (22, y), (WIDTH - 22, y), 1)
    label(screen, small, "ЗАПАДНОЕ КРЫЛО", (45, 35), (91, 117, 132))
    label(screen, small, "ЦЕНТРАЛЬНЫЙ ЗАЛ", (340, 35), (91, 117, 132))
    label(screen, small, "ВОСТОЧНОЕ КРЫЛО", (650, 35), (91, 117, 132))
    for x, y, w, h in WALLS:
        pygame.draw.rect(screen, WALL, (x, y, w, h), border_radius=4)
        pygame.draw.rect(screen, (91, 110, 124), (x, y, w, h), 1, border_radius=4)
    for left, top, width, height in COVER:
        pygame.draw.rect(screen, (90, 77, 62), (left, top, width, height), border_radius=5)
        pygame.draw.rect(screen, (151, 129, 98), (left, top, width, height), 2, border_radius=5)
        pygame.draw.line(screen, (120, 103, 80), (left + width // 2, top + 5), (left + width // 2, top + height - 5), 2)
        label(screen, small, "укрытие", (left, top + height + 5), (181, 165, 139))
    door_color = ACCENT if world.door_is_open else (218, 166, 92)
    pygame.draw.rect(screen, door_color, (int(DOOR[0]) - 8, int(DOOR[1]) - 20, 16, 40), border_radius=4)
    label(screen, small, "E · дверь", (450, 290), MUTED)
    for zone, position in SWITCHES.items():
        near = world.nearby_switch() == zone
        on = world.lights_on and world.zone_lights[zone]
        color = (255, 213, 122) if on else (123, 158, 211)
        pygame.draw.circle(screen, color, position, 10)
        pygame.draw.circle(screen, ACCENT if near else color, position, 20, 2)
        if near:
            pygame.draw.circle(screen, (*ACCENT,), position, INTERACT_DISTANCE, 1)
        label(screen, small, "L · " + ("выключить" if on else "включить"), (position[0] - 48, position[1] + 25), ACCENT if near else MUTED)
    for route in ROUTES.values():
        # Waypoints only: the NPC navigates around the shelves between them.
        for point in route:
            pygame.draw.circle(screen, (93, 128, 132), point, 3)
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
        if guard.state == "search" and guard.goal and math.dist(guard.pos, guard.goal) < 2:
            reason = "Осматриваю точку: жду завершения поиска."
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
    zone = sector_at(world.player)
    exposed = any(("sees", g, "player") in world.last_facts for g in world.guards)
    status = (
        "ТЕБЯ ВИДЯТ — разорви обзор за шкафом"
        if exposed
        else "В ТЕНИ — заметят только с 65 px"
        if not world.is_lit(world.player)
        else "НА СВЕТУ — обзор охраны до 300 px"
    )
    label(screen, font, status, (30, 620), STATE_COLORS["chase"] if exposed else ACCENT)
    near = world.nearby_switch()
    hint = "L · переключить свет: " + SECTOR_NAMES[near] if near else "К выключателям нужно подойти. Жёлтые / синие кружки — свет."
    label(screen, small, hint, (30, 659), WHITE)
    label(screen, small, "WASD · идти   SHIFT · бежать (шумно)   SPACE · шум   E · дверь рядом", (30, 692), MUTED)
    label(screen, small, "0 · свободная игра   1–7 · примеры   P · пауза   R · заново   ESC · выход", (30, 725), MUTED)
    label(screen, small, "Спрячься за шкафом → смени проход → пережди 6 секунд поиска.", (30, 758), WHITE)
    label(
        screen,
        small,
        f"Сектор: {SECTOR_NAMES[zone]}   |   Свет: {'включён' if world.is_lit(world.player) else 'выключен'}   |   Время: {world.elapsed:.1f} с",
        (30, 792),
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
    demo = 0
    load_demo(world, demo)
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
                elif pygame.K_0 <= event.key <= pygame.K_7:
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
            world.move_player(dx, dy, dt, sprint=keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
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
            label(screen, small, "ENTER · начать. L рядом с кругом — выключить свет.", (175, 294), MUTED)
            label(screen, small, "Шкафы прерывают обзор. Обходите их и меняйте проход.", (175, 331), ACCENT)
        pygame.display.flip()


if __name__ == "__main__":
    main()
