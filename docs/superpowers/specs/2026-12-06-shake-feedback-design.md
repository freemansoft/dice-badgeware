# Seeing a shake roll: design

A small change to `2026-12-06-shake-to-roll-design.md`, after trying it
on the Tufty.

## Why

On the badge, shake to roll works, but it's hard to tell that it
rolled: the roll starts part-way through the shake, and the half-second
tumble is over before the badge is still enough to look at.

## Approaches

|                | Signal                              | Trade-off                                           |
| -------------- | ----------------------------------- | --------------------------------------------------- |
| **1 (picked)** | Flash the four case lights          | Seen from any angle while moving; nothing to read.  |
| 2              | Flash the whole screen white        | Obvious but harsh; the dice vanish for that moment. |
| 3              | Title changes to "Shakin'"          | Text is hard to read while the badge moves.         |
| **+ (picked)** | Dice tumble until the badge is held | You see them land when you stop to look.            |

The user picked 1 with the tumble.

## Design

- **Case lights.** When a shake rolls, the four case lights
  (`badge.caselights()`, `vendor/tufty2350/modules/common/badgeware/badge.py`)
  come on at full brightness for 300 ms, then go off. DOWN doesn't
  light them. The app only writes to them when they change.
- **Tumble until still.** After a shake rolls, the dice that rolled
  keep flickering until the badge has been still for 0.3 s (the same
  stillness that lets the next shake count), or for 3 s at most, so a
  badge worn while walking doesn't flicker on. The result is still
  decided at the shake. A roll by DOWN, or a shake that came while
  Setup was open, animates as before.
- **Title follows the stick.** The display gets the shaker itself
  rather than a yes/no, so the title goes back to **Roll Baby Roll**
  if the stick stops answering (one of the review's minor points, done
  here because the change already touches it).
- **Unchanged:** what counts as a shake, one roll per shake, the
  Badger.

## Tests

Desktop: tumbling lasts until stillness and at most 3 s; the Tufty
display flickers while a shake tumbles and not after a DOWN roll; the
case lights come on for a shake and not for DOWN, then go off; the
title follows a failed stick. Hardware: the flash is easy to see while
shaking, and the dice land when the badge is held still.

_Claude's calls:_ 300 ms flash at full brightness, a 3 s cap on the
tumble, landing on the existing 0.3 s of stillness.
