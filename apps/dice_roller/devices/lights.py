"""The badge's four case lights (badge.caselights(), the same on the
Tufty and the Badger). The displays light them while a shake's roll is
on its way to the screen: until the Tufty's dice land, or through the
Badger's e-ink refresh. Written only when they change."""


class CaseLights:
    def __init__(self):
        self.on = False  # off when an app starts

    def set(self, on):
        if on != self.on:
            badge.caselights(1 if on else 0)
            self.on = on
