"""Regression cases for corner cutting reported near G2's northern wall."""

import pytest

from game.world import World, distance, grid_path, navigation_clear


@pytest.mark.parametrize(
    "start,end",
    [
        ((548, 98), (590, 90)),
        ((550.756727375566, 96.99755368161235), (590, 90)),
        ((590, 90), (548, 98)),
        ((548, 212), (590, 230)),
        ((248, 98), (300, 90)),
        ((300, 90), (248, 98)),
        ((380, 400), (520, 470)),
        ((680, 350), (800, 420)),
    ],
)
def test_guard_completes_corner_route_without_cutting_walls(start, end):
    world = World()
    guard = world.guards["g2"]
    guard.x, guard.y, guard.state, guard.goal = *start, "search", end
    path = grid_path(start, end)
    assert path
    previous = start
    for point in path:
        assert navigation_clear(previous, point), (previous, point)
        previous = point
    for _ in range(1200):
        previous = guard.pos
        world._move_guard(guard, 1 / 60)
        assert navigation_clear(previous, guard.pos)
        if distance(guard.pos, end) < 0.1:
            break
    assert distance(guard.pos, end) < 0.1, (guard.pos, guard.path)


def test_stuck_position_still_senses_new_noise_and_changes_goal():
    world = World(player=(850, 550))
    guard = world.guards["g2"]
    guard.x, guard.y = 550.756727375566, 96.99755368161235
    guard.state, guard.goal = "search", (590, 90)
    world.set_noise((590, 70))
    world.update(0.01)
    assert "search_noise_g2" in world.fired_rules
    assert guard.state == "investigate"
    assert guard.goal == (590, 70)
    original = guard.pos
    for _ in range(60):
        world.update(1 / 60)
    assert distance(guard.pos, original) > 20


def test_guard_searching_at_goal_scans_and_can_reacquire_player():
    world = World(player=(700, 70))
    guard = world.guards["g2"]
    guard.x, guard.y = 600, 70
    guard.state, guard.goal, guard.heading = "search", (600, 70), 3.141592653589793
    assert not world._visible(guard)
    for _ in range(108):
        world._move_guard(guard, 1 / 60)
    assert world._visible(guard)
    world.update(0)
    assert guard.state == "chase"
    assert "see_player_g2" in world.fired_rules
