import subprocess

from pynput.mouse import Button, Controller

from src.gestures.detector import INDEX_TIP, is_pinched, is_pointing


def main_screen_bounds():
    """Return (left, top, width, height) of the main display in points."""
    try:
        from Quartz import CGDisplayBounds, CGMainDisplayID

        rect = CGDisplayBounds(CGMainDisplayID())
        return (
            int(rect.origin.x),
            int(rect.origin.y),
            int(rect.size.width),
            int(rect.size.height),
        )
    except ImportError:
        out = subprocess.run(
            ["osascript", "-e", 'tell application "Finder" to get bounds of window of desktop'],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        left, top, right, bottom = (int(v) for v in out.strip().split(","))
        return left, top, right - left, bottom - top


def _clamp(v):
    return min(1.0, max(0.0, v))


class PointerController:
    def __init__(self, box, smoothing=0.35, deadzone=2.0, screen=None):
        self.x0, self.y0, self.x1, self.y1 = box
        self.smoothing = smoothing
        self.deadzone = deadzone
        if screen:
            self.left, self.top = 0, 0
            self.width, self.height = screen
        else:
            self.left, self.top, self.width, self.height = main_screen_bounds()
        self.mouse = Controller()
        self.click = True
        self.pinch_started = False
        self._pos = None
        self._pressed = False
        self._was_pinched = False

    def update(self, hand):
        """Move the cursor and click on pinch. Returns True while the hand controls the pointer."""
        self.pinch_started = False
        if hand is None:
            self.release()
            self._pos = None
            self._was_pinched = False
            return False

        pinched = is_pinched(hand)
        self.pinch_started = pinched and not self._was_pinched
        self._was_pinched = pinched
        if pinched and not self._pressed and self.click:
            self.mouse.press(Button.left)
            self._pressed = True
        elif not pinched:
            self.release()

        if pinched:
            return True
        if is_pointing(hand):
            self._move(hand[INDEX_TIP])
            return True
        return False

    def _move(self, tip):
        nx = _clamp((tip.x - self.x0) / (self.x1 - self.x0))
        ny = _clamp((tip.y - self.y0) / (self.y1 - self.y0))
        target = (self.left + nx * self.width, self.top + ny * self.height)

        if self._pos is None:
            self._pos = target
        else:
            px, py = self._pos
            self._pos = (
                px + (target[0] - px) * self.smoothing,
                py + (target[1] - py) * self.smoothing,
            )

        x, y = self._pos
        cx, cy = self.mouse.position
        if abs(x - cx) >= self.deadzone or abs(y - cy) >= self.deadzone:
            self.mouse.position = (round(x), round(y))

    def release(self):
        if self._pressed:
            self.mouse.release(Button.left)
            self._pressed = False
