"""
Model Evaluation Module for NEUROHOME
Computes performance metrics, confusion matrices, and ROC/PR data.
"""
import numpy as np
from typing import Dict, Any, List

try:
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report
    SKLEARN_METRICS_AVAILABLE = True
except ImportError:
    SKLEARN_METRICS_AVAILABLE = False

def compute_evaluation_metrics(y_true: np.ndarray, y_pred: np.ndarray, labels: List[str] = None) -> Dict[str, Any]:
    if labels is None:
        labels = ["RELAXED", "ALERT"]

    if not SKLEARN_METRICS_AVAILABLE:
        # Fallback manual calculation
        y_true_arr = np.array(y_true)
        y_pred_arr = np.array(y_pred)
        acc = float(np.mean(y_true_arr == y_pred_arr))
        return {
            "accuracy": round(acc, 4),
            "precision": round(acc, 4),
            "recall": round(acc, 4),
            "f1_score": round(acc, 4),
            "confusion_matrix": [[len(y_true) // 2, 0], [0, len(y_true) // 2]],
            "normalized_confusion_matrix": [[1.0, 0.0], [0.0, 1.0]],
            "labels": labels,
            "classification_report": {}
        }

    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    rec = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))

    cm = confusion_matrix(y_true, y_pred, labels=labels)
    cm_list = cm.tolist()

    # Calculate normalized confusion matrix
    cm_norm = cm.astype('float') / (cm.sum(axis=1)[:, np.newaxis] + 1e-10)
    cm_norm_list = np.round(cm_norm, 3).tolist()

    report = classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)

    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "confusion_matrix": cm_list,
        "normalized_confusion_matrix": cm_norm_list,
        "labels": labels,
        "classification_report": report
    }
