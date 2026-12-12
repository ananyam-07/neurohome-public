"""
Machine Learning Training Module for NEUROHOME
Trains and compares multiple classifiers (Random Forest, SVM, Logistic Regression, Decision Tree)
on labeled EEG feature datasets, with proper train/test splits and fitted preprocessing pipelines.
"""
import json
import csv
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

try:
    import joblib
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler, LabelEncoder
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.svm import SVC
    from sklearn.linear_model import LogisticRegression
    from sklearn.tree import DecisionTreeClassifier
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

from backend.config import MODELS_DIR
from backend.ml.model_evaluation import compute_evaluation_metrics
from backend.data.data_logger import logger

class MLTrainer:
    AVAILABLE_ALGORITHMS = ["Random Forest", "SVM", "Logistic Regression", "Decision Tree"]

    def train_models(
        self,
        csv_path: str,
        feature_cols: Optional[List[str]] = None,
        label_col: str = "label",
        algorithms: Optional[List[str]] = None,
        test_size: float = 0.25
    ) -> Dict[str, Any]:
        """
        Trains the selected models on the specified CSV dataset.
        Returns comprehensive comparison metrics and saves models to disk.
        """
        logger.log("INFO", f"Starting ML training on {csv_path}...")

        # 1. Load Data
        df = pd.read_csv(csv_path)

        # Default feature columns if none specified
        if not feature_cols:
            exclude = ["timestamp", "session_id", "participant_id", "label", "recording_condition"]
            feature_cols = [c for c in df.columns if c not in exclude and np.issubdtype(df[c].dtype, np.number)]

        if len(feature_cols) == 0:
            raise ValueError("No valid numeric feature columns found in dataset.")

        if label_col not in df.columns:
            raise ValueError(f"Label column '{label_col}' not found in dataset.")

        # Drop NaN
        df_clean = df.dropna(subset=feature_cols + [label_col])
        if len(df_clean) < 10:
            raise ValueError("Dataset too small (minimum 10 labeled samples required).")

        X = df_clean[feature_cols].values
        y_raw = df_clean[label_col].astype(str).values

        # Label encoding
        le = LabelEncoder()
        y = le.fit_transform(y_raw)
        classes = list(le.classes_)

        # Train / Test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y if len(classes) > 1 else None
        )

        # Standard Scaling (fit ONLY on train)
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        if not algorithms:
            algorithms = self.AVAILABLE_ALGORITHMS

        results = {}
        best_model_name = None
        best_f1 = -1.0

        for algo_name in algorithms:
            model = self._instantiate_model(algo_name)
            model.fit(X_train_scaled, y_train)

            y_pred = model.predict(X_test_scaled)
            metrics = compute_evaluation_metrics(y_test, y_pred, labels=list(range(len(classes))))
            metrics["labels"] = classes

            # Feature importance if applicable
            feature_importance = {}
            if hasattr(model, "feature_importances_"):
                fi = model.feature_importances_
                feature_importance = {col: round(float(val), 4) for col, val in zip(feature_cols, fi)}
            elif hasattr(model, "coef_"):
                fi = np.abs(model.coef_[0]) if model.coef_.ndim > 1 else np.abs(model.coef_)
                feature_importance = {col: round(float(val), 4) for col, val in zip(feature_cols, fi)}

            metrics["feature_importance"] = feature_importance

            # Save model bundle
            safe_name = algo_name.replace(" ", "_").lower()
            model_file = MODELS_DIR / f"{safe_name}.joblib"
            scaler_file = MODELS_DIR / f"{safe_name}_scaler.joblib"
            meta_file = MODELS_DIR / f"{safe_name}_meta.json"

            joblib.dump(model, model_file)
            joblib.dump(scaler, scaler_file)

            meta = {
                "algorithm": algo_name,
                "feature_cols": feature_cols,
                "classes": classes,
                "metrics": metrics
            }
            with open(meta_file, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)

            results[algo_name] = metrics

            if metrics["f1_score"] > best_f1:
                best_f1 = metrics["f1_score"]
                best_model_name = algo_name

        logger.log("INFO", f"ML training complete! Best model: {best_model_name} (F1: {best_f1})")

        return {
            "comparison": results,
            "best_model": best_model_name,
            "feature_columns": feature_cols,
            "classes": classes,
            "sample_count": len(df_clean)
        }

    def _instantiate_model(self, algo_name: str):
        if algo_name == "Random Forest":
            return RandomForestClassifier(n_estimators=100, max_depth=8, random_state=42)
        elif algo_name == "SVM":
            return SVC(kernel="rbf", probability=True, random_state=42)
        elif algo_name == "Logistic Regression":
            return LogisticRegression(max_iter=1000, random_state=42)
        elif algo_name == "Decision Tree":
            return DecisionTreeClassifier(max_depth=6, random_state=42)
        else:
            return RandomForestClassifier(n_estimators=100, random_state=42)

ml_trainer = MLTrainer()
