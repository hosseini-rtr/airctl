import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_BINDINGS = {
    "palm": "mission_control",
    "swipe_left": "space_left",
    "swipe_right": "space_right",
    "fist": "minimize_window",
}


@dataclass
class GestureSettings:
    hold_seconds: float = 0.6
    swipe_distance: float = 0.25
    swipe_window: float = 0.45
    cooldown: float = 1.0


@dataclass
class Settings:
    camera_index: int = 0
    width: int = 640
    height: int = 480
    gestures: GestureSettings = field(default_factory=GestureSettings)
    bindings: dict = field(default_factory=lambda: dict(DEFAULT_BINDINGS))


def load_settings(path=None):
    settings = Settings()
    if path is None:
        return settings

    with Path(path).open("rb") as f:
        data = tomllib.load(f)

    camera = data.get("camera", {})
    settings.camera_index = camera.get("index", settings.camera_index)
    settings.width = camera.get("width", settings.width)
    settings.height = camera.get("height", settings.height)

    for key, value in data.get("gestures", {}).items():
        if not hasattr(settings.gestures, key):
            raise ValueError(f"Unknown gesture setting: {key}")
        setattr(settings.gestures, key, value)

    settings.bindings.update(data.get("bindings", {}))
    return settings
