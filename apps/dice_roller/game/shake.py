"""When a run of accelerometer readings is a shake.

Plain Python, no Badgeware names: devices/motion.py reads the sensor
and feeds each reading here, once per frame, as the size of the badge's
acceleration in g (about 1.0 at rest, whichever way up it is).

A swing is a reading of SWING_G or more; it lasts until the reading
drops below SWING_END_G, so one long shove counts once. A shake is
SWINGS swings within WINDOW_MS. A single bump (setting the badge down,
knocking it) is one swing, so it doesn't count.

One roll per shake: after a shake, the next counts only once the badge
has been still (within STILL_TOL_G of 1 g) for STILL_MS. The same
stillness is needed before the first shake.

A drop doesn't roll: a falling badge reads close to 0 g. Once readings
have stayed under FALL_G for FALL_MIN_MS, swings aren't counted until
FALL_BLOCK_MS after the last such reading, so the landing and bounces
can't fake a shake and replace a saved roll. A shake up and down also
passes close to 0 g on every stroke, but only for a reading or two, so
it isn't taken for a fall.

After a shake the dice keep tumbling (tumbling()) until the badge has
been still for STILL_MS, the same stillness that lets the next shake
count, or for TUMBLE_MAX_MS at most, so a badge worn while walking
doesn't flicker on.

The numbers are starting values, to tune on a real badge.
"""

SWING_G = 2.0
SWING_END_G = 1.5
SWINGS = 3
WINDOW_MS = 600
STILL_TOL_G = 0.3
STILL_MS = 300
FALL_G = 0.3
FALL_MIN_MS = 80
FALL_BLOCK_MS = 1000
TUMBLE_MAX_MS = 3000


class ShakeDetector:
    def __init__(self):
        self.swings = []          # start times of recent swings
        self.in_swing = False
        self.still_since = None
        self.armed = False        # still long enough for a shake to count
        self.blocked_until = None
        self.low_since = None     # when readings went under FALL_G
        self.shook_at = None      # when the last shake was recognised

    def tumbling(self, now):
        """True from a shake until the badge is still, or TUMBLE_MAX_MS."""
        return self.shook_at is not None and not self.armed and now - self.shook_at < TUMBLE_MAX_MS

    def feed(self, g, now):
        """Take one reading; True on the reading that completes a shake."""
        if g >= FALL_G:
            self.low_since = None
        elif self.low_since is None:
            self.low_since = now
        if self.low_since is not None and now - self.low_since >= FALL_MIN_MS:
            self.blocked_until = now + FALL_BLOCK_MS
            self.swings = []
            self.in_swing = False
            self.still_since = None
            return False

        if abs(g - 1.0) <= STILL_TOL_G:
            if self.still_since is None:
                self.still_since = now
            if now - self.still_since >= STILL_MS:
                self.armed = True
        else:
            self.still_since = None

        blocked = self.blocked_until is not None and now < self.blocked_until
        if self.in_swing:
            if g < SWING_END_G:
                self.in_swing = False
        elif g >= SWING_G:
            self.in_swing = True
            if not blocked:
                self.swings.append(now)

        self.swings = [t for t in self.swings if now - t <= WINDOW_MS]
        if self.armed and not blocked and len(self.swings) >= SWINGS:
            self.armed = False
            self.swings = []
            self.shook_at = now
            return True
        return False


def rolled_by_shake(app, shaker):
    """The last roll came from a shake, not DOWN (nor a shake while Setup
    was open). A shake's roll is applied in the frame it is recognised,
    so the times match exactly."""
    return shaker is not None and app.rolled_at is not None and app.rolled_at == shaker.shook_at
