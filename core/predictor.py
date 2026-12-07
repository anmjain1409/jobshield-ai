"""Model loading (cached) and prediction."""
import json
import os
import threading

import joblib

from config import MODEL_FILES
from core.preprocessing import combine_fields, preprocess_text

LABEL_FAKE = "Potentially Fake"
LABEL_GENUINE = "Likely Genuine"


class ModelNotAvailable(RuntimeError):
    """Raised when no trained model files exist."""


class ModelRegistry:
    """Loads the joblib pipelines lazily and keeps them in memory."""

    def __init__(self, model_dir):
        self.model_dir = model_dir
        self._cache = {}
        self._lock = threading.Lock()

    def _path(self, key):
        return os.path.join(self.model_dir, MODEL_FILES[key][1])

    def available(self):
        return [k for k in MODEL_FILES if os.path.exists(self._path(k))]

    def best_model(self):
        """Best model name from metrics.json (falls back to the first available model)."""
        metrics = os.path.join(self.model_dir, "metrics.json")
        if os.path.exists(metrics):
            with open(metrics, encoding="utf-8") as f:
                best = json.load(f).get("best_model")
            if best in self.available():
                return best
        avail = self.available()
        if not avail:
            raise ModelNotAvailable("No trained model found. Run: python train_model.py")
        return avail[0]

    def get(self, key):
        if key not in MODEL_FILES:
            raise ValueError(f"Unknown model '{key}'. Choose one of: {', '.join(MODEL_FILES)}")
        with self._lock:
            if key not in self._cache:
                if not os.path.exists(self._path(key)):
                    raise ModelNotAvailable(f"Model file for '{key}' not found. Run: python train_model.py")
                self._cache[key] = joblib.load(self._path(key))
            return self._cache[key]

    def predict(self, job: dict, model_key=None) -> dict:
        key = model_key or self.best_model()
        pipeline = self.get(key)
        text = combine_fields(job.get("title", ""), job.get("company_profile", ""),
                              job.get("description", ""), job.get("requirements", ""),
                              job.get("benefits", ""))
        clean = preprocess_text(text)
        proba = pipeline.predict_proba([clean])[0]
        classes = list(pipeline.classes_)
        p_fake = float(proba[classes.index(1)])
        is_fake = bool(pipeline.predict([clean])[0] == 1)
        return {
            "model_name": key,
            "model_display": MODEL_FILES[key][0],
            "is_fake": is_fake,
            "label": LABEL_FAKE if is_fake else LABEL_GENUINE,
            "fake_probability": round(p_fake, 4),
            "confidence": round(p_fake if is_fake else 1.0 - p_fake, 4),
        }
