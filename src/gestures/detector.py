import math
from collections import Counter, deque

WRIST = 0
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_TIP = 8
MIDDLE_MCP = 9
FINGERS = ((8, 6), (12, 10), (16, 14), (20, 18))  # index, middle, ring, pinky (tip, pip)

FINGER_POSES = {
    (1, 1, 1, 1): "palm",
    (0, 0, 0, 0): "fist",
    (1, 0, 0, 0): "point",
    (1, 1, 0, 0): "victory",
    (1, 1, 1, 0): "three",
    (1, 0, 0, 1): "rock",
}

PINCH_RATIO = 0.2
THUMB_RATIO = 0.5
VOTE_WINDOW = 5
VOTES_NEEDED = 3


def _dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def is_pinched(hand):
    scale = _dist(hand[WRIST], hand[MIDDLE_MCP])
    return scale > 0 and _dist(hand[THUMB_TIP], hand[INDEX_TIP]) / scale < PINCH_RATIO


def finger_bits(hand):
    return tuple(
        int(_dist(hand[tip], hand[WRIST]) > _dist(hand[pip], hand[WRIST]))
        for tip, pip in FINGERS
    )


def is_pointing(hand):
    return finger_bits(hand) == (1, 0, 0, 0)


class GestureDetector:
    def __init__(
        self,
        hold_seconds=0.6,
        swipe_distance=0.25,
        swipe_window=0.45,
        cooldown=1.0,
    ):
        self.hold_seconds = hold_seconds
        self.swipe_distance = swipe_distance
        self.swipe_window = swipe_window
        self.cooldown = cooldown

        self.pose = None
        self._votes = deque(maxlen=VOTE_WINDOW)
        self._pose_since = 0.0
        self._fired = False
        self._last_swipe = float("-inf")
        self._track = deque()

    @staticmethod
    def classify(hand):
        scale = _dist(hand[WRIST], hand[MIDDLE_MCP])
        if scale == 0:
            return None

        if is_pinched(hand):
            return "pinch"

        bits = finger_bits(hand)
        if bits == (0, 0, 0, 0):
            if hand[THUMB_TIP].y < hand[INDEX_MCP].y - THUMB_RATIO * scale:
                return "thumbs_up"
            if hand[THUMB_TIP].y > hand[INDEX_MCP].y + THUMB_RATIO * scale:
                return "thumbs_down"

        return FINGER_POSES.get(bits)

    def update(self, hand, now):
        """Feed one frame (landmarks of one hand or None) and return a gesture name or None."""
        if hand is None:
            self._votes.clear()
            self._track.clear()
            self.pose = None
            self._fired = False
            return None

        self._votes.append(self.classify(hand))
        pose, count = Counter(self._votes).most_common(1)[0]
        if pose is None or count < VOTES_NEEDED:
            pose = None

        if pose != self.pose:
            self.pose = pose
            self._pose_since = now
            self._fired = False
            self._track.clear()

        if pose == "palm":
            swipe = self._check_swipe(hand[WRIST].x, now)
            if swipe:
                self._fired = True
                self._pose_since = now
                return swipe
        else:
            self._track.clear()

        if pose is not None and not self._fired:
            if now - self._pose_since >= self.hold_seconds:
                self._fired = True
                return pose

        return None

    def _check_swipe(self, x, now):
        self._track.append((now, x))
        while self._track and now - self._track[0][0] > self.swipe_window:
            self._track.popleft()

        if len(self._track) < 2 or now - self._last_swipe < self.cooldown:
            return None

        dx = x - self._track[0][1]
        if abs(dx) < self.swipe_distance:
            return None

        self._last_swipe = now
        self._track.clear()
        return "swipe_right" if dx > 0 else "swipe_left"
