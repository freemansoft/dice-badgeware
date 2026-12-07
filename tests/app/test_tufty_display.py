"""What devices/tufty.py writes on the roll screen, against a fake screen.

The simulator tests check pixels after the roll animation has ended; these
check the text drawn during it, which the simulator can't time reliably.
"""

import builtins
import types

import pytest
from conftest import fake_shaker
from devices import tufty
from game.app import DiceApp
from game.controls import CONFIGURE, LOCK, RIGHT, ROLL
from saving import record

ROLLED_AT = 1000
REAL = 3     # every roll lands on 3
FLICKER = 6  # every flicker frame shows 6


class FakeScreen:
    def __init__(self):
        self.texts = []
        self.font = self.pen = self.antialias = None

    def measure_text(self, text, size):
        return (len(text) * size // 2, size)

    def text(self, text, _x, _y, _size):
        self.texts.append(text)

    def rectangle(self, *args):
        pass

    def shape(self, *args):
        pass


class FakeBadge:
    def __init__(self):
        self.default_clear = None
        self.lights = []  # every badge.caselights() call

    def mode(self, _mode):
        pass

    def caselights(self, *args):
        self.lights.append(args)


def lights():
    return builtins.badge.lights


@pytest.fixture
def screen(monkeypatch):
    fake = FakeScreen()
    fakes = {
        "screen": fake,
        "badge": FakeBadge(),
        "color": types.SimpleNamespace(rgb=lambda r, g, b: (r, g, b)),
        "shape": types.SimpleNamespace(rounded_rectangle=lambda *a: a),
        "font": types.SimpleNamespace(load=lambda _path: object(), sins=object()),
        "image": types.SimpleNamespace(X4=4),
        "HIRES": 1,
    }
    for name, value in fakes.items():
        monkeypatch.setattr(builtins, name, value, raising=False)
    monkeypatch.setattr(tufty, "random", types.SimpleNamespace(randint=lambda _lo, _hi: FLICKER))
    return fake


def rolled_app():
    """Four d6, the first locked, just rolled at ROLLED_AT."""
    app = DiceApp(record.repair({"count": 4}), lambda _lo, _hi: REAL)
    app.apply(LOCK, ROLLED_AT)
    app.apply(ROLL, ROLLED_AT)
    return app


def test_total_matches_the_flickering_dice_during_the_roll(screen):
    tufty.TuftyDisplay().draw(rolled_app(), ROLLED_AT + 100)
    # the locked die shows its real 3; the three that rolled flicker 6s
    assert [t for t in screen.texts if t.isdigit()] == ["3", "6", "6", "6"]
    assert "Total  21" in screen.texts
    assert "Total  12" not in screen.texts  # the real result stays hidden


def test_total_is_the_real_result_once_the_roll_ends(screen):
    tufty.TuftyDisplay().draw(rolled_app(), ROLLED_AT + tufty.ROLL_ANIM_MS)
    assert [t for t in screen.texts if t.isdigit()] == ["3", "3", "3", "3"]
    assert "Total  12" in screen.texts
    assert [t for t in screen.texts if t.startswith("d6")] == ["d6 LOCK", "d6", "d6", "d6"]


def test_a_die_locked_mid_roll_stops_flickering(screen):
    app = rolled_app()
    app.apply(RIGHT, ROLLED_AT + 50)
    app.apply(LOCK, ROLLED_AT + 50)  # die 2, which rolled, is locked before it lands
    tufty.TuftyDisplay().draw(app, ROLLED_AT + 100)
    assert [t for t in screen.texts if t.isdigit()] == ["3", "3", "6", "6"]
    assert "Total  18" in screen.texts


def test_each_screen_names_what_its_buttons_do(screen):
    app = rolled_app()
    display = tufty.TuftyDisplay()
    display.draw(app, ROLLED_AT + tufty.ROLL_ANIM_MS)
    roll = set(screen.texts)
    screen.texts.clear()
    app.apply(CONFIGURE, ROLLED_AT + 600)
    display.draw(app, ROLLED_AT + 600)
    setup = set(screen.texts)
    assert {"Roll Baby Roll", "Left", "Setup", "Right", "Lock", "hold: all", "Roll"} <= roll
    assert {"Setup", "Dice  4", "d6", "Left", "Done", "Right", "More", "Less"} <= setup
    assert not {"Lock", "hold: all", "Roll", "Roll Baby Roll"} & setup


def shaker(shook_at=ROLLED_AT, tumbling=False):
    return fake_shaker(shook_at=shook_at, tumbling=tumbling)


def test_title_says_shake_with_the_stick(screen):
    tufty.TuftyDisplay(shaker()).draw(rolled_app(), ROLLED_AT + tufty.ROLL_ANIM_MS)
    assert "Shake Shake Shake" in screen.texts
    assert "Roll Baby Roll" not in screen.texts


def test_dice_keep_tumbling_after_a_shake_until_still(screen):
    tufty.TuftyDisplay(shaker(tumbling=True)).draw(rolled_app(), ROLLED_AT + 2000)
    assert [t for t in screen.texts if t.isdigit()] == ["3", "6", "6", "6"]


def test_a_down_roll_does_not_keep_tumbling(screen):
    # the shaker is still tumbling from an earlier shake, but the last roll was DOWN's
    tufty.TuftyDisplay(shaker(shook_at=ROLLED_AT - 50, tumbling=True)).draw(rolled_app(), ROLLED_AT + 2000)
    assert [t for t in screen.texts if t.isdigit()] == ["3", "3", "3", "3"]


@pytest.mark.usefixtures("screen")
def test_case_lights_stay_on_until_a_shake_roll_lands():
    display = tufty.TuftyDisplay(shaker(tumbling=True))
    app = rolled_app()
    for t in (10, 100, 2000):  # still tumbling
        display.draw(app, ROLLED_AT + t)
    assert lights() == [(1,)]  # on once, not rewritten every frame
    display.shaker.tumbling = lambda _now: False  # held still: the dice land
    display.draw(app, ROLLED_AT + 2010)
    assert lights() == [(1,), (0,)]


@pytest.mark.usefixtures("screen")
def test_case_lights_stay_off_for_down():
    display = tufty.TuftyDisplay(shaker(shook_at=ROLLED_AT - 50))
    display.draw(rolled_app(), ROLLED_AT + 10)
    assert lights() == []


@pytest.mark.usefixtures("screen")
def test_case_lights_go_off_when_setup_opens_mid_tumble():
    display = tufty.TuftyDisplay(shaker(tumbling=True))
    app = rolled_app()
    display.draw(app, ROLLED_AT + 10)
    app.apply(CONFIGURE, ROLLED_AT + 50)  # B while the dice still tumble
    display.draw(app, ROLLED_AT + 60)
    assert lights() == [(1,), (0,)]
