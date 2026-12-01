"""Rule base for two cooperating stealth guards."""

from __future__ import annotations

from .engine import Engine, Fact, Rule


def has(facts: set[Fact], *pattern: object) -> bool:
    return tuple(pattern) in facts


def state_is(facts: set[Fact], guard: str, state: str) -> bool:
    return has(facts, "state", guard, state)


def set_state(facts: set[Fact], guard: str, state: str) -> None:
    facts.difference_update({item for item in facts if item[:2] == ("state", guard)})
    facts.add(("state", guard, state))


def set_goal(facts: set[Fact], guard: str, x: int, y: int) -> None:
    if ("goal", guard, x, y) not in facts:
        facts.discard(("at_goal", guard))
    facts.difference_update({item for item in facts if item[:2] == ("goal", guard)})
    facts.add(("goal", guard, x, y))


def build(guards: tuple[str, ...] = ("g1", "g2")) -> Engine:
    e = Engine()
    for guard in guards:
        e.assert_fact("state", guard, "patrol")
        e.assert_fact("guard", guard)

        e.add(
            Rule(
                f"see_player_{guard}",
                lambda f, g=guard: has(f, "sees", g, "player") and not state_is(f, g, "chase"),
                lambda f, g=guard: set_state(f, g, "chase"),
                100,
                f"{guard} видит игрока: немедленно начать преследование",
            )
        )
        e.add(
            Rule(
                f"hear_noise_{guard}",
                lambda f, g=guard: (
                    has(f, "hears", g, "noise") and state_is(f, g, "patrol") and not has(f, "at_goal", g) and not has(f, "investigate_timeout", g)
                ),
                lambda f, g=guard: (set_state(f, g, "investigate"), set_goal(f, g, *noise_position(f))),
                70,
                f"{guard} слышит шум и направляется к источнику",
            )
        )
        e.add(
            Rule(
                f"lost_sight_{guard}",
                lambda f, g=guard: state_is(f, g, "chase") and not has(f, "sees", g, "player") and not state_is(f, g, "search"),
                lambda f, g=guard: (set_state(f, g, "search"), copy_last_seen_to_goal(f, g)),
                85,
                f"{guard} потерял цель и проверяет последнюю известную позицию",
            )
        )
        e.add(
            Rule(
                f"dark_cover_{guard}",
                lambda f, g=guard: has(f, "hidden", "player") and state_is(f, g, "chase") and not has(f, "sees", g, "player"),
                lambda f, g=guard: (set_state(f, g, "search"), copy_last_seen_to_goal(f, g)),
                98,
                f"темнота скрывает игрока; {guard} переходит к поиску",
            )
        )
        e.add(
            Rule(
                f"alarm_join_{guard}",
                lambda f, g=guard: (
                    has(f, "alarm")
                    and state_is(f, g, "patrol")
                    and not has(f, "sees", g, "player")
                    and not has(f, "search_timeout", g)
                    and not has(f, "alarm_handled", g)
                ),
                lambda f, g=guard: (set_state(f, g, "search"), copy_alarm_target(f, g), f.add(("alarm_handled", g))),
                75,
                f"{guard} получает общую тревогу и проверяет место обнаружения",
            )
        )
        e.add(
            Rule(
                f"door_noise_{guard}",
                lambda f, g=guard: has(f, "door_opened") and has(f, "near_door", g) and not has(f, "hears", g, "noise"),
                lambda f, g=guard: (
                    f.add(("hears", g, "noise")),
                    f.add(("noise_at", *door_position(f))),
                    set_goal(f, g, *door_position(f)),
                ),
                60,
                f"открытая дверь создаёт шум, слышимый {guard}",
            )
        )
        e.add(
            Rule(
                f"light_out_{guard}",
                lambda f, g=guard: has(f, "light_switched_off") and has(f, "near_switch", g) and state_is(f, g, "patrol"),
                lambda f, g=guard: (set_state(f, g, "investigate"), set_goal(f, g, *switch_position(f))),
                65,
                f"{guard} проверяет выключенный свет",
            )
        )
        e.add(
            Rule(
                f"search_noise_{guard}",
                lambda f, g=guard: has(f, "hears", g, "noise") and state_is(f, g, "search"),
                lambda f, g=guard: (set_state(f, g, "investigate"), set_goal(f, g, *noise_position(f))),
                80,
                f"новый шум отвлекает {guard} от поиска",
            )
        )
        e.add(
            Rule(
                f"search_expired_{guard}",
                lambda f, g=guard: state_is(f, g, "search") and has(f, "search_timeout", g),
                lambda f, g=guard: (set_state(f, g, "patrol"), f.discard(("goal", g, *goal_position(f, g)))),
                30,
                f"время поиска {guard} истекло: возврат к патрулю",
            )
        )
        e.add(
            Rule(
                f"investigate_arrived_{guard}",
                lambda f, g=guard: state_is(f, g, "investigate") and (has(f, "at_goal", g) or has(f, "investigate_timeout", g)),
                lambda f, g=guard: (set_state(f, g, "patrol"), clear_goal(f, g)),
                25,
                f"{guard} проверил источник и возвращается к маршруту",
            )
        )
        e.add(
            Rule(
                f"search_arrived_{guard}",
                lambda f, g=guard: state_is(f, g, "search") and has(f, "at_goal", g) and not has(f, "alarm"),
                lambda f, g=guard: (set_state(f, g, "patrol"), clear_goal(f, g)),
                20,
                f"{guard} закончил проверку последней позиции",
            )
        )
        e.add(
            Rule(
                f"raise_alarm_{guard}",
                lambda f, g=guard: state_is(f, g, "chase") and not has(f, "alarm"),
                lambda f, g=guard: (f.add(("alarm",)), f.add(("alarm_handled", g))),
                95,
                f"{guard} поднимает общую тревогу для напарника",
            )
        )

    e.add(
        Rule(
            "alarm_reset",
            lambda f: has(f, "alarm") and all(state_is(f, g, "patrol") for g in guards) and not any(item[:1] == ("sees",) for item in f),
            lambda f: f.discard(("alarm",)),
            110,
            "оба охранника вернулись к патрулю: тревога сброшена",
        )
    )
    return e


def _position(facts: set[Fact], name: str, default: tuple[int, int]) -> tuple[int, int]:
    item = next((fact for fact in sorted(facts, key=repr) if fact[:1] == (name,)), None)
    return (int(item[1]), int(item[2])) if item else default


def noise_position(facts: set[Fact]) -> tuple[int, int]:
    return _position(facts, "noise_at", (470, 300))


def door_position(facts: set[Fact]) -> tuple[int, int]:
    return _position(facts, "door_at", (400, 300))


def switch_position(facts: set[Fact]) -> tuple[int, int]:
    return _position(facts, "switch_at", (460, 180))


def goal_position(facts: set[Fact], guard: str) -> tuple[int, int]:
    item = next((fact for fact in facts if fact[:2] == ("goal", guard)), None)
    return (int(item[2]), int(item[3])) if item else (0, 0)


def copy_last_seen_to_goal(facts: set[Fact], guard: str) -> None:
    item = next((fact for fact in facts if fact[:2] == ("last_seen", guard)), None)
    if item:
        set_goal(facts, guard, int(item[2]), int(item[3]))


def copy_alarm_target(facts: set[Fact], guard: str) -> None:
    item = next((fact for fact in facts if fact[:1] == ("alarm_at",)), None)
    if item:
        set_goal(facts, guard, int(item[1]), int(item[2]))
    else:
        copy_last_seen_to_goal(facts, guard)


def clear_goal(facts: set[Fact], guard: str) -> None:
    facts.difference_update({item for item in facts if item[:2] == ("goal", guard)})
