"""The accelerometer on Pimoroni's Multi-Sensor Stick, for shake to roll.

The stick plugs into the I2C (Qw/ST) port on the back of the badge, the
same bus as the badge's clock chip. Its LSM6DS3 holds an accelerometer
and a gyro; only the accelerometer is used, so the gyro is turned off
(Pimoroni's lsm6ds3.py driver turns it on, so it isn't used here).

open_shaker() returns a Shaker when it finds the chip, or None: no stick,
another chip at the address, or no I2C at all (a desktop, the
simulator). Used on the Tufty and the Badger (devices.shaker_for).
"""

import math
import struct

from game.shake import ShakeDetector

ADDRESS = 0x6A
WHO_AM_I = 0x0F
CHIP_IDS = (0x69, 0x6A)  # LSM6DS3, LSM6DS3TR-C
CTRL1_XL = 0x10
CTRL2_G = 0x11
OUTX_L_XL = 0x28
ACCEL_104HZ_8G = 0x4C  # 104 readings a second, up to +/-8 g
GYRO_OFF = 0x00
COUNTS_PER_G = 4096    # at +/-8 g


class Shaker:
    def __init__(self, i2c):
        self.i2c = i2c
        self.detector = ShakeDetector()
        self.failed = False

    def read_g(self):
        """The size of the badge's acceleration, in g (about 1 at rest)."""
        x, y, z = struct.unpack("<hhh", self.i2c.readfrom_mem(ADDRESS, OUTX_L_XL, 6))
        return math.sqrt(x * x + y * y + z * z) / COUNTS_PER_G

    @property
    def shook_at(self):
        """When the last shake was recognised (badge.ticks), or None."""
        return self.detector.shook_at

    def tumbling(self, now):
        """True while the dice should keep tumbling after a shake."""
        return stick_working(self) and self.detector.tumbling(now)

    def shaken(self, now):
        """Read once; True on the reading that completes a shake. After a
        read error (the stick was unplugged) it stops reading for good."""
        if self.failed:
            return False
        try:
            g = self.read_g()
        except OSError:
            self.failed = True
            return False
        return self.detector.feed(g, now)


def stick_working(shaker):
    """True while a stick was found and still answers (shaker is
    devices.shaker_for()'s, None without a stick)."""
    return shaker is not None and not shaker.failed


def open_shaker(i2c=None):
    try:
        if i2c is None:
            from machine import I2C

            i2c = I2C()
        if i2c.readfrom_mem(ADDRESS, WHO_AM_I, 1)[0] not in CHIP_IDS:
            return None
        i2c.writeto_mem(ADDRESS, CTRL2_G, bytes([GYRO_OFF]))
        i2c.writeto_mem(ADDRESS, CTRL1_XL, bytes([ACCEL_104HZ_8G]))
    except Exception:  # noqa: BLE001 - no stick, no I2C: no shaking
        return None
    return Shaker(i2c)
