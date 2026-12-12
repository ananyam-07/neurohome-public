"""
EEG Acquisition Loop & Buffer Manager
Continuously ingests samples from GeloAdapter, runs pre-filtering,
manages sliding window buffer, and monitors signal quality.
"""
import time
from collections import deque
import numpy as np
from scipy.signal import butter, sosfiltfilt
from typing import Optional

from backend.config import SAMPLE_RATE, WINDOW_SECS, ARTIFACT_THRESHOLD_UV
from backend.eeg.gelo_adapter import gelo_adapter
from backend.eeg.eeg_preprocessing import eeg_preprocessor
from backend.eeg.feature_extraction import feature_extractor

class EEGAcquisition:
    def __init__(self, fs: int = SAMPLE_RATE, buffer_secs: float = 30.0):
        self.fs = fs
        self.buffer_len = int(fs * buffer_secs)
        self.window_len = int(fs * WINDOW_SECS)
        self._raw_buffer = deque(maxlen=self.buffer_len)
        self._filtered_buffer = deque(maxlen=self.buffer_len)
        self.is_acquiring = False
        self.signal_quality = 95.0  # Percentage (0-100%)
        self.last_sample_val = 0.0
        self._last_data_time = 0.0

    def configure(self, fs: int):
        """Switch to a new source: match its sampling rate and drop the previous source's data."""
        self.fs = fs
        self.buffer_len = int(fs * 30.0)
        self.window_len = int(fs * WINDOW_SECS)
        self._raw_buffer = deque(maxlen=self.buffer_len)
        self._filtered_buffer = deque(maxlen=self.buffer_len)
        self.last_sample_val = 0.0
        self._last_data_time = 0.0
        eeg_preprocessor.configure(fs)
        feature_extractor.fs = fs

    def signal_problem(self) -> Optional[str]:
        """Why the current window must not be used for decisions, or None if it is usable."""
        if time.monotonic() - self._last_data_time > 1.0:
            return "No EEG data is arriving from the headset."
        if len(self._filtered_buffer) < self.window_len:
            return "Collecting the first EEG window..."
        # Judge only the bands used for the alertness score. Dry electrodes always drift slowly
        # (hundreds of uV below 3 Hz), which does not affect theta, alpha or beta.
        sos = butter(2, [3.0, 30.0], btype="bandpass", fs=self.fs, output="sos")
        edge = int(self.fs * 0.4)
        ptp = float(np.ptp(sosfiltfilt(sos, self.get_window())[edge:-edge]))
        if ptp < 1.0:
            return "The EEG signal is flat. Check that the headset is worn properly."
        if ptp > ARTIFACT_THRESHOLD_UV:
            return "Too much noise or movement. Sit still and press the electrodes against your skin."
        return None

    def start(self):
        self.is_acquiring = True

    def stop(self):
        self.is_acquiring = False

    def push_sample_block(self, block: np.ndarray) -> np.ndarray:
        """
        Receives raw samples, applies real-time streaming filter, updates ring buffers,
        and estimates signal quality.
        """
        if len(block) == 0:
            return block

        self._last_data_time = time.monotonic()

        # Filter block
        filtered = eeg_preprocessor.filter_sample_block(block)

        for r, f in zip(block, filtered):
            self._raw_buffer.append(float(r))
            self._filtered_buffer.append(float(f))

        self.last_sample_val = float(filtered[-1])

        # Compute signal quality based on clipping / ptp / noise
        ptp = float(np.ptp(filtered))
        if ptp > 200.0:  # Excessive artifact
            self.signal_quality = max(20.0, self.signal_quality - 5.0)
        elif ptp < 1.0:  # Disconnected or flatline
            self.signal_quality = max(10.0, self.signal_quality - 10.0)
        else:
            self.signal_quality = min(100.0, self.signal_quality + 1.0)

        return filtered

    def get_window(self) -> np.ndarray:
        """Get the latest WINDOW_SECS of filtered data for feature extraction."""
        if len(self._filtered_buffer) < self.window_len:
            pad = np.zeros(self.window_len - len(self._filtered_buffer))
            return np.concatenate([pad, np.array(self._filtered_buffer)])
        return np.array(list(self._filtered_buffer)[-self.window_len:])

    def get_recent_samples(self, num_points: int = 500) -> list:
        """Returns the most recent n points for real-time waveform display."""
        if len(self._filtered_buffer) == 0:
            return []
        points = list(self._filtered_buffer)[-num_points:]
        return points

eeg_acquisition = EEGAcquisition()
