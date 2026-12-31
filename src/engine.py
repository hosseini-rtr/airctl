import time
from pathlib import Path

import cv2

from src.capture.camera import camera
from src.gestures.detector import GestureDetector
from src.gestures.two_hand import TwoHandDetector
from src.keyboard import VirtualKeyboard
from src.pointer import PointerController
from src.pointer.controller import main_screen_bounds
from src.rl import BanditAgent
from src.tracker.hand_tracker import HandTracker

WINDOW_NAME = "airctl"


def _draw(frame, hands, pose, last_gesture):
    h, w, _ = frame.shape
    for hand in hands:
        for lm in hand:
            cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)

    cv2.putText(frame, f"pose: {pose or '-'}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(frame, f"last: {last_gesture or '-'}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def _wait_for_frames(cam, attempts=30):
    for _ in range(attempts):
        ok, _ = cam.read()
        if ok:
            return True
    return False


def _make_agent(settings, backend):
    rl = settings.rl
    candidates = rl.candidates or backend.actions()
    unknown = [a for a in candidates if a not in backend.actions()]
    if unknown:
        raise ValueError(f"Unknown RL candidate actions: {', '.join(unknown)}")
    return BanditAgent(
        Path(rl.path).expanduser(),
        candidates=candidates,
        priors=settings.bindings,
        epsilon=rl.epsilon,
        alpha=rl.alpha,
    )


def _make_pointer(pointer_settings):
    screen = None
    if pointer_settings.screen_width and pointer_settings.screen_height:
        screen = (pointer_settings.screen_width, pointer_settings.screen_height)
    return PointerController(
        box=pointer_settings.box,
        smoothing=pointer_settings.smoothing,
        deadzone=pointer_settings.deadzone,
        screen=screen,
    )


def run(settings, backend, preview=False, dry_run=False):
    unknown = [a for a in settings.bindings.values() if a not in backend.actions()]
    if unknown:
        raise ValueError(f"Unknown actions in bindings: {', '.join(unknown)}")

    agent = _make_agent(settings, backend) if settings.rl.enabled else None
    feedback = {settings.rl.feedback_up: 1.0, settings.rl.feedback_down: -1.0}
    pending = None  # (gesture, action, expires_at) waiting for thumbs feedback

    pointer = None
    keyboard = None
    if not dry_run:
        if settings.pointer.enabled or settings.keyboard.enabled:
            pointer = _make_pointer(settings.pointer)
        if settings.keyboard.enabled:
            keyboard = VirtualKeyboard(main_screen_bounds())

    tracker = HandTracker(num_hands=2)
    detector = GestureDetector(
        hold_seconds=settings.gestures.hold_seconds,
        swipe_distance=settings.gestures.swipe_distance,
        swipe_window=settings.gestures.swipe_window,
        cooldown=settings.gestures.cooldown,
    )
    two_hand = TwoHandDetector(hold_seconds=settings.gestures.hold_seconds)
    last_gesture = None

    try:
        with camera(settings.camera_index, settings.width, settings.height) as cam:
            if not _wait_for_frames(cam):
                raise RuntimeError(
                    f"Webcam {settings.camera_index} opened but returned no frames. "
                    "On macOS, allow camera access for your terminal app in "
                    "System Settings → Privacy & Security → Camera, then restart the terminal. "
                    "If you have several cameras, try --camera 1."
                )

            print("airctl running. Press Ctrl+C to stop.")
            while True:
                ok, frame = cam.read()
                if not ok:
                    raise RuntimeError("Webcam stopped returning frames")

                frame = cv2.flip(frame, 1)
                result = tracker.detect(frame, int(time.monotonic() * 1000))
                hands = result.hand_landmarks

                now = time.monotonic()
                two_hands = len(hands) >= 2
                two_gesture = two_hand.update(hands if two_hands else None, now)
                hand = None if two_hands else (hands[0] if hands else None)

                if two_gesture == "both_palm" and keyboard and not keyboard.is_open:
                    keyboard.open()
                    print("keyboard opened")
                elif two_gesture == "both_thumbs_up" and keyboard and keyboard.is_open:
                    keyboard.close()
                    print("keyboard closed")

                keyboard_open = bool(keyboard and keyboard.is_open)
                if pointer:
                    pointer.click = not keyboard_open
                    allowed = settings.pointer.enabled or keyboard_open
                    pointing = pointer.update(hand if allowed else None)
                else:
                    pointing = False

                if keyboard_open:
                    cx, cy = pointer.mouse.position
                    keyboard.highlight(cx, cy)
                    if pointer.pinch_started:
                        key = keyboard.key_at(cx, cy)
                        if key:
                            keyboard.press(key)
                            print(f"typed {key.label}")
                    keyboard.pump()

                gesture = detector.update(None if pointing else hand, now)
                if pending and now >= pending[2]:
                    print(f"no feedback for {pending[1]}")
                    pending = None

                if gesture:
                    last_gesture = gesture

                    if agent and pending and gesture in feedback:
                        trigger, action, _ = pending
                        agent.update(trigger, action, feedback[gesture])
                        verdict = "rewarded" if feedback[gesture] > 0 else "penalized"
                        print(f"{verdict} {trigger} -> {action}")
                        pending = None

                    elif agent and gesture in settings.bindings:
                        action, explored = agent.choose(gesture)
                        if action:
                            tag = " (explore)" if explored else ""
                            print(f"{gesture} -> {action}{tag}")
                            if not dry_run:
                                backend.run(action)
                            pending = (gesture, action, now + settings.rl.feedback_seconds)

                    else:
                        action = settings.bindings.get(gesture)
                        if action:
                            print(f"{gesture} -> {action}")
                            if not dry_run:
                                backend.run(action)
                        else:
                            print(f"{gesture} (no binding)")

                if preview:
                    _draw(frame, hands, detector.pose, last_gesture)
                    cv2.imshow(WINDOW_NAME, frame)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
    finally:
        if pointer:
            pointer.release()
        if keyboard:
            keyboard.close()
        tracker.close()
        cv2.destroyAllWindows()
