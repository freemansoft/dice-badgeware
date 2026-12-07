"""Everything badge-specific: how buttons are read (buttons.py) and one
display per badge (tufty.py, badger.py), picked by badge.model.

A display has begin_frame() (before the buttons are read) and
end_frame(app, now) (after the actions are applied). Between them they
own every per-frame step that differs between badges: polling, clearing,
drawing, pushing the frame and waiting. To support another badge, add
its display file here and a line to display_for().

shaker_for() gives a Tufty or Badger a Shaker (devices/motion.py) when
a Multi-Sensor Stick is plugged in, so a shake rolls the dice. Each
display takes it for its title, its case lights and how it waits.
"""


def shaker_for(model):
    """A Shaker for this badge if it has a Multi-Sensor Stick, else None."""
    if model not in ("tufty", "badger"):
        return None
    try:
        from devices.motion import open_shaker

        return open_shaker()
    except Exception:  # noqa: BLE001 - no shaking rather than no app
        return None


def display_for(model, shaker=None):
    """A new display for this badge model. Only that badge's module is
    imported, so the others cost no memory. shaker: from shaker_for(),
    for the title, the case lights and (Tufty) the tumble or (Badger) the
    wait."""
    if model == "tufty":
        from devices.tufty import TuftyDisplay

        return TuftyDisplay(shaker)
    if model == "badger":
        from devices.badger import BadgerDisplay

        return BadgerDisplay(shaker)
    from devices.unsupported import UnsupportedDisplay

    return UnsupportedDisplay()
