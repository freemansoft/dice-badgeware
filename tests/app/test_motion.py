"""devices/motion.py (the Multi-Sensor Stick's accelerometer) against a
fake I2C bus, and devices.shaker_for(), which offers it to the badges
with a display."""

import struct

import pytest
from conftest import fake_shaker
from devices import motion, shaker_for

ADDRESS = 0x6A


class FakeI2C:
    def __init__(self, who_am_i=0x6A, readings=((0, 0, 4096),), fail=False):
        self.who_am_i = who_am_i
        self.readings = list(readings)
        self.fail = fail
        self.writes = []
        self.reads = 0

    def readfrom_mem(self, address, register, size):
        if self.fail:
            raise OSError(5)  # EIO: nothing answered at the address
        assert address == ADDRESS
        if register == 0x0F:
            return bytes([self.who_am_i])
        assert (register, size) == (0x28, 6)
        self.reads += 1
        return struct.pack("<hhh", *self.readings.pop(0))

    def writeto_mem(self, address, register, data):
        if self.fail:
            raise OSError(5)
        self.writes.append((address, register, bytes(data)))


def test_no_stick_means_no_shaker():
    assert motion.open_shaker(FakeI2C(fail=True)) is None


def test_another_chip_at_the_address_is_not_a_stick():
    assert motion.open_shaker(FakeI2C(who_am_i=0x33)) is None


@pytest.mark.parametrize("who_am_i", [0x69, 0x6A])  # LSM6DS3, LSM6DS3TR-C
def test_opening_turns_the_gyro_off_and_sets_the_accelerometer(who_am_i):
    i2c = FakeI2C(who_am_i=who_am_i)
    assert motion.open_shaker(i2c) is not None
    assert (ADDRESS, 0x11, b"\x00") in i2c.writes  # gyro off
    assert (ADDRESS, 0x10, b"\x4c") in i2c.writes  # accelerometer 104 Hz, +/-8 g


def test_reading_is_size_in_g():
    shaker = motion.open_shaker(FakeI2C(readings=[(0, 0, 4096), (4096, 0, -4096)]))
    assert shaker.read_g() == pytest.approx(1.0)
    assert shaker.read_g() == pytest.approx(2 ** 0.5)


def test_read_error_stops_shaking():
    i2c = FakeI2C()
    shaker = motion.open_shaker(i2c)
    i2c.fail = True  # the stick was unplugged
    assert shaker.shaken(1000) is False
    i2c.fail = False
    assert shaker.shaken(1010) is False
    assert i2c.reads == 0  # gave up after the error


def shaken_once():
    """A shaker fed 400 ms of rest then three 3 g swings, one reading every
    10 ms: the shake is recognised at 440. Returns (i2c, shaker, results)."""
    still = [(0, 0, 4096)] * 40
    swing = [(0, 0, 4096 * 3), (0, 0, 4096)]
    i2c = FakeI2C(readings=still + swing * 3)
    shaker = motion.open_shaker(i2c)
    return i2c, shaker, [shaker.shaken(t) for t in range(0, 460, 10)]


def test_shaken_feeds_the_detector():
    _, _, got = shaken_once()
    assert got.count(True) == 1 and got[-2] is True


def test_shaker_only_on_badges_with_a_display(monkeypatch):
    monkeypatch.setattr(motion, "open_shaker", lambda: "a shaker")
    assert shaker_for("tufty") == "a shaker"
    assert shaker_for("badger") == "a shaker"
    assert shaker_for("blinky") is None


def test_no_shaker_when_opening_fails(monkeypatch):
    monkeypatch.setattr(motion, "open_shaker", lambda: 1 / 0)
    assert shaker_for("tufty") is None


def test_stick_working():
    _, shaker, _ = shaken_once()
    assert motion.stick_working(shaker)
    assert not motion.stick_working(None)
    assert not motion.stick_working(fake_shaker(failed=True))


def test_a_shake_tumbles_until_a_read_error():
    i2c, shaker, _ = shaken_once()
    assert shaker.shook_at == 440
    assert shaker.tumbling(450)
    i2c.fail = True
    shaker.shaken(460)
    assert not shaker.tumbling(470)
