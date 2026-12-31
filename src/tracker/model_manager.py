from pathlib import Path
from urllib.request import urlretrieve

from src.tracker.paths import HAND_MODEL_URL, MODEL_PATH


class ModelManager:
    @staticmethod
    def ensure_model() -> Path:
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

        if MODEL_PATH.exists():
            return MODEL_PATH

        print("Downloading hand model...")

        urlretrieve(HAND_MODEL_URL, MODEL_PATH)

        print(f"Model saved at {MODEL_PATH}")

        return MODEL_PATH
