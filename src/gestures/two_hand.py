from collections import Counter, deque

from src.gestures.detector import VOTE_WINDOW, VOTES_NEEDED, GestureDetector

TWO_HAND_POSES = {
    "palm": "both_palm",
    "thumbs_up": "both_thumbs_up",
}


class TwoHandDetector:
    def __init__(self, hold_seconds=0.6):
        self.hold_seconds = hold_seconds
        self.pose = None
        self._votes = deque(maxlen=VOTE_WINDOW)
        self._pose_since = 0.0
        self._fired = False

    def reset(self):
        self._votes.clear()
        self.pose = None
        self._fired = False

    def update(self, hands, now):
        """Feed the landmarks of two hands (or None) and return a two-hand gesture or None."""
        if hands is None or len(hands) < 2:
            self.reset()
            return None

        first = GestureDetector.classify(hands[0])
        second = GestureDetector.classify(hands[1])
        self._votes.append(first if first == second and first in TWO_HAND_POSES else None)

        pose, count = Counter(self._votes).most_common(1)[0]
        if pose is None or count < VOTES_NEEDED:
            pose = None

        if pose != self.pose:
            self.pose = pose
            self._pose_since = now
            self._fired = False

        if pose is not None and not self._fired and now - self._pose_since >= self.hold_seconds:
            self._fired = True
            return TWO_HAND_POSES[pose]

        return None
