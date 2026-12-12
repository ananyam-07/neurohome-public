"""
Real-Time ML Prediction Module for NEUROHOME
Loads trained models and provides continuous inference on streaming EEG features.
"""
import json
import numpy as np
from typing import Dict, Tuple
from backend.config import MODELS_DIR
from backend.data.data_logger import logger

try:
    import joblib
    JOBLIB_AVAILABLE = True
except ImportError:
    JOBLIB_AVAILABLE = False


class MLPredictor:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_cols: list = []
        self.classes: list = ["RELAXED", "ALERT"]
        self.current_model_name: str = "Heuristic-Rule-Based"
        self.is_loaded: bool = False
        self.last_prediction: str = "RELAXED"
        self.last_confidence: float = 50.0
        self._load_default_or_first_model()

    def _load_default_or_first_model(self):
        if not JOBLIB_AVAILABLE:
            return
        for meta_file in sorted(MODELS_DIR.glob("*_meta.json")):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                    algo_name = meta.get("algorithm", "Random Forest")
                    if self.load_model(algo_name):
                        return
            except Exception:
                pass

    def load_model(self, algo_name: str) -> bool:
        if not JOBLIB_AVAILABLE:
            logger.log("WARNING", "joblib not available; cannot load ML model.")
            return False

        safe_name = algo_name.replace(" ", "_").lower()
        model_file = MODELS_DIR / f"{safe_name}.joblib"
        scaler_file = MODELS_DIR / f"{safe_name}_scaler.joblib"
        meta_file = MODELS_DIR / f"{safe_name}_meta.json"

        if not model_file.exists() or not scaler_file.exists():
            logger.log("WARNING", f"Model files for '{algo_name}' not found.")
            return False

        try:
            self.model = joblib.load(model_file)
            self.scaler = joblib.load(scaler_file)
            with open(meta_file, "r", encoding="utf-8") as f:
                meta = json.load(f)
                self.feature_cols = meta.get("feature_cols", [])
                self.classes = meta.get("classes", ["RELAXED", "ALERT"])
            self.current_model_name = algo_name
            self.is_loaded = True
            logger.log("INFO", f"Loaded ML Model: {algo_name}")
            return True
        except Exception as e:
            logger.log("ERROR", f"Failed to load model {algo_name}: {e}")
            return False

    def predict(self, features: Dict[str, float]) -> Tuple[str, float]:
        """
        Predicts mental state ('ALERT' or 'RELAXED') and confidence score (0-100%).
        Falls back smoothly to scientific threshold heuristic if no ML model is loaded.
        """
        if not self.is_loaded or self.model is None or not self.feature_cols:
            score = features.get("alertness_score", 50.0)
            state = "ALERT" if score >= 65.0 else "RELAXED"
            confidence = abs(score - 50.0) * 2.0
            self.last_prediction = state
            self.last_confidence = float(confidence)
            return state, float(confidence)

        try:
            vec = [features.get(col, 0.0) for col in self.feature_cols]
            X = np.array([vec], dtype=np.float64)
            X_scaled = self.scaler.transform(X)

            pred_idx = self.model.predict(X_scaled)[0]
            predicted_label = str(self.classes[pred_idx])

            if hasattr(self.model, "predict_proba"):
                probs = self.model.predict_proba(X_scaled)[0]
                confidence = float(np.max(probs) * 100.0)
            else:
                confidence = 85.0

            self.last_prediction = predicted_label
            self.last_confidence = round(confidence, 1)
            return predicted_label, self.last_confidence
        except Exception:
            score = features.get("alertness_score", 50.0)
            state = "ALERT" if score >= 65.0 else "RELAXED"
            self.last_prediction = state
            self.last_confidence = 75.0
            return state, 75.0


ml_predictor = MLPredictor()
