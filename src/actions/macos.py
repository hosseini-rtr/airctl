import subprocess

KEY_CODES = {
    "left": 123,
    "right": 124,
    "down": 125,
    "up": 126,
    "m": 46,
    "f": 3,
}

ACTIONS = {
    "mission_control": ("up", ("control",)),
    "space_left": ("left", ("control",)),
    "space_right": ("right", ("control",)),
    "minimize_window": ("m", ("command",)),
    "fullscreen_toggle": ("f", ("command", "control")),
}


class MacOSBackend:
    name = "macos"

    def actions(self):
        return sorted(ACTIONS)

    def run(self, action):
        key, modifiers = ACTIONS[action]
        using = ", ".join(f"{modifier} down" for modifier in modifiers)
        script = (
            f'tell application "System Events" to key code {KEY_CODES[key]} '
            f"using {{{using}}}"
        )
        subprocess.run(["osascript", "-e", script], check=True)
