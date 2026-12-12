"""
Threshold Detection & Classification Stability Module
Implements configurable thresholding, hysteresis, and consecutive-window confirmation
to eliminate noisy flicker between ALERT and RELAXED states.
"""
from backend.config import DEFAULT_THRESHOLD, DEFAULT_HYSTERESIS, CONFIRM_WINDOWS

class ThresholdDetector:
    def __init__(
        self,
        threshold: float = DEFAULT_THRESHOLD,
        hysteresis: float = DEFAULT_HYSTERESIS,
        confirm_windows: int = CONFIRM_WINDOWS
    ):
        self.threshold = threshold
        self.hysteresis = hysteresis
        self.confirm_windows = confirm_windows

        self._current_state = "RELAXED"
        self._candidate_state = "RELAXED"
        self._consecutive_count = 0

    def update(self, alertness_score: float) -> str:
        """
        Classifies incoming alertness_score into 'ALERT' or 'RELAXED'
        using hysteresis and consecutive window confirmation.
        """
        # 1. Hysteresis determination
        # To switch into ALERT: score must reach or exceed threshold
        # To switch into RELAXED: score must drop below (threshold - hysteresis)
        if alertness_score >= self.threshold:
            instant_state = "ALERT"
        elif alertness_score <= (self.threshold - self.hysteresis):
            instant_state = "RELAXED"
        else:
            # Within deadband: keep current state as candidate
            instant_state = self._current_state

        # 2. Consecutive-window confirmation
        if instant_state == self._candidate_state:
            self._consecutive_count += 1
        else:
            self._candidate_state = instant_state
            self._consecutive_count = 1

        if self._consecutive_count >= self.confirm_windows:
            self._current_state = self._candidate_state

        return self._current_state

    def apply_calibration(self, results: dict):
        # Real EEG scores can be far below the manual slider's range, so do not clamp to it
        self.threshold = float(results.get("calculated_threshold", DEFAULT_THRESHOLD))
        self.hysteresis = float(results.get("hysteresis", DEFAULT_HYSTERESIS))

    def set_threshold(self, value: float):
        self.threshold = max(10.0, min(95.0, value))

    def set_hysteresis(self, value: float):
        self.hysteresis = max(1.0, min(20.0, value))

    def set_confirm_windows(self, value: int):
        self.confirm_windows = max(1, min(10, value))

    def reset(self):
        self._current_state = "RELAXED"
        self._candidate_state = "RELAXED"
        self._consecutive_count = 0

threshold_detector = ThresholdDetector()
