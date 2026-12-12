"""
Baseline Calibration Module for NEUROHOME
Computes individualized alertness baseline and personalized threshold from
resting (relaxed) and attention-task (alert) recordings.
"""
import time
import json
import numpy as np
from typing import Dict, Any, List, Optional
from backend.config import DATASETS_DIR, DEFAULT_THRESHOLD, DEFAULT_HYSTERESIS
from backend.data.data_logger import logger

CALIBRATION_FILE = DATASETS_DIR / "calibration.json"            # synthetic / CSV
LIVE_CALIBRATION_FILE = DATASETS_DIR / "calibration_headset.json"  # real headset


class BaselineCalibrator:
    def __init__(self):
        self.is_calibrating = False
        self.current_step = "idle"  # "idle", "relaxed_baseline", "alert_baseline", "completed"
        self._relaxed_scores: List[float] = []
        self._alert_scores: List[float] = []
        self._relaxed_alphas: List[float] = []
        self._alert_betas: List[float] = []
        self.step_start_time = 0.0
        self.step_duration = 30.0  # seconds per step
        self.live = False
        self.last_error: Optional[str] = None
        self.results: Dict[str, Any] = self._load_saved_calibration()

    @property
    def _file(self):
        return LIVE_CALIBRATION_FILE if self.live else CALIBRATION_FILE

    def use_source(self, live: bool):
        """Real-headset and synthetic calibrations are kept apart; load the matching one."""
        if self.is_calibrating:
            self.stop_calibration()
        self.live = live
        self.last_error = None
        self.current_step = "idle"
        self.results = self._load_saved_calibration()

    def _step_done(self, elapsed: float, scores: List[float]) -> bool:
        # Snapshots arrive about every 0.25 s. On a real headset bad windows are skipped, so
        # the step waits until at least half of the expected good ones were collected.
        return elapsed >= self.step_duration and (not self.live or len(scores) >= self.step_duration * 2)

    def start_calibration(self, duration_per_step: float = 30.0):
        self.is_calibrating = True
        self.last_error = None
        self.step_duration = max(5.0, float(duration_per_step))
        self.current_step = "relaxed_baseline"
        self.step_start_time = time.time()
        self._relaxed_scores.clear()
        self._alert_scores.clear()
        self._relaxed_alphas.clear()
        self._alert_betas.clear()
        logger.log("INFO", f"Baseline calibration started. Step 1: Relaxed baseline ({self.step_duration:.0f}s)")

    def add_feature_snapshot(self, features: Dict[str, float]) -> bool:
        """
        Adds a feature snapshot during active calibration.
        Returns True on the exact tick calibration completes.
        """
        if not self.is_calibrating:
            return False

        elapsed = time.time() - self.step_start_time
        score = features.get("alertness_score", 50.0)
        alpha = features.get("alpha_power", 0.0)
        beta = features.get("beta_power", 0.0)

        if self.current_step == "relaxed_baseline":
            self._relaxed_scores.append(score)
            self._relaxed_alphas.append(alpha)
            if self._step_done(elapsed, self._relaxed_scores):
                self.current_step = "alert_baseline"
                self.step_start_time = time.time()
                logger.log("INFO", f"Step 1 complete. Starting Step 2: Attention task baseline ({self.step_duration:.0f}s)")

        elif self.current_step == "alert_baseline":
            self._alert_scores.append(score)
            self._alert_betas.append(beta)
            if self._step_done(elapsed, self._alert_scores):
                return self._finalize_calibration()

        return False

    def _finalize_calibration(self) -> bool:
        self.current_step = "completed"
        self.is_calibrating = False

        mean_relaxed = float(np.mean(self._relaxed_scores)) if self._relaxed_scores else 40.0
        mean_alert   = float(np.mean(self._alert_scores)) if self._alert_scores else 75.0
        mean_alpha   = float(np.mean(self._relaxed_alphas)) if self._relaxed_alphas else 15.0
        mean_beta    = float(np.mean(self._alert_betas)) if self._alert_betas else 10.0

        # Usable only if ALERT is clearly above RELAXED compared with how much the scores vary
        spread = float(np.sqrt((np.var(self._relaxed_scores) + np.var(self._alert_scores)) / 2.0))
        if self.live and mean_alert - mean_relaxed < max(1.0, 0.5 * spread):
            self.current_step = "idle"
            self.last_error = (
                f"Calibration failed: RELAXED ({mean_relaxed:.1f}) and ALERT ({mean_alert:.1f}) scores are too "
                "similar. Close your eyes and relax in stage 1, do mental arithmetic with eyes open in stage 2. "
                "The previous threshold was kept."
            )
            logger.log("WARNING", self.last_error)
            return False

        if mean_alert > mean_relaxed:
            calc_threshold = (mean_relaxed + mean_alert) / 2.0
        else:
            calc_threshold = DEFAULT_THRESHOLD

        calc_threshold = float(np.clip(calc_threshold, 1.0 if self.live else 25.0, 85.0))

        self.results = {
            "timestamp": time.time(),
            "calculated_threshold": round(calc_threshold, 1),
            "relaxed_mean_score": round(mean_relaxed, 1),
            "alert_mean_score": round(mean_alert, 1),
            "baseline_alpha_power": round(mean_alpha, 2),
            "baseline_beta_power": round(mean_beta, 2),
            "samples_collected": len(self._relaxed_scores) + len(self._alert_scores)
        }
        if self.live:
            # Keep the dead band inside the gap between the two states
            self.results["hysteresis"] = round(min(DEFAULT_HYSTERESIS, (mean_alert - mean_relaxed) / 4.0), 1)

        try:
            with open(self._file, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2)
        except Exception:
            pass

        logger.log("INFO", f"Calibration finished! Personalized threshold: {calc_threshold:.1f}%")
        return True

    def stop_calibration(self):
        self.is_calibrating = False
        self.current_step = "idle"
        logger.log("INFO", "Calibration aborted.")

    def set_manual_threshold(self, threshold: float):
        threshold = float(np.clip(threshold, 20.0, 95.0))
        self.results["calculated_threshold"] = round(threshold, 1)
        try:
            with open(self._file, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2)
        except Exception:
            pass
        logger.log("INFO", f"Manual threshold configured: {threshold:.1f}%")

    def get_status(self) -> Dict[str, Any]:
        elapsed = max(0.0, time.time() - self.step_start_time) if self.is_calibrating else 0.0
        pct = min(100.0, (elapsed / self.step_duration) * 100.0) if (self.is_calibrating and self.step_duration > 0) else 0.0
        return {
            "is_calibrating": self.is_calibrating,
            "step": self.current_step,
            "step_duration": self.step_duration,
            "elapsed_s": round(elapsed, 1),
            "progress_pct": round(pct, 1),
            "samples_so_far": len(self._relaxed_scores) + len(self._alert_scores),
            "results": self.results,
            "last_error": self.last_error,
        }

    def _load_saved_calibration(self) -> Dict[str, Any]:
        if self._file.exists():
            try:
                with open(self._file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "timestamp": 0,
            "calculated_threshold": DEFAULT_THRESHOLD,
            "relaxed_mean_score": 45.0,
            "alert_mean_score": 75.0,
            "baseline_alpha_power": 12.5,
            "baseline_beta_power": 8.0,
            "samples_collected": 0
        }


baseline_calibrator = BaselineCalibrator()
