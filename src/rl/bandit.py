import json
import random
from pathlib import Path


class BanditAgent:
    """Learns which action to run for each gesture from +1 / -1 feedback."""

    def __init__(self, path, candidates, priors, epsilon=0.05, alpha=0.2, rng=None):
        self.path = Path(path)
        self.candidates = list(candidates)
        self.priors = dict(priors)
        self.epsilon = epsilon
        self.alpha = alpha
        self.rng = rng or random.Random()
        self.q = {}
        self._load()

    def values(self, gesture):
        if gesture not in self.q:
            self.q[gesture] = {}
        table = self.q[gesture]
        for action in self.candidates:
            if action not in table:
                table[action] = 1.0 if self.priors.get(gesture) == action else 0.0
        return table

    def choose(self, gesture):
        """Return (action, explored) for a gesture, or (None, False) if no candidates."""
        if not self.candidates:
            return None, False
        if self.rng.random() < self.epsilon:
            return self.rng.choice(self.candidates), True
        table = self.values(gesture)
        return max(self.candidates, key=lambda a: table[a]), False

    def update(self, gesture, action, reward):
        table = self.values(gesture)
        table[action] += self.alpha * (reward - table[action])
        self._save()

    def reset(self):
        self.q = {}
        if self.path.exists():
            self.path.unlink()

    def _load(self):
        if self.path.exists():
            with self.path.open(encoding="utf-8") as f:
                self.q = json.load(f)

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(self.q, f, indent=2, sort_keys=True)
