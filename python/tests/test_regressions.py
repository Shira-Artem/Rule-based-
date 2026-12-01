import math

from game.main import load_demo
from game.world import World, line_of_sight, segment_hits_rect
from rules.guard_rules import build


def test_lost_target_uses_memory_instead_of_current_hidden_player():
    world = World(player=(450, 90))
    guard = world.guards["g1"]
    guard.state, guard.last_seen, guard.goal = "chase", (190, 300), (450, 300)
    world.update(0.01)
    assert guard.state == "search"
    assert guard.goal == (190, 300)


def test_close_visible_player_in_dark_does_not_cycle_rules():
    world = World(player=(150, 110), lights_on=False)
    guard = world.guards["g1"]
    guard.heading = 0
    for _ in range(20):
        world.update(0.01)
        assert guard.state == "chase"
        assert not any("STOP:" in entry for entry in world.last_engine_log)


def test_search_finishes_and_alarm_stays_cleared_across_frames():
    world = World(player=(450, 90), lights_on=False, alarm=True)
    for guard in world.guards.values():
        guard.state = "search"
        guard.alarm_handled = True
    for _ in range(200):
        world.update(0.05)
    assert not world.alarm
    assert all(guard.state == "patrol" for guard in world.guards.values())
    assert not any("STOP:" in entry for entry in world.trace)


def test_persistent_noise_does_not_loop_on_arrival():
    world = World(player=(450, 90))
    guard = world.guards["g1"]
    guard.x, guard.y, guard.heading = 150, 300, math.pi
    world.set_noise((160, 300), duration=2)
    for _ in range(150):
        world.update(0.05)
    assert guard.state == "patrol"
    assert not any("STOP:" in entry for entry in world.trace)


def test_walls_block_sight_and_reject_endpoints_inside_wall():
    assert not line_of_sight((200, 150), (350, 150))
    assert line_of_sight((200, 300), (350, 300))
    assert segment_hits_rect((0, 0), (10, 0), (10, -1, 2, 2))


def test_investigation_ends_even_when_goal_is_unreachable():
    world = World(player=(450, 90), lights_on=False)
    guard = world.guards["g1"]
    guard.state, guard.goal = "investigate", (0, 0)
    for _ in range(200):
        world.update(0.05)
    assert guard.state == "patrol"


def test_all_seven_visual_presets_are_valid():
    for number in range(1, 8):
        world = World()
        load_demo(world, number)
        for _ in range(80):
            world.update(0.05)
            assert all(len([f for f in world.last_facts if f[:2] == ("state", g)]) == 1 for g in world.guards)
            assert not any("STOP:" in entry for entry in world.last_engine_log)


def test_new_goal_invalidates_arrival_at_previous_goal():
    engine = build()
    engine.facts.update({("at_goal", "g1"), ("door_opened",), ("near_door", "g1"), ("goal", "g1", 110, 110)})
    engine.run()
    assert ("state", "g1", "investigate") in engine.facts
    assert ("goal", "g1", 400, 300) in engine.facts


def test_visual_lost_target_demo_returns_to_patrol_and_clears_alarm():
    world = World()
    load_demo(world, 4)
    observed = set()
    for _ in range(220):
        world.update(0.05)
        observed.add(world.guards["g1"].state)
    assert "search" in observed and "patrol" in observed
    assert not world.alarm
    assert all(g.state == "patrol" for g in world.guards.values())
