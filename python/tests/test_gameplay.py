"""Gameplay contracts: switches are reachable and cover lets a player escape."""

import math

from game.main import load_demo
from game.world import INTERACT_DISTANCE, SWITCHES, World, distance, grid_path, sector_at, walkable


def test_switch_requires_proximity_and_changes_only_its_sector():
    world = World(player=(450, 90))
    assert world.nearby_switch() is None
    assert not world.toggle_light()
    assert all(world.zone_lights.values())
    world.player = SWITCHES["center"]
    assert world.toggle_light()
    assert not world.is_lit(world.player)
    assert world.is_lit(SWITCHES["west"])
    assert world.is_lit(SWITCHES["east"])
    assert world.toggle_light()
    assert world.is_lit(world.player)


def test_switches_have_walkable_approaches_and_connected_routes():
    for position in SWITCHES.values():
        assert walkable(position)
        world = World(player=position)
        assert world.nearby_switch() == sector_at(position)
        path = grid_path((450, 300), position)
        assert path
        assert all(walkable(point, 8) for point in path)
        assert distance(path[-1], position) < INTERACT_DISTANCE


def test_turning_off_local_light_loses_target_and_reacts_to_switch():
    world = World(player=SWITCHES["center"])
    guard = world.guards["g1"]
    guard.x, guard.y, guard.heading = 330, 340, 0
    world.update(0.01)
    assert guard.state == "chase"
    assert world.toggle_light()
    world.update(0.01)
    assert guard.state == "search"
    assert "dark_cover_g1" in world.fired_rules
    assert not world._visible(guard)


def test_player_can_turn_off_light_escape_and_hide_behind_cover():
    world = World(player=SWITCHES["center"])
    guard = world.guards["g1"]
    guard.x, guard.y, guard.heading = 330, 340, 0
    world.update(0.01)
    assert world.alarm
    world.toggle_light()
    for target in ((530, 340), (530, 500), (450, 500)):
        for _ in range(160):
            dx, dy = target[0] - world.player[0], target[1] - world.player[1]
            if math.hypot(dx, dy) < 6:
                break
            world.move_player(dx, dy, 0.025)
            world.update(0.025)
        assert distance(world.player, target) < 6, world.player
    for _ in range(320):
        world.update(0.025)
        assert not world._visible(guard)
    assert not world.alarm
    assert all(g.state == "patrol" for g in world.guards.values())


def test_player_body_slides_along_cover_and_sprint_creates_noise():
    world = World(player=(125, 165))
    for _ in range(30):
        world.move_player(0, 1, 0.025)
    assert world.player[1] < 178
    assert walkable(world.player)
    world.move_player(1, 0, 0.025, sprint=True)
    assert world.noise is not None


def test_free_play_starts_without_forced_chase():
    world = World()
    load_demo(world, 0)
    world.update(0.01)
    assert not world.alarm
    assert all(g.state == "patrol" for g in world.guards.values())


def test_patrol_can_navigate_around_the_new_shelves():
    world = World(player=(450, 90), lights_on=False)
    reached = {name: set() for name in world.guards}
    for _ in range(1200):
        world.update(0.05)
        for name, guard in world.guards.items():
            reached[name].add(guard.route_index)
            assert walkable(guard.pos, 8)
    assert all(len(indices) >= 3 for indices in reached.values()), reached
