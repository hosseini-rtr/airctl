from dataclasses import dataclass

from pynput.keyboard import Controller as KeyboardController
from pynput.keyboard import Key

ROWS = [
    [(c, "char", c, 1.0) for c in "1234567890"],
    [(c, "char", c, 1.0) for c in "qwertyuiop"],
    [(c, "char", c, 1.0) for c in "asdfghjkl"],
    [("shift", "shift", None, 1.5)]
    + [(c, "char", c, 1.0) for c in "zxcvbnm"]
    + [("del", "backspace", None, 1.5)],
    [("space", "char", " ", 6.0), (".", "char", ".", 1.0), (",", "char", ",", 1.0), ("enter", "enter", None, 2.0)],
]
ROW_OFFSETS = [0.0, 0.0, 0.5, 0.0, 0.0]


@dataclass
class KeyCap:
    label: str
    kind: str
    value: str
    x: float
    y: float
    w: float
    h: float

    def contains(self, px, py):
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h


def build_layout(left, top, width, height):
    """Return the key list for a keyboard that fills the given rectangle (pynput coordinates)."""
    row_h = height / len(ROWS)
    unit = width / 10.0
    keys = []
    for row_index, row in enumerate(ROWS):
        x = left + ROW_OFFSETS[row_index] * unit
        y = top + row_index * row_h
        for label, kind, value, units in row:
            keys.append(KeyCap(label, kind, value, x, y, units * unit, row_h))
            x += units * unit
    return keys


class VirtualKeyboard:
    """On-screen keyboard. Keys are picked by the pointer and typed into the focused app."""

    def __init__(self, screen, max_width=1000, height=300, bottom_margin=90):
        self.left, self.top, self.screen_w, self.screen_h = screen
        width = min(max_width, self.screen_w * 0.6)
        self.rect = (
            self.left + (self.screen_w - width) / 2,
            self.top + self.screen_h - height - bottom_margin,
            width,
            height,
        )
        self.keys = build_layout(*self.rect)
        self.typer = KeyboardController()
        self.is_open = False
        self.shift = False
        self._window = None
        self._labels = {}
        self._hovered = None
        self._app = None

    def key_at(self, x, y):
        for key in self.keys:
            if key.contains(x, y):
                return key
        return None

    def press(self, key):
        if key.kind == "char":
            text = key.value.upper() if self.shift and key.value.isalpha() else key.value
            self.typer.type(text)
            self.shift = False
        elif key.kind == "shift":
            self.shift = not self.shift
        elif key.kind == "backspace":
            self.typer.tap(Key.backspace)
        elif key.kind == "enter":
            self.typer.tap(Key.enter)
        self._refresh_shift_label()

    def open(self):
        if self.is_open:
            return
        self._create_window()
        self.is_open = True

    def close(self):
        if not self.is_open:
            return
        self._window.orderOut_(None)
        self._window = None
        self._labels = {}
        self._hovered = None
        self.shift = False
        self.is_open = False

    def pump(self):
        """Process pending AppKit events so the overlay redraws. Call once per frame."""
        if not self.is_open:
            return
        from AppKit import NSDate, NSDefaultRunLoopMode, NSEventMaskAny

        app = self._app
        while True:
            event = app.nextEventMatchingMask_untilDate_inMode_dequeue_(
                NSEventMaskAny, NSDate.date(), NSDefaultRunLoopMode, True
            )
            if event is None:
                break
            app.sendEvent_(event)

    def highlight(self, x, y):
        key = self.key_at(x, y) if self.is_open else None
        if key is self._hovered:
            return
        self._set_color(self._hovered, normal=True)
        self._hovered = key
        self._set_color(key, normal=False)

    def _set_color(self, key, normal):
        if key is None or key.label not in self._labels:
            return
        from AppKit import NSColor

        label = self._labels[key.label]
        if normal:
            label.setBackgroundColor_(NSColor.colorWithWhite_alpha_(0.25, 1.0))
        else:
            label.setBackgroundColor_(NSColor.colorWithRed_green_blue_alpha_(0.2, 0.55, 0.95, 1.0))

    def _refresh_shift_label(self):
        if not self.is_open:
            return
        from AppKit import NSColor

        for key in self.keys:
            if key.kind == "shift":
                color = NSColor.colorWithRed_green_blue_alpha_(0.9, 0.5, 0.2, 1.0) if self.shift else NSColor.colorWithWhite_alpha_(0.25, 1.0)
                self._labels[key.label].setBackgroundColor_(color)

    def _create_window(self):
        from AppKit import (
            NSApplication,
            NSApplicationActivationPolicyAccessory,
            NSBackingStoreBuffered,
            NSColor,
            NSFloatingWindowLevel,
            NSFont,
            NSTextAlignmentCenter,
            NSTextField,
            NSWindow,
            NSWindowCollectionBehaviorCanJoinAllSpaces,
            NSWindowCollectionBehaviorFullScreenAuxiliary,
            NSWindowStyleMaskBorderless,
        )

        app = NSApplication.sharedApplication()
        app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        app.finishLaunching()
        self._app = app

        left, top, width, height = self.rect
        appkit_y = self.screen_h - top - height
        window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            ((left, appkit_y), (width, height)),
            NSWindowStyleMaskBorderless,
            NSBackingStoreBuffered,
            False,
        )
        window.setLevel_(NSFloatingWindowLevel)
        window.setIgnoresMouseEvents_(True)
        window.setOpaque_(False)
        window.setHasShadow_(True)
        window.setBackgroundColor_(NSColor.colorWithWhite_alpha_(0.1, 0.92))
        window.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorFullScreenAuxiliary
        )

        content = window.contentView()
        self._labels = {}
        for key in self.keys:
            local_x = key.x - left + 3
            local_y = height - (key.y - top) - key.h + 3
            label = NSTextField.labelWithString_(key.label)
            label.setFrame_(((local_x, local_y), (key.w - 6, key.h - 6)))
            label.setAlignment_(NSTextAlignmentCenter)
            label.setFont_(NSFont.systemFontOfSize_(18))
            label.setTextColor_(NSColor.whiteColor())
            label.setDrawsBackground_(True)
            label.setBackgroundColor_(NSColor.colorWithWhite_alpha_(0.25, 1.0))
            content.addSubview_(label)
            self._labels[key.label] = label

        window.orderFrontRegardless()
        self._window = window
