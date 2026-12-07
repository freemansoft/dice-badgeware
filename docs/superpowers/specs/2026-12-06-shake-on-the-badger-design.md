# Shake to roll on the Badger too: design

A change to `2026-12-06-shake-to-roll-design.md` and
`2026-12-06-shake-feedback-design.md`, after both were tried on the
Tufty. Where they disagree, this one wins.

## Why

The user wants shaking on both badges, and one set of shake code and
titles for every unit rather than a Tufty special case. On battery a
sleeping Badger needs a button press first; that's accepted.

## Design

- **Both badges.** `shaker_for()` opens the stick on the Tufty and the
  Badger (same I2C pins, GPIO4/5). Any other model never looks.
- **Shared:** the title (`controls.title(screen, shaker)`: **Shake Shake
  Shake** while the stick answers, else **Roll Baby Roll**), "the last
  roll was a shake's" (`shake.rolled_by_shake`), and the case lights
  (`devices/lights.py`).
- **Case lights, one rule:** on from the shake until its dice are shown,
  then off. Tufty: until the tumble lands (this replaces the 300 ms
  flash). Badger: through the e-ink refresh that shows the roll. DOWN
  never lights them.
- **The Badger's wait.** The firmware's `wait_for_button_or_alarm()`
  only watches buttons, so with a stick the Badger polls each frame
  instead and calls `badge.sleep()` itself after 30 s without a refresh
  or held button, on battery only, as the firmware's wait does. Without
  a stick the Badger waits as before.
- **No tumble on the Badger:** the e-ink can't animate.

## Tests

Desktop: titles; `rolled_by_shake`; the lights helper; the Tufty's
lights on until the dice land; the Badger's lights round the refresh,
not for DOWN; with a stick the Badger polls instead of waiting, sleeps
after 30 s on battery, not on USB, and a roll restarts the timer; the
Badger now gets a shaker, other models don't. Hardware: the Badger's
checklist items 8-10 (`badge-verify`).

_Claude's calls:_ the Badger's polled wait and its sleep timer
(restarted by a refresh or a held button), lights tied to the refresh.
