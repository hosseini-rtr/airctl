# airctl TODO

## Done (needs real-world testing)
- [x] Virtual keyboard: two open palms open it, two thumbs up close it. Pinch types the key under the fingertip.
- [ ] Keyboard follow-ups: shift and key-repeat tuning, key layout options, focus handling check.

## Workspaces and apps
- [ ] Hold-and-cycle app switcher (Cmd+Tab style): one pose opens it, another moves through apps, release to choose.
- [ ] Jump to a specific app with a gesture (per-gesture app list, e.g. Browser, Terminal, Music).
- [ ] Move a window to another Space (check macOS limits first).

## Windows
- [ ] Restore a minimized window.
- [ ] Maximize: resize the focused window to fill the screen (needs Accessibility window control).
- [ ] Window resize with two hands (pinch both hands and pull apart or together).

## Two-hand gestures
- [ ] Two-hand tracking (optional; roughly doubles CPU use).
- [x] Two-hand palm and thumbs up detection (used by the virtual keyboard).
- [ ] Two-hand zoom: open palms spread apart or together sends Cmd+Plus / Cmd+Minus.
- [ ] Rotate or drag with two hands (later, hardest to make reliable).

## Platform and daily use
- [ ] Global hotkey or unlock pose to turn gesture control on and off.
- [ ] Calibration of hand size, pinch distance, and pointer box per user.
- [ ] Windows and Linux backends.
- [ ] Standalone app, start at login, menu bar icon.
- [ ] Unit tests for gestures, pointer mapping, and the learning agent.
