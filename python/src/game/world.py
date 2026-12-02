"""Deterministic game model: sensing, rule inference, and guard movement."""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass, field

from rules.engine import Fact
from rules.guard_rules import build

WIDTH, HEIGHT = 900, 600
# Three sectors with north, middle and south escape routes.
COVER = [(80, 190, 90, 45), (100, 360, 80, 40), (380, 140, 110, 50), (390, 410, 110, 50), (690, 210, 90, 45), (700, 360, 80, 40)]
WALLS = [
    (0, 0, WIDTH, 22),
    (0, HEIGHT - 22, WIDTH, 22),
    (0, 0, 22, HEIGHT),
    (WIDTH - 22, 0, 22, HEIGHT),
    (260, 100, 20, 110),
    (260, 390, 20, 110),
    (560, 100, 20, 110),
    (560, 390, 20, 110),
    *COVER,
]
SECTORS = {"west": (22, 22, 258, 556), "center": (280, 22, 280, 556), "east": (560, 22, 318, 556)}
SECTOR_NAMES = {"west": "запад", "center": "центр", "east": "восток"}
SWITCHES = {"west": (220, 280), "center": (450, 340), "east": (640, 280)}
DOOR = (430, 300)
INTERACT_DISTANCE = 52
PLAYER_SPEED, SPRINT_SPEED = 180, 230


def sector_at(position: tuple[float, float]) -> str:
    return "west" if position[0] < 280 else "center" if position[0] < 560 else "east"


def walkable(position: tuple[float, float], radius: float = 12) -> bool:
    x, y = position
    return not any(left - radius <= x <= left + width + radius and top - radius <= y <= top + height + radius for left, top, width, height in WALLS)


ROUTES = {
    "g1": [(105, 110), (205, 110), (205, 480), (105, 480)],
    "g2": [(680, 110), (800, 110), (800, 480), (680, 480)],
}


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def segment_hits_rect(a: tuple[float, float], b: tuple[float, float], rect: tuple[int, int, int, int]) -> bool:
    # Exact slab intersection, including segment endpoints and grazing walls.
    left, top, width, height = rect
    lower, upper = 0.0, 1.0
    for origin, delta, minimum, maximum in (
        (a[0], b[0] - a[0], left, left + width),
        (a[1], b[1] - a[1], top, top + height),
    ):
        if abs(delta) < 1e-9:
            if not minimum <= origin <= maximum:
                return False
        else:
            entry, exit_ = sorted(((minimum - origin) / delta, (maximum - origin) / delta))
            lower, upper = max(lower, entry), min(upper, exit_)
            if lower > upper:
                return False
    return True


def line_of_sight(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return not any(segment_hits_rect(a, b, wall) for wall in WALLS)


def navigation_clear(a: tuple[float, float], b: tuple[float, float]) -> bool:
    """Sweep the guard's entire body along a segment, including both endpoints."""
    return not any(segment_hits_rect(a, b, (x - 8, y - 8, w + 16, h + 16)) for x, y, w, h in WALLS)


def grid_path(start: tuple[float, float], end: tuple[float, float]) -> list[tuple[float, float]]:
    """Connect actual positions to reachable grid nodes, then search safe edges."""
    if not walkable(start, 8) or not walkable(end, 8):
        return []
    step, origin, max_x, max_y = 20, 30, 42, 27

    def center(node: tuple[int, int]) -> tuple[float, float]:
        return origin + node[0] * step, origin + node[1] * step

    clear_nodes = {(x, y) for x in range(max_x + 1) for y in range(max_y + 1) if walkable(center((x, y)), 8)}

    def connector(position: tuple[float, float]) -> tuple[int, int] | None:
        # A nearest cell may be across a corner. Check the complete connecting segment.
        return next((node for node in sorted(clear_nodes, key=lambda n: (distance(position, center(n)), n)) if navigation_clear(position, center(node))), None)

    source, target = connector(start), connector(end)
    if source is None or target is None:
        return []
    queue = deque([source])
    previous = {source: None}
    while queue and target not in previous:
        current = queue.popleft()
        for neighbor in ((current[0] + 1, current[1]), (current[0] - 1, current[1]), (current[0], current[1] + 1), (current[0], current[1] - 1)):
            if neighbor in clear_nodes and neighbor not in previous and navigation_clear(center(current), center(neighbor)):
                previous[neighbor] = current
                queue.append(neighbor)
    if target not in previous:
        return []
    nodes = []
    cursor = target
    while cursor is not None:
        nodes.append(center(cursor))
        cursor = previous[cursor]
    path = list(reversed(nodes))
    # Keep the first cell: skipping it can cut through a corner before joining the grid.
    if path[-1] != end:
        path.append(end)
    return path


@dataclass
class Guard:
    name: str
    x: float
    y: float
    state: str = "patrol"
    heading: float = 0.0
    route_index: int = 0
    goal: tuple[float, float] | None = None
    state_since: float = 0.0
    last_seen: tuple[int, int] | None = None
    latest_rule: str = "Патрулирует"
    path: list[tuple[float, float]] = field(default_factory=list)
    alarm_handled: bool = False
    path_goal: tuple[float, float] | None = None

    @property
    def pos(self) -> tuple[float, float]:
        return self.x, self.y


@dataclass
class World:
    player: tuple[float, float] = (450, 300)
    guards: dict[str, Guard] = field(
        default_factory=lambda: {
            "g1": Guard("g1", 110, 110, heading=0.0),
            "g2": Guard("g2", 790, 480, heading=math.pi),
        }
    )
    lights_on: bool = True  # Master power for deterministic dark scenarios.
    zone_lights: dict[str, bool] = field(default_factory=lambda: dict.fromkeys(SECTORS, True))
    changed_switch: tuple[int, int] = SWITCHES["center"]
    sprint_noise_at: float = 0.0
    door_opened: bool = False
    door_is_open: bool = False
    light_changed: bool = False
    alarm: bool = False
    noise: tuple[float, float] | None = None
    noise_until: float = 0.0
    elapsed: float = 0.0
    scenario_name: str = "Свободная игра"
    events: list[str] = field(default_factory=list)
    fired_rules: list[str] = field(default_factory=list)
    last_facts: set[Fact] = field(default_factory=set)
    last_engine_log: list[str] = field(default_factory=list)
    alarm_target: tuple[int, int] | None = None
    trace: list[str] = field(default_factory=list)
    started_at: float = field(default_factory=time.monotonic)

    def set_noise(self, position: tuple[float, float], duration: float = 2.0) -> None:
        self.noise = position
        self.noise_until = self.elapsed + duration
        self.events.insert(0, f"Шум в точке ({int(position[0])}, {int(position[1])})")
        self.events[:] = self.events[:8]

    def is_lit(self, position: tuple[float, float]) -> bool:
        return self.lights_on and self.zone_lights[sector_at(position)]

    def nearby_switch(self) -> str | None:
        return next(
            (zone for zone, position in SWITCHES.items() if distance(self.player, position) <= INTERACT_DISTANCE and line_of_sight(self.player, position)), None
        )

    def toggle_light(self) -> bool:
        zone = self.nearby_switch()
        if zone is None:
            self.events.insert(0, "Подойди к выключателю: L работает только рядом.")
            self.events[:] = self.events[:8]
            return False
        self.zone_lights[zone] = not self.zone_lights[zone]
        self.changed_switch = SWITCHES[zone]
        self.light_changed = not self.zone_lights[zone]
        status = "включён" if self.zone_lights[zone] else "выключен"
        self.events.insert(0, f"Свет: {SECTOR_NAMES[zone]} — {status}")
        self.events[:] = self.events[:8]
        return True

    def open_door(self) -> bool:
        if distance(self.player, DOOR) > INTERACT_DISTANCE:
            self.events.insert(0, "Подойди к двери, затем нажми E.")
            self.events[:] = self.events[:8]
            return False
        self.door_opened = True
        self.door_is_open = True
        self.events.insert(0, "Дверь открыта — слышен щелчок")
        self.events[:] = self.events[:8]
        return True

    def move_player(self, dx: float, dy: float, dt: float, sprint: bool = False) -> None:
        length = math.hypot(dx, dy)
        if not length:
            return
        step = (SPRINT_SPEED if sprint else PLAYER_SPEED) * min(max(dt, 0), 0.05)
        # Axis sliding keeps the player's full body out of walls and shelves.
        for axis, delta in ((0, dx / length * step), (1, dy / length * step)):
            candidate = list(self.player)
            candidate[axis] += delta
            if walkable(tuple(candidate)):
                self.player = tuple(candidate)
        if sprint and self.elapsed >= self.sprint_noise_at:
            self.set_noise(self.player, duration=0.8)
            self.sprint_noise_at = self.elapsed + 0.7

    def facts_for_guard(self, guard: Guard) -> set[Fact]:
        facts: set[Fact] = {("state", guard.name, guard.state), ("at", guard.name, int(guard.x), int(guard.y))}
        if guard.last_seen:
            facts.add(("last_seen", guard.name, *guard.last_seen))
        if guard.goal:
            facts.add(("goal", guard.name, int(guard.goal[0]), int(guard.goal[1])))
        return facts

    def _visible(self, guard: Guard) -> bool:
        dx, dy = self.player[0] - guard.x, self.player[1] - guard.y
        dist = math.hypot(dx, dy)
        if dist > (300 if self.is_lit(self.player) else 65) or not line_of_sight(guard.pos, self.player):
            return False
        if dist < 1:
            return True
        facing = (math.cos(guard.heading), math.sin(guard.heading))
        return (facing[0] * dx + facing[1] * dy) / dist >= math.cos(math.radians(58))

    def _sensed_facts(self, guard: Guard) -> set[Fact]:
        facts: set[Fact] = set()
        if self._visible(guard):
            facts.add(("sees", guard.name, "player"))
            guard.last_seen = (int(self.player[0]), int(self.player[1]))
        if not self.is_lit(self.player) and not self._visible(guard):
            facts.add(("hidden", "player"))
        if self.noise and self.elapsed <= self.noise_until and distance(guard.pos, self.noise) <= 330 and line_of_sight(guard.pos, self.noise):
            facts.add(("hears", guard.name, "noise"))
        if guard.state == "investigate" and self.elapsed - guard.state_since >= 8:
            facts.add(("investigate_timeout", guard.name))
        if guard.state == "search" and self.elapsed - guard.state_since >= 6:
            facts.add(("search_timeout", guard.name))
        if guard.goal and distance(guard.pos, guard.goal) <= 14:
            facts.add(("at_goal", guard.name))
        return facts

    def _advance_patrol(self, guard: Guard) -> None:
        route = ROUTES[guard.name]
        if guard.goal is None:
            guard.goal = route[guard.route_index]
        if distance(guard.pos, guard.goal) < 10:
            guard.route_index = (guard.route_index + 1) % len(route)
            guard.goal = route[guard.route_index]

    def _move_guard(self, guard: Guard, dt: float) -> None:
        if guard.state == "patrol":
            self._advance_patrol(guard)
        elif guard.state == "chase":
            guard.goal = self.player
        elif guard.state == "search" and guard.goal is None and guard.last_seen:
            guard.goal = guard.last_seen
        if guard.goal is None:
            return
        if navigation_clear(guard.pos, guard.goal):
            waypoint = guard.goal
            guard.path.clear()
            guard.path_goal = None
        else:
            if guard.path_goal != guard.goal or not guard.path:
                guard.path = grid_path(guard.pos, guard.goal)
                guard.path_goal = guard.goal
            waypoint = guard.path[0] if guard.path else guard.goal
            if guard.path and distance(guard.pos, waypoint) < 1e-6:
                guard.path.pop(0)
                waypoint = guard.path[0] if guard.path else guard.goal
        dx, dy = waypoint[0] - guard.x, waypoint[1] - guard.y
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            if guard.state == "search":
                guard.heading = (guard.heading + dt * 1.2) % math.tau
            return
        guard.heading = math.atan2(dy, dx)
        speed = {"patrol": 66, "investigate": 95, "search": 88, "chase": 125}.get(guard.state, 66)
        step = min(dist, speed * dt)
        nx, ny = guard.x + dx / dist * step, guard.y + dy / dist * step
        if navigation_clear(guard.pos, (nx, ny)):
            guard.x, guard.y = nx, ny
        else:
            guard.path.clear()
            guard.path_goal = None

    def update(self, dt: float, keys: set[str] | None = None) -> None:
        dt = min(max(dt, 0), 0.05)
        self.elapsed += dt
        # Sense and infer at current positions, then apply movement commands.
        engine = build(tuple(self.guards))
        for guard in self.guards.values():
            engine.facts.discard(("state", guard.name, "patrol"))
            engine.facts.update(self.facts_for_guard(guard))
            if guard.alarm_handled:
                engine.assert_fact("alarm_handled", guard.name)
            engine.facts.update(self._sensed_facts(guard))
            if guard.goal:
                engine.assert_fact("goal", guard.name, int(guard.goal[0]), int(guard.goal[1]))
        if self.alarm:
            engine.assert_fact("alarm")
        if self.noise and self.elapsed <= self.noise_until:
            engine.assert_fact("noise_at", int(self.noise[0]), int(self.noise[1]))
        if self.door_opened:
            engine.assert_fact("door_opened")
            engine.assert_fact("door_at", *DOOR)
            for guard in self.guards.values():
                if distance(guard.pos, DOOR) <= 330:
                    engine.assert_fact("near_door", guard.name)
        if self.light_changed:
            engine.assert_fact("light_switched_off")
            engine.assert_fact("switch_at", *self.changed_switch)
            for guard in self.guards.values():
                if distance(guard.pos, self.changed_switch) <= 330:
                    engine.assert_fact("near_switch", guard.name)
        if any(("sees", guard.name, "player") in engine.facts for guard in self.guards.values()):
            self.alarm_target = (int(self.player[0]), int(self.player[1]))
        if self.alarm_target:
            engine.assert_fact("alarm_at", *self.alarm_target)
        initial_facts = sorted(engine.facts, key=repr)
        fired = engine.run()
        if engine.log or not self.trace:
            self.trace.append(f"t={self.elapsed:.2f} facts: {initial_facts}")
            self.trace.extend(engine.log)
            self.trace.append(f"result: {sorted(engine.facts, key=repr)}")
        old_alarm = self.alarm
        for guard in self.guards.values():
            guard.alarm_handled = ("alarm_handled", guard.name) in engine.facts
            state_fact = next(f for f in engine.facts if f[:2] == ("state", guard.name))
            new_state = str(state_fact[2])
            if new_state != guard.state:
                guard.state = new_state
                guard.state_since = self.elapsed
                guard.goal = None
                guard.path.clear()
                state_delta = f"+('state', '{guard.name}', '{new_state}')"
                guard.latest_rule = next(
                    (line.split(" [P", 1)[0] for line in reversed(engine.log) if state_delta in line),
                    "Переход состояния",
                )
                self.events.insert(0, f"{guard.name}: {new_state.upper()} · {guard.latest_rule}")
                self.events[:] = self.events[:8]
            goal = next((f for f in engine.facts if f[:2] == ("goal", guard.name)), None)
            if goal:
                guard.goal = float(goal[2]), float(goal[3])
            elif guard.state in ("patrol", "chase"):
                guard.goal = None
        self.alarm = ("alarm",) in engine.facts
        if not self.alarm:
            for guard in self.guards.values():
                guard.alarm_handled = False
            self.alarm_target = None
        if old_alarm != self.alarm:
            self.events.insert(0, "ОБЩАЯ ТРЕВОГА поднята" if self.alarm else "Тревога сброшена")
            self.events[:] = self.events[:8]
        self.fired_rules = fired
        self.door_opened = False
        self.light_changed = False
        for guard in self.guards.values():
            self._move_guard(guard, dt)
        self.last_facts = set(engine.facts)
        if engine.log:
            self.last_engine_log = engine.log[-4:]
        if self.noise and self.elapsed > self.noise_until:
            self.noise = None

    def facts_known_by(self, guard: Guard) -> list[str]:
        facts = [guard.state.upper()]
        if ("sees", guard.name, "player") in self.last_facts:
            facts.append("sees player")
        if not self.is_lit(self.player):
            facts.append("dark")
        if self.alarm:
            facts.append("alarm")
        if ("hears", guard.name, "noise") in self.last_facts:
            facts.append("hears noise")
        if guard.last_seen:
            facts.append(f"last={guard.last_seen[0]},{guard.last_seen[1]}")
        return facts
