"""
Scientific EEG Feature Extraction Module
Extracts time-domain metrics, Welch Power Spectral Density (PSD),
absolute and relative band powers (delta, theta, alpha, beta),
Individual Alpha Peak Frequency (IAPF), and calibrated Alertness Score.
"""
import numpy as np
from scipy.signal import welch
from typing import Dict, Any, Tuple
from backend.config import SAMPLE_RATE, BANDS

class FeatureExtractor:
    def __init__(self, fs: int = SAMPLE_RATE):
        self.fs = fs

    def extract(self, epoch: np.ndarray) -> Dict[str, float]:
        """
        Extract all scientific features from an EEG epoch (e.g. 4 seconds @ 256Hz = 1024 points).
        """
        if len(epoch) < 64:
            return self._empty_features()

        epoch = epoch.astype(np.float64)

        # 1. Time-Domain Features
        mean_amp = float(np.mean(epoch))
        variance = float(np.var(epoch))
        std_dev  = float(np.std(epoch))
        rms      = float(np.sqrt(np.mean(epoch**2)))
        ptp      = float(np.ptp(epoch))

        # 2. Frequency-Domain Features via Welch PSD
        # nperseg = 2 seconds of data for 0.5Hz resolution
        nperseg = min(len(epoch), self.fs * 2)
        noverlap = nperseg // 2
        freqs, psd = welch(epoch, fs=self.fs, nperseg=nperseg, noverlap=noverlap, scaling="density")

        delta_power = self._integrate_band(freqs, psd, *BANDS["delta"])
        theta_power = self._integrate_band(freqs, psd, *BANDS["theta"])
        alpha_power = self._integrate_band(freqs, psd, *BANDS["alpha"])
        beta_power  = self._integrate_band(freqs, psd, *BANDS["beta"])

        total_power = delta_power + theta_power + alpha_power + beta_power + 1e-10

        rel_alpha = alpha_power / total_power
        rel_beta  = beta_power / total_power
        rel_theta = theta_power / total_power
        rel_delta = delta_power / total_power

        # Ratios
        alpha_beta_ratio = alpha_power / (beta_power + 1e-10)

        # 3. Individual Alpha Peak Frequency (IAPF)
        iapf = self._compute_iapf(freqs, psd, *BANDS["alpha"])

        # 4. Alertness Score (0 - 100%)
        # Standard neurometric formulation based on Beta vs (Alpha + Theta) power
        # High beta with suppressed alpha/theta indicates vigilance and active cognitive engagement
        raw_ratio = beta_power / (alpha_power + theta_power + 1e-10)
        # Scaled smoothly to 0-100% range
        alertness_score = float(np.clip((raw_ratio / 0.8) * 50.0, 0.0, 100.0))

        return {
            "mean_amplitude": round(mean_amp, 4),
            "variance": round(variance, 4),
            "std_dev": round(std_dev, 4),
            "rms": round(rms, 4),
            "peak_to_peak": round(ptp, 4),
            "delta_power": round(delta_power, 4),
            "theta_power": round(theta_power, 4),
            "alpha_power": round(alpha_power, 4),
            "beta_power": round(beta_power, 4),
            "total_power": round(total_power, 4),
            "relative_alpha": round(rel_alpha, 4),
            "relative_beta": round(rel_beta, 4),
            "relative_theta": round(rel_theta, 4),
            "relative_delta": round(rel_delta, 4),
            "alpha_beta_ratio": round(alpha_beta_ratio, 4),
            "iapf": round(iapf, 2),
            "alertness_score": round(alertness_score, 2)
        }

    def _integrate_band(self, freqs: np.ndarray, psd: np.ndarray, f_low: float, f_high: float) -> float:
        mask = (freqs >= f_low) & (freqs <= f_high)
        if np.sum(mask) == 0:
            return 0.0
        # Use trapezoid (NumPy 2.0+) with fallback to trapz
        trapz_func = getattr(np, 'trapezoid', getattr(np, 'trapz', None))
        return float(trapz_func(psd[mask], freqs[mask]))

    def _compute_iapf(self, freqs: np.ndarray, psd: np.ndarray, f_low: float, f_high: float) -> float:
        mask = (freqs >= f_low) & (freqs <= f_high)
        if np.sum(mask) == 0:
            return 10.0
        alpha_freqs = freqs[mask]
        alpha_psd = psd[mask]
        peak_idx = int(np.argmax(alpha_psd))
        return float(alpha_freqs[peak_idx])

    def _empty_features(self) -> Dict[str, float]:
        return {
            "mean_amplitude": 0.0, "variance": 0.0, "std_dev": 0.0, "rms": 0.0, "peak_to_peak": 0.0,
            "delta_power": 0.0, "theta_power": 0.0, "alpha_power": 0.0, "beta_power": 0.0,
            "total_power": 0.0, "relative_alpha": 0.0, "relative_beta": 0.0,
            "relative_theta": 0.0, "relative_delta": 0.0, "alpha_beta_ratio": 1.0,
            "iapf": 10.0, "alertness_score": 50.0
        }

feature_extractor = FeatureExtractor()
