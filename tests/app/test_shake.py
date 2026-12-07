"""The shake rules in game/shake.py, fed made-up readings.

Readings are the size of the badge's acceleration in g (1.0 at rest),
one every 10 ms, about as often as the Tufty draws a frame.
"""

import math
import types

from game.shake import ShakeDetector, rolled_by_shake

STEP = 10


def still(t0, t1, g=1.0):
    return [(t, g) for t in range(t0, t1, STEP)]


def swing(t):
    """One hard swing: a single 2.5 g reading between resting ones."""
    return [(t - STEP, 1.0), (t, 2.5), (t + STEP, 1.0)]


def shakes(*parts, detector=None):
    """Feed the readings in time order; the times a shake was recognised."""
    detector = detector or ShakeDetector()
    readings = sorted({t: g for part in parts for t, g in part}.items())
    return [t for t, g in readings if detector.feed(g, t)]


def test_three_swings_after_stillness_shake_once():
    assert shakes(still(0, 400), swing(500), swing(650), swing(800)) == [800]


def test_two_swings_do_not_shake():
    assert shakes(still(0, 400), swing(500), swing(650)) == []


def test_swings_too_far_apart_do_not_shake():
    assert shakes(still(0, 400), swing(500), swing(900), swing(1300)) == []


def test_one_long_push_is_one_swing():
    push = still(500, 610, g=2.5)
    assert shakes(still(0, 400), push, swing(700), swing(800)) == [800]


def test_no_shake_before_the_badge_was_still():
    assert shakes(swing(0), swing(150), swing(300)) == []


def test_second_shake_needs_stillness_first():
    detector = ShakeDetector()
    first = shakes(still(0, 400), swing(500), swing(650), swing(800), detector=detector)
    restless = [(t, 1.4) for t in range(810, 1300, STEP)]
    for t in (900, 1050, 1200):
        restless = [(rt, 2.5 if rt == t else g) for rt, g in restless]
    second = shakes(restless, detector=detector)
    third = shakes(still(1300, 1700), swing(1800), swing(1950), swing(2100), detector=detector)
    assert (first, second, third) == ([800], [], [2100])


def drop():
    """Still, then falling (about 0 g) for 200 ms, then the landing and
    two bounces, then resting."""
    return [still(0, 400), still(400, 600, g=0.1), swing(620), swing(700), swing(780), still(800, 1000)]


def test_a_drop_and_its_bounces_do_not_shake():
    assert shakes(*drop()) == []


def test_shaking_works_again_after_a_drop():
    assert shakes(*drop(), still(1000, 2000), swing(2100), swing(2250), swing(2400)) == [2400]


def test_an_up_and_down_shake_rolls():
    # Shaken along gravity the size is |1 + a|, which passes close to 0 g
    # for a few readings on every stroke; that is not a drop.
    shake = [(t, abs(1 + 2 * math.sin(2 * math.pi * 4 * (t - 400) / 1000))) for t in range(400, 1200, STEP)]
    assert len(shakes(still(0, 400), shake)) >= 1


def shaken_at_800():
    detector = ShakeDetector()
    assert shakes(still(0, 400), swing(500), swing(650), swing(800), detector=detector) == [800]
    return detector


def restless(t0, t1):
    return [(t, 1.4) for t in range(t0, t1, STEP)]


def test_no_tumbling_before_a_shake():
    assert not ShakeDetector().tumbling(0)


def test_tumbling_lasts_until_the_badge_is_still():
    detector = shaken_at_800()
    assert detector.shook_at == 800
    shakes(restless(820, 1200), detector=detector)
    assert detector.tumbling(1190)
    shakes(still(1200, 1600), detector=detector)  # still for 300 ms by 1500
    assert not detector.tumbling(1590)


def test_tumbling_stops_after_three_seconds():
    detector = shaken_at_800()
    shakes(restless(820, 3900), detector=detector)
    assert detector.tumbling(3799)
    assert not detector.tumbling(3800)


def test_rolled_by_shake_only_when_the_last_roll_was_the_shake():
    shaker = types.SimpleNamespace(shook_at=800)
    assert rolled_by_shake(types.SimpleNamespace(rolled_at=800), shaker)
    assert not rolled_by_shake(types.SimpleNamespace(rolled_at=900), shaker)  # DOWN since
    assert not rolled_by_shake(types.SimpleNamespace(rolled_at=None), shaker)
    assert not rolled_by_shake(types.SimpleNamespace(rolled_at=800), None)
