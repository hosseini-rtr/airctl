# airctl

`airctl` is a gesture-driven “system control” tool (think `systemctl`, but for air/hand gestures).

It uses a webcam and real-time hand tracking to recognize gestures and trigger OS-level actions such as:

- switching Spaces (workspaces)
- opening Mission Control
- minimizing the focused window
- moving the mouse pointer with your index finger and clicking with a pinch
- typing with an on-screen keyboard that you control by hand

> Platform (current): **macOS** (tested on macOS with Apple Silicon)
> Language: **Python 3.12+**. Windows and Linux backends are planned (see `TODO.md`).

---

## Features

### Hand tracking (input)

- Real-time webcam capture at 640×480 by default
- Hand landmarks from MediaPipe's hand model (one or two hands)

### Gesture recognition

- **Single-hand poses:** `palm`, `fist`, `point`, `victory`, `three`, `rock`, `thumbs_up`, `thumbs_down`, `pinch`
- **Swipes:** `swipe_left`, `swipe_right` (open palm moved sideways)
- **Two-hand poses:** `both_palm` (open the keyboard), `both_thumbs_up` (close the keyboard)
- Poses are smoothed over several frames and hold gestures fire once per hold. Swipes have a cooldown.

### Actions (macOS)

- Mission Control
- Space left / right
- Minimize focused window (Cmd+M)
- Fullscreen toggle (Ctrl+Cmd+F, optional)

### Pointer mode

- Index finger moves the cursor across the main display. A box in the middle of the camera view maps to the full screen.
- Pinch clicks (press on pinch, release when you let go, so pinch-and-hold drags).

### Virtual keyboard

- Two open palms open it, two thumbs up close it.
- Point to highlight a key, pinch to type it into the focused app.

### Learning (reinforcement learning)

- Optional. A bandit agent learns which action to run for each gesture.
- After an action fires, show `thumbs_up` to reward it or `thumbs_down` to penalize it.
- Values start from your bindings and are saved between runs.

---

## Quick start (macOS)

```bash
uv sync
uv run airctl status
uv run airctl run --preview --dry-run          # see gestures without firing actions
uv run airctl run --config configs/airctl.toml # real control
```

### Required permissions

Open System Settings → Privacy & Security and allow your terminal app (Terminal, iTerm, Ghostty, VS Code, …):

- **Camera**: needed to read the webcam. If the app is not listed, run `tccutil reset Camera`, then start airctl again and click Allow.
- **Accessibility**: needed for key presses, mouse control, and the keyboard.

Enable the Mission Control shortcuts (System Settings → Keyboard → Keyboard Shortcuts → Mission Control): "Move left a space", "Move right a space", and "Mission Control".

Restart the terminal after changing permissions.

---

## Commands

| Command | What it does |
| --- | --- |
| `airctl run` | Start the gesture loop (camera → gestures → actions). |
| `airctl run --preview` | Show a debug window with landmarks and the current pose. |
| `airctl run --dry-run` | Print gestures without firing actions. |
| `airctl run --pointer` | Turn on pointer mode. |
| `airctl run --learn` | Turn on reinforcement learning of bindings. |
| `airctl run --camera 1` | Use a different webcam index. |
| `airctl run --config <file>` | Use a TOML config file. |
| `airctl status` | Show the backend and whether the hand model is present. |
| `airctl actions list` | List actions supported by the current backend. |
| `airctl actions test <action>` | Run an action without gestures, for debugging. |
| `airctl rl show` | Show learned values for each gesture and action. |
| `airctl rl reset` | Forget learned values and go back to your bindings. |

---

## Configuration

The sample config is in `configs/airctl.toml`. Every section is optional, and anything you leave out uses the built-in default.

- `[camera]`: `index`, `width`, `height`
- `[gestures]`: `hold_seconds`, `swipe_distance`, `swipe_window`, `cooldown`
- `[bindings]`: map a gesture name to an action, for example `fist = "minimize_window"`
- `[pointer]`: `enabled`, `box`, `smoothing`, `deadzone`, optional `screen_width` / `screen_height`
- `[keyboard]`: `enabled`
- `[rl]`: `enabled`, `epsilon`, `alpha`, `feedback_seconds`, `feedback_up`, `feedback_down`, `candidates`, `path`

Unknown keys are rejected, so typos show up as errors.

---

## Project structure

- `src/`
  - `capture/`: webcam capture
  - `tracker/`: hand landmark model and download
  - `gestures/`: single-hand and two-hand gesture detection
  - `actions/`: OS backends (macOS today)
  - `pointer/`: pointer mode (cursor and pinch click)
  - `keyboard/`: on-screen virtual keyboard
  - `rl/`: learning agent
  - `config/`: settings and TOML loading
  - `engine.py`: the main loop that connects everything
  - `__main__.py`: the `airctl` CLI
- `configs/`: sample configs
- `TODO.md`: planned features
- `docs/`: development notes

---

## Development notes

### Platform limitations

- Only macOS is supported right now. Other platforms raise an error on startup.
- Keys sent by airctl go to the focused app, so click into the text field before typing with the keyboard.

### Safety

This tool generates keyboard and mouse input. Test actions with `airctl actions test` and `--dry-run` before you use it for real. Limit `[rl] candidates` to actions you're comfortable with, because learning can try other actions while exploring.

---

## License

TBD (MIT is a good default for an experiment/tool like this).

---

## Name

**airctl**: control your system “in the air”.
