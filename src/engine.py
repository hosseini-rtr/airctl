import time

import cv2

from src.capture.camera import camera
from src.gestures.detector import GestureDetector
from src.tracker.hand_tracker import HandTracker

WINDOW_NAME = "airctl"


def _draw(frame, hand, pose, last_gesture):
    if hand is not None:
        h, w, _ = frame.shape
        for lm in hand:
            cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)

    cv2.putText(frame, f"pose: {pose or '-'}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(frame, f"last: {last_gesture or '-'}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def run(settings, backend, preview=False, dry_run=False):
    unknown = [a for a in settings.bindings.values() if a not in backend.actions()]
    if unknown:
        raise ValueError(f"Unknown actions in bindings: {', '.join(unknown)}")

    tracker = HandTracker(num_hands=1)
    detector = GestureDetector(
        hold_seconds=settings.gestures.hold_seconds,
        swipe_distance=settings.gestures.swipe_distance,
        swipe_window=settings.gestures.swipe_window,
        cooldown=settings.gestures.cooldown,
    )
    last_gesture = None

    try:
        with camera(settings.camera_index, settings.width, settings.height) as cam:
            print("airctl running. Press Ctrl+C to stop.")
            while True:
                ok, frame = cam.read()
                if not ok:
                    raise RuntimeError("Webcam stopped returning frames")

                frame = cv2.flip(frame, 1)
                result = tracker.detect(frame, int(time.monotonic() * 1000))
                hand = result.hand_landmarks[0] if result.hand_landmarks else None

                gesture = detector.update(hand, time.monotonic())
                if gesture:
                    last_gesture = gesture
                    action = settings.bindings.get(gesture)
                    if action:
                        print(f"{gesture} -> {action}")
                        if not dry_run:
                            backend.run(action)
                    else:
                        print(f"{gesture} (no binding)")

                if preview:
                    _draw(frame, hand, detector.pose, last_gesture)
                    cv2.imshow(WINDOW_NAME, frame)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
    finally:
        tracker.close()
        cv2.destroyAllWindows()
