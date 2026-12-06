# Shake to roll on the Tufty: design

## Why

Pimoroni's Multi-Sensor Stick plugs into the I2C (Qw/ST) port on the
back of a badge and carries an LSM6DS3 accelerometer. With it on a
Tufty, shaking the badge should roll the dice, like shaking a cup.

## Goals and non-goals

- **Tufty only.** The Badger can be asleep without the user knowing,
  so a shake there would do nothing most of the time. It keeps its
  buttons.
- **Optional.** The app checks for the stick; without it the Tufty
  works exactly as today.
- **USB and battery.** The Tufty app never sleeps and keeps its
  backlight on, so an accelerometer on its own adds very little. A
  current reading with and without the stick goes on the hardware
  checklist.
- **Not:** a gyro, tilt or tap features, plugging the stick in while
  the app runs (it is found at the next launch), shaking on Setup.

## Approaches

|                | What a shake does                                               | Trade-off                                                                   |
| -------------- | --------------------------------------------------------------- | --------------------------------------------------------------------------- |
| **A (picked)** | One shake, one roll: the same as DOWN, then wait for stillness  | Simple, hard to set off by accident, behaves like the button.               |
| B              | Dice tumble for as long as the badge shakes, land when it stops | Feels more like a cup, but walking with the badge on a lanyard keeps it on. |

The user picked A.

## Design

- **Finding the stick.** At start-up, on the Tufty only, open the
  accelerometer on `machine.I2C()` (the bus the badge's clock also
  uses; the stick is at 0x6A). Any error means no stick, as in
  Pimoroni's own Sense app
  (`vendor/tufty2350/firmware/apps/sense/__init__.py`). Turn the
  accelerometer on at 104 Hz and leave the gyro off; Pimoroni's
  `lsm6ds3.py` driver turns the gyro on, so the app writes the two
  control registers itself.
- **Title.** **Shake Shake Shake** when the stick was found, otherwise
  **Roll Baby Roll**.
- **What a shake is.** Read the accelerometer once per frame and work
  in g (the reading's size). A swing is a reading of about 2 g or more.
  A shake is 3 or more swings within 0.6 s. A single bump (setting the
  badge down, knocking it) gives one swing, so it doesn't count.
- **One roll per shake.** After a shake rolls, the next shake counts
  only after about 0.3 s of stillness (readings close to 1 g).
- **A drop doesn't roll.** A falling badge reads close to 0 g. Once
  readings stay under about 0.3 g for 80 ms, shakes are ignored until
  1 s after the last such reading, so the landing and bounces can't
  fake a shake and replace a saved roll. (Changed after review: at
  first a single low reading counted, but a shake up and down passes
  close to 0 g on every stroke, so it could never roll.)
- **What it does.** A shake on the Roll screen is the same as DOWN:
  the unlocked dice roll, animate for half a second and the roll is
  saved. Locked dice stay. DOWN still rolls. On Setup a shake does
  nothing. The start-up ignore time applies to shakes as to buttons.
- **Where the code goes.** The shake rules are plain Python in
  `game/` (no Badgeware names), tested on made-up readings. Talking
  to the sensor lives in `devices/`, used only on the Tufty.
- **Numbers.** Every threshold and time is a named constant, tuned on
  the user's badge.

## Tests

- Desktop: the shake rules (3 swings in time roll once; 2 don't;
  swings too far apart don't; a second shake needs stillness first; a
  drop and its bounces don't roll); a shake rolls on the Roll screen
  and not on Setup; the title with and without the stick; no stick or
  an I2C error means no shaking.
- Simulator: unchanged (it has no stick), so the Tufty still shows
  **Roll Baby Roll**.
- Hardware: shakes roll reliably; walking with the badge on a lanyard
  doesn't; a drop onto something soft doesn't; DOWN and locks still
  work; current draw with and without the stick on battery.

_Claude's calls:_ the thresholds and times above (starting values),
reading once per frame, gyro off, finding the stick only at start-up.
