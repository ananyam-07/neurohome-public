"""
Scientific EEG Preprocessing Module
Implements bandpass filtering (0.5-45 Hz), powerline notch filtering (50 Hz),
artifact detection, baseline correction, and normalization.
"""
import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi, iirnotch, tf2sos
from backend.config import SAMPLE_RATE, ARTIFACT_THRESHOLD_UV

class EEGPreprocessor:
    def __init__(self, fs: int = SAMPLE_RATE):
        self.configure(fs)

    def configure(self, fs: int):
        """(Re)build the filters for a sampling rate and clear their state."""
        self.fs = fs
        self._primed = False
        # 4th-order Butterworth Bandpass filter (0.5 Hz - 45.0 Hz)
        self._bp_sos = butter(4, [0.5, 45.0], btype="bandpass", fs=self.fs, output="sos")
        # Notch filter at 50.0 Hz (European/Asian standard; configurable)
        b, a = iirnotch(50.0, 30.0, fs=self.fs)
        self._notch_sos = tf2sos(b, a)

        # Real-time filter state
        self._bp_zi = sosfilt_zi(self._bp_sos) * 0.0
        self._notch_zi = sosfilt_zi(self._notch_sos) * 0.0

    def filter_sample_block(self, raw_samples: np.ndarray) -> np.ndarray:
        """
        Stream filtering: maintains filter initial conditions across successive sample blocks.
        """
        if len(raw_samples) == 0:
            return raw_samples
        data = raw_samples.astype(np.float64)
        if not self._primed:
            # Start settled on the electrode DC offset (hundreds of mV on dry electrodes);
            # otherwise the step from zero rings through the 0.5 Hz filter for many seconds.
            self._bp_zi = sosfilt_zi(self._bp_sos) * data[0]
            self._primed = True
        filtered, self._bp_zi = sosfilt(self._bp_sos, data, zi=self._bp_zi)
        filtered, self._notch_zi = sosfilt(self._notch_sos, filtered, zi=self._notch_zi)
        return filtered.astype(np.float32)

    def filter_epoch(self, epoch: np.ndarray) -> np.ndarray:
        """Filter an entire epoch without modifying streaming state."""
        filtered = sosfilt(self._bp_sos, epoch)
        filtered = sosfilt(self._notch_sos, filtered)
        return filtered

    def detect_artifacts(self, epoch: np.ndarray, threshold_uv: float = ARTIFACT_THRESHOLD_UV) -> bool:
        """
        Returns True if peak-to-peak amplitude exceeds threshold (blink, muscle, or motion artifact).
        """
        if len(epoch) == 0:
            return False
        ptp = float(np.ptp(epoch))
        return ptp > threshold_uv

    def baseline_correct(self, epoch: np.ndarray) -> np.ndarray:
        """Subtract mean to eliminate DC offset."""
        if len(epoch) == 0:
            return epoch
        return epoch - np.mean(epoch)

    def normalize(self, epoch: np.ndarray) -> np.ndarray:
        """Z-score normalization of EEG epoch."""
        std = np.std(epoch)
        if std == 0:
            return epoch - np.mean(epoch)
        return (epoch - np.mean(epoch)) / std

eeg_preprocessor = EEGPreprocessor()
