from game.main import load_demo
from game.scenarios_run import SCENARIOS, run_scenario
from game.world import World
from rules.engine import Engine, Rule
from rules.guard_rules import build


def test_forward_chaining_uses_priority_and_fires_once_per_transition():
    engine = Engine()
    engine.assert_fact("visible")
    engine.add(Rule("low", lambda facts: ("visible",) in facts, lambda facts: facts.add(("noticed",)), 1, "low"))
    engine.add(Rule("high", lambda facts: ("visible",) in facts, lambda facts: facts.add(("alert",)), 5, "high"))
    fired = engine.run()
    assert fired == ["high", "low"]
    assert ("alert",) in engine.facts and ("noticed",) in engine.facts


def test_two_guards_share_alarm_and_change_world_behavior():
    world = World()
    world.player = (295, 300)
    world.guards["g1"].x, world.guards["g1"].y = (140, 300)
    world.guards["g1"].heading = 0
    world.guards["g2"].x, world.guards["g2"].y = (760, 470)
    world.guards["g2"].heading = 3.14
    world.update(1 / 60)
    assert world.alarm
    assert world.guards["g1"].state == "chase"
    assert world.guards["g2"].state == "search"
    assert "see_player_g1" in world.fired_rules
    assert "alarm_join_g2" in world.fired_rules


def test_noise_rule_moves_guard_toward_source():
    world = World()
    guard = world.guards["g2"]
    guard.x, guard.y = 790, 320
    world.set_noise((700, 320))
    world.update(1 / 60)
    assert guard.state == "investigate"
    assert guard.goal == (700, 320)
    assert "hear_noise_g2" in world.fired_rules


def test_guard_routes_around_wall_to_alarm_target():
    world = World()
    guard = world.guards["g2"]
    guard.state = "search"
    guard.x, guard.y = 700, 450
    guard.goal = (450, 300)
    original = (guard.x, guard.y)
    for _ in range(60):
        world._move_guard(guard, 1 / 30)
    assert (guard.x, guard.y) != original
    assert guard.x < original[0]


def test_each_visual_demo_triggers_its_intended_rule():
    expected = {
        1: ("chase", "search", "see_player_g1"),
        2: ("patrol", "investigate", "hear_noise_g2"),
        3: ("search", "patrol", "dark_cover_g1"),
        4: ("search", "search", "lost_sight_g1"),
        5: ("investigate", "patrol", "door_noise_g1"),
        6: ("patrol", "investigate", "light_out_g2"),
    }
    for number, (g1_state, g2_state, rule) in expected.items():
        world = World()
        load_demo(world, number)
        world.update(1 / 60)
        assert (world.guards["g1"].state, world.guards["g2"].state) == (g1_state, g2_state)
        assert rule in world.fired_rules


def test_shared_alarm_sends_second_guard_to_search_in_rule_engine():
    engine = build()
    engine.assert_fact("sees", "g1", "player")
    engine.assert_fact("last_seen", "g1", 420, 310)
    fired = engine.run()
    assert ("state", "g1", "chase") in engine.facts
    assert ("alarm",) in engine.facts
    assert ("state", "g2", "search") in engine.facts
    assert "see_player_g1" in fired and "alarm_join_g2" in fired


def test_each_saved_scenario_passes_and_has_log():
    for path in sorted(SCENARIOS.glob("*.json")):
        passed, output = run_scenario(path, save=False)
        assert passed, output
        assert "Исходные факты:" in output and "Цепочка вывода:" in output
        assert "Результат проверки: OK" in output


def test_more_than_ten_unique_behavior_rules():
    engine = build()
    templates = {rule.name.rsplit("_", 1)[0] for rule in engine.rules if not rule.name.endswith("reset")}
    assert len(engine.rules) >= 20
    assert len(templates) >= 10
