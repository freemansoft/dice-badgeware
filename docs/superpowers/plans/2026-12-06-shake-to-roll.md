# Shake to Roll Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On a Tufty with Pimoroni's Multi-Sensor Stick, a shake rolls
the unlocked dice and the title reads **Shake Shake Shake**.

**Architecture:** The shake rules are a pure `ShakeDetector` in
`game/shake.py` that takes one reading (size in g) per frame.
`devices/motion.py` talks to the LSM6DS3 over I2C and wraps the
detector in a `Shaker`. `devices/__init__.py` offers it only on the
Tufty. `InputMapper.actions()` turns a shake into `ROLL` on the Roll
screen, so the start-up ignore and the Setup rule live in one place.

**Tech Stack:** MicroPython on Badgeware v3.1.1, pytest with fakes.

**Spec:** `docs/superpowers/specs/2026-12-06-shake-to-roll-design.md`

## Global Constraints

- `game/` and `saving/record.py` use no Badgeware or `machine` names.
- Every `apps/dice_roller` file compiles with mpy-cross and passes
  `.venv/bin/ruff check .`.
- Badger behaviour and the simulator's output don't change.
- Starting values: swing 2.0 g (ends below 1.5 g), 3 swings within
  600 ms, still means within 0.3 g of 1 g for 300 ms, a fall is under
  0.3 g and blocks shakes for 1000 ms after the last such reading.
- Sensor: address 0x6A, `WHO_AM_I` (0x0F) must read 0x69 or 0x6A,
  gyro off (`CTRL2_G` 0x11 = 0x00), accelerometer 104 Hz ±8 g
  (`CTRL1_XL` 0x10 = 0x4C, 4096 counts per g), readings 6 bytes from
  `OUTX_L_XL` 0x28, little-endian signed.
- Markdown formatted with the pinned prettier (`dice-docs` skill).

## Review Focus

1. A long single push (one hard shove held for several frames) must
   count as one swing, not one per frame.
2. The stick unplugged while the app runs: the read raises `OSError`;
   the app must keep running with buttons working.
3. A drop's landing and bounces must not roll, and shaking works again
   after the block ends.
4. A shake in the first 400 ms after launch is ignored like a button.
5. A shake on Setup does nothing and doesn't leave a roll queued for
   when Roll opens again.

---

### Task 1: The shake rules

**Files:**

- Create: `apps/dice_roller/game/shake.py`
- Test: `tests/app/test_shake.py`

**Interfaces:**

- Produces: constants `SWING_G = 2.0`, `SWING_END_G = 1.5`,
  `SWINGS = 3`, `WINDOW_MS = 600`, `STILL_TOL_G = 0.3`,
  `STILL_MS = 300`, `FALL_G = 0.3`, `FALL_BLOCK_MS = 1000`;
  `class ShakeDetector` with `feed(g: float, now: int) -> bool`, true
  on the frame a shake is recognised.

- [ ] **Step 1: Write the failing tests.** A helper feeds
      `(time, g)` pairs, one every 10 ms, and returns the times `feed`
      was true. `still(t0, t1)` gives 1.0 g frames; `swing(t)` gives
      2.5 g at `t` with 1.0 g frames either side.
  - `test_three_swings_after_stillness_shake_once`: still 0-400,
    swings at 500, 650, 800 → `[800]`.
  - `test_two_swings_do_not_shake`: still 0-400, swings at 500, 650 →
    `[]`.
  - `test_swings_too_far_apart_do_not_shake`: swings at 500, 900,
    1300 → `[]`.
  - `test_one_long_push_is_one_swing`: still 0-400, 2.5 g held 500-600, then
    swings at 700, 800 → `[800]` (the push plus two swings is three).
  - `test_no_shake_before_the_badge_was_still`: no stillness; swings
    at 0, 150, 300 → `[]`.
  - `test_second_shake_needs_stillness_first`: a shake, then three
    more swings with only 1.4 g frames between → no second time; after
    300 ms of 1.0 g, three swings → a second time.
  - `test_a_drop_and_its_bounces_do_not_shake`: still 0-400, 0.1 g
    400-600, then swings at 620, 700, 780, still after → `[]`.
  - `test_shaking_works_again_after_a_drop`: the drop above, then
    still until 2000, swings at 2100, 2250, 2400 → `[2400]`.

- [ ] **Step 2: Run, expect failure.**
      `.venv/bin/pytest tests/app/test_shake.py -q` → fails on the
      missing module.

- [ ] **Step 3: Implement `ShakeDetector`.** Algorithm:

  ```text
  g < FALL_G      -> blocked_until = now + FALL_BLOCK_MS; drop swings,
                     end any swing, reset still timer; return False
  |g - 1| <= STILL_TOL_G for STILL_MS -> armed
  otherwise       -> still timer resets
  a swing starts when g >= SWING_G and none is in progress; it ends
  when g < SWING_END_G. Record the start time unless now < blocked_until.
  keep swing times within WINDOW_MS of now
  armed and now >= blocked_until and len(swings) >= SWINGS
                  -> armed = False, swings cleared, return True
  ```

- [ ] **Step 4: Run, expect pass.** Same command → all pass.

- [ ] **Step 5: Commit** `game/shake.py` and its test: "Shake rules:
      three swings, one roll, drops ignored".

### Task 2: A shake is a roll on the Roll screen

**Files:**

- Modify: `apps/dice_roller/game/controls.py` (`InputMapper.actions`)
- Test: `tests/app/test_controls.py`

**Interfaces:**

- Produces:
  `InputMapper.actions(screen, pressed, held, now, shaken=False) -> list`;
  when `shaken` and `screen == ROLL_SCREEN` and past
  `STARTUP_IGNORE_MS`, `ROLL` is appended after the button actions
  (once, even if DOWN was also pressed).

- [ ] **Step 1: Failing tests:** `test_shake_rolls_on_roll_screen`
      (`[ROLL]`), `test_shake_does_nothing_on_setup` (`[]`, and the
      next Roll-screen frame without a shake is `[]` too),
      `test_shake_at_launch_is_ignored` (at 0 and 399 → `[]`),
      `test_shake_with_down_rolls_once` (`[ROLL]`).
- [ ] **Step 2: Run** `.venv/bin/pytest tests/app/test_controls.py -q`
      → the new tests fail (unexpected keyword).
- [ ] **Step 3: Implement**, and add "a shake rolls (Roll screen)" to
      the module docstring.
- [ ] **Step 4: Run** → pass.
- [ ] **Step 5: Commit:** "A shake rolls on the Roll screen".

### Task 3: The sensor, Tufty only, and the title

**Files:**

- Create: `apps/dice_roller/devices/motion.py`
- Modify: `apps/dice_roller/devices/__init__.py`,
  `apps/dice_roller/devices/tufty.py`
- Test: `tests/app/test_motion.py`, `tests/app/test_tufty_display.py`

**Interfaces:**

- Consumes: `ShakeDetector` (Task 1).
- Produces: in `devices/motion.py`, `open_shaker(i2c=None)` →
  `Shaker` or `None` (with `i2c=None` it imports `machine.I2C` and
  uses `I2C()`; any exception, or a `WHO_AM_I` not 0x69/0x6A, gives
  `None`); `Shaker.read_g() -> float`; `Shaker.shaken(now) -> bool`,
  which returns False for good after any read error. In
  `devices/__init__.py`, `shaker_for(model)` → `open_shaker()` for
  `"tufty"` (any exception → `None`), else `None`; and
  `display_for(model, shake=False)` passing `shake` to
  `TuftyDisplay(shake=False)`. `tufty.SHAKE_TITLE = "Shake Shake Shake"`.

- [ ] **Step 1: Failing tests** in `test_motion.py`, with a fake I2C
      (`readfrom_mem(addr, reg, n)`, `writeto_mem(addr, reg, buf)`,
      recording writes, raising `OSError` when told to):
  - `test_no_stick_means_no_shaker` (reads raise `OSError`) → `None`.
  - `test_another_chip_at_the_address_is_not_a_stick` (`WHO_AM_I` 0x33)
    → `None`.
  - `test_opening_turns_the_gyro_off_and_sets_the_accelerometer`:
    writes include `(0x6A, 0x11, b"\x00")` and `(0x6A, 0x10, b"\x4c")`.
  - `test_reading_is_size_in_g`: bytes for (0, 0, 4096) → 1.0; for
    (4096, 0, -4096) → about 1.414.
  - `test_read_error_stops_shaking`: after an `OSError` read,
    `shaken()` is False and no more reads are tried.
  - `test_shaker_only_on_the_tufty`: `shaker_for("badger")` is `None`;
    `shaker_for("tufty")` is `None` on a desktop (no `machine`).
  - In `test_tufty_display.py`: `test_title_says_shake_with_the_stick`
    (`TuftyDisplay(shake=True)` draws "Shake Shake Shake", not "Roll
    Baby Roll") and the existing test still sees "Roll Baby Roll"
    without it.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/app -q` → new tests fail.
- [ ] **Step 3: Implement.** Use `struct.unpack("<hhh", data)` and
      `math.sqrt`; the detector is fed in `shaken()`.
- [ ] **Step 4: Run** `.venv/bin/pytest tests/app -q` → pass; mpy-cross
      and ruff clean.
- [ ] **Step 5: Commit:** "Read the Multi-Sensor Stick on the Tufty".

### Task 4: Wire it into the loop, and the docs

**Files:**

- Modify: `apps/dice_roller/__init__.py`, `README.md`,
  `.claude/skills/badge-verify/SKILL.md`
- Test: `tests/app/test_entry.py`

**Interfaces:**

- Consumes: `shaker_for`, `display_for(model, shake)` (Task 3),
  `actions(..., shaken=)` (Task 2).

- [ ] **Step 1: Failing tests** in `test_entry.py`: make
      `FakeDisplay.__init__` record its arguments; add a fake
      `devices.motion` module whose `open_shaker()` returns a fake
      shaker that reports a shake when told.
  - `test_a_shake_rolls_and_saves_on_the_tufty`: after launch, a
    shaking frame rolls (values change from a stubbed randint) and
    saves.
  - `test_the_tufty_display_is_told_about_the_stick`: `FakeTufty` got
    `shake=True` with a shaker, `False` without one.
  - `test_the_badger_never_shakes`: with the fake `devices.motion`
    present, the Badger's display gets `shake=False` and no shaker is
    opened.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/app/test_entry.py -q` →
      fail.
- [ ] **Step 3: Implement** in `__init__.py`:
      `shaker = shaker_for(badge.model)`,
      `view = display_for(badge.model, shaker is not None)`, and pass
      `shaken=shaker is not None and shaker.shaken(now)` to
      `inputs.actions`. Update the docstring.
- [ ] **Step 4: Docs.** README: under the Roll screen table, a short
      "Shake to roll (Tufty)" paragraph (the stick, the title, three
      swings, one roll per shake, drops ignored, Setup ignores shakes,
      found only at launch, not tried on battery current until
      measured); add `shake.py` and `motion.py` to "Project layout".
      badge-verify's Tufty checklist: shake rolls; a walk on the
      lanyard doesn't; a drop onto something soft doesn't; DOWN still
      works; without the stick the title is **Roll Baby Roll**; current
      with and without the stick on battery. Format with prettier.
- [ ] **Step 5: Full checks:**
      `.venv/bin/pytest -q && .venv/bin/ruff check . && find apps/dice_roller -name '*.py' -print0 | xargs -0 -n1 .venv/bin/python -m mpy_cross -o /dev/null`
      → all pass (simulator tests unchanged).
- [ ] **Step 6: Commit:** "Shake to roll on the Tufty", including the
      design and this plan.
