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
class RLSettings:
    enabled: bool = False
    epsilon: float = 0.05
    alpha: float = 0.2
    feedback_seconds: float = 4.0
    feedback_up: str = "thumbs_up"
    feedback_down: str = "thumbs_down"
    candidates: list = field(default_factory=list)  # empty = all backend actions
    path: str = "~/.config/airctl/rl_table.json"


@dataclass
class PointerSettings:
    enabled: bool = False
    box: list = field(default_factory=lambda: [0.2, 0.2, 0.8, 0.8])  # camera area mapped to the screen
    smoothing: float = 0.35
    deadzone: float = 2.0
    screen_width: int = 0  # 0 = detect automatically
    screen_height: int = 0


@dataclass
class KeyboardSettings:
    enabled: bool = True  # two open palms open it, two thumbs up close it


@dataclass
class Settings:
    camera_index: int = 0
    width: int = 640
    height: int = 480
    gestures: GestureSettings = field(default_factory=GestureSettings)
    bindings: dict = field(default_factory=lambda: dict(DEFAULT_BINDINGS))
    rl: RLSettings = field(default_factory=RLSettings)
    pointer: PointerSettings = field(default_factory=PointerSettings)
    keyboard: KeyboardSettings = field(default_factory=KeyboardSettings)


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

    for key, value in data.get("rl", {}).items():
        if not hasattr(settings.rl, key):
            raise ValueError(f"Unknown rl setting: {key}")
        setattr(settings.rl, key, value)

    for key, value in data.get("pointer", {}).items():
        if not hasattr(settings.pointer, key):
            raise ValueError(f"Unknown pointer setting: {key}")
        setattr(settings.pointer, key, value)

    for key, value in data.get("keyboard", {}).items():
        if not hasattr(settings.keyboard, key):
            raise ValueError(f"Unknown keyboard setting: {key}")
        setattr(settings.keyboard, key, value)
    return settings
