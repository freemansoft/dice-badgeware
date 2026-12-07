"""devices/lights.py: the case lights, written only when they change."""

import builtins
import types

from devices.lights import CaseLights


def test_lights_are_written_only_when_they_change(monkeypatch):
    calls = []
    monkeypatch.setattr(builtins, "badge", types.SimpleNamespace(caselights=calls.append), raising=False)
    lights = CaseLights()
    lights.set(False)  # they start off
    lights.set(True)
    lights.set(True)
    lights.set(False)
    assert calls == [1, 0]
