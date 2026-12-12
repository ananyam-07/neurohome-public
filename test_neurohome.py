"""
Comprehensive Automated Test Suite for NEUROHOME
Tests NOT-gate toggle logic, threshold detector, feature extraction, and ML training.
"""
import sys
import time
import unittest
from unittest import mock
import numpy as np
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from backend.control.bulb_controller import BulbController
from backend.control.hardware_communication import HardwareCommunication
from backend.control.threshold_detection import ThresholdDetector
from backend.eeg.feature_extraction import FeatureExtractor
from backend.eeg.eeg_preprocessing import EEGPreprocessor

class DummyHardware:
    def __init__(self):
        self.last_cmd = None
    def send_bulb_command(self, cmd):
        self.last_cmd = cmd

class TestNeurohomeLogic(unittest.TestCase):
    def test_not_gate_bulb_toggle(self):
        """
        Verify NOT-gate-inspired edge-triggered bulb control:
        1. Starts OFF
        2. RELAXED -> ALERT toggles to ON
        3. Stays ALERT -> remains ON (NO continuous toggle)
        4. ALERT -> RELAXED -> remains ON (RELAXED never toggles)
        5. Next RELAXED -> ALERT toggles to OFF
        6. Next RELAXED -> ALERT toggles to ON
        """
        controller = BulbController()
        hw = DummyHardware()

        self.assertFalse(controller.bulb_state, "Bulb should start OFF")
        self.assertEqual(controller.previous_state, "RELAXED")

        # 1. First ALERT transition
        event1 = controller.update("ALERT", hw)
        self.assertIsNotNone(event1, "Edge transition should trigger event")
        self.assertTrue(controller.bulb_state, "Bulb should toggle to ON")
        self.assertEqual(hw.last_cmd, "BULB_ON")
        self.assertEqual(controller.alert_event_count, 1)

        # 2. Remains ALERT -> must NOT toggle
        event2 = controller.update("ALERT", hw)
        self.assertIsNone(event2, "Continuous ALERT must not toggle")
        self.assertTrue(controller.bulb_state, "Bulb should stay ON")

        # 3. Transitions to RELAXED -> must NOT toggle
        event3 = controller.update("RELAXED", hw)
        self.assertIsNone(event3, "RELAXED transition must never toggle")
        self.assertTrue(controller.bulb_state, "Bulb should still remain ON")

        # 4. Second ALERT transition -> toggles to OFF
        event4 = controller.update("ALERT", hw)
        self.assertIsNotNone(event4, "New ALERT transition must trigger toggle")
        self.assertFalse(controller.bulb_state, "Bulb should toggle to OFF")
        self.assertEqual(hw.last_cmd, "BULB_OFF")
        self.assertEqual(controller.alert_event_count, 2)

        # 5. Third ALERT transition -> toggles back to ON
        controller.update("RELAXED", hw)
        event5 = controller.update("ALERT", hw)
        self.assertIsNotNone(event5)
        self.assertTrue(controller.bulb_state, "Bulb should toggle to ON")
        self.assertEqual(controller.alert_event_count, 3)

    def test_threshold_detector_and_hysteresis(self):
        """
        Test hysteresis and consecutive window confirmation.
        """
        detector = ThresholdDetector(threshold=65.0, hysteresis=5.0, confirm_windows=2)

        # Initial state
        self.assertEqual(detector._current_state, "RELAXED")

        # Single window crossing threshold -> should not immediately switch (requires 2 windows)
        s1 = detector.update(75.0)
        self.assertEqual(s1, "RELAXED", "First window should not trigger switch")

        # Second consecutive window above threshold -> switches to ALERT
        s2 = detector.update(78.0)
        self.assertEqual(s2, "ALERT", "Second confirmed window triggers switch")

        # Score drops to 63.0 (above threshold - hysteresis = 60.0) -> must stay ALERT
        s3 = detector.update(63.0)
        self.assertEqual(s3, "ALERT", "Score within hysteresis margin must remain ALERT")

        # Score drops below 60.0 for two windows -> reverts to RELAXED
        detector.update(55.0)
        s5 = detector.update(52.0)
        self.assertEqual(s5, "RELAXED", "Reverts to RELAXED after 2 confirmed windows")

    def test_feature_extraction(self):
        """Test scientific EEG feature extraction."""
        fe = FeatureExtractor(fs=256)
        # Synthetic 1-second 10Hz sine wave (Alpha)
        t = np.linspace(0, 4.0, 4 * 256)
        epoch = 20.0 * np.sin(2 * np.pi * 10.0 * t)

        features = fe.extract(epoch)
        self.assertIn("alpha_power", features)
        self.assertIn("beta_power", features)
        self.assertIn("alertness_score", features)
        self.assertIn("iapf", features)
        # IAPF should be close to 10.0 Hz
        self.assertAlmostEqual(features["iapf"], 10.0, delta=1.0)
        # Alpha power should dominate
        self.assertGreater(features["alpha_power"], features["beta_power"])

    def test_artifact_detection(self):
        """Test peak-to-peak artifact detector."""
        prep = EEGPreprocessor(fs=256)
        clean = np.random.normal(0, 10.0, 256)
        artifact = np.random.normal(0, 10.0, 256)
        artifact[50] = 200.0  # Spike

        self.assertFalse(prep.detect_artifacts(clean, threshold_uv=150.0))
        self.assertTrue(prep.detect_artifacts(artifact, threshold_uv=150.0))

class TestLiveHeadset(unittest.TestCase):
    """Uses generated packets in the headset's real format: Volts, 250 Hz, ~0.32 V DC offset."""

    def _score(self, alpha_uv, beta_uv):
        from backend.eeg.gelo_adapter import GeloAdapter
        from backend.eeg.eeg_acquisition import eeg_acquisition as acq
        from backend.eeg.feature_extraction import feature_extractor
        adapter = GeloAdapter("ble")
        acq.configure(250)
        t = np.arange(250 * 8) / 250
        volts = 0.32 + 1e-6 * (alpha_uv * np.sin(2 * np.pi * 10 * t) + beta_uv * np.sin(2 * np.pi * 20 * t))
        for i in range(0, len(volts), 10):
            adapter._on_neuro_signal(None, [mock.Mock(spec=["Ch1"], Ch1=v) for v in volts[i:i + 10]])
            acq.push_sample_block(adapter.get_sample_block(10))
        problem, features = acq.signal_problem(), feature_extractor.extract(acq.get_window())
        acq.configure(256)
        return problem, features

    def test_volts_become_microvolts_despite_dc_offset(self):
        problem, relaxed = self._score(20, 4)
        self.assertIsNone(problem)
        self.assertAlmostEqual(relaxed["rms"], np.sqrt((20**2 + 4**2) / 2), delta=2)
        self.assertAlmostEqual(relaxed["iapf"], 10.0, delta=0.5)
        _, alert = self._score(4, 20)
        self.assertGreater(alert["alertness_score"], relaxed["alertness_score"] + 20)

    def test_bad_signal_is_reported(self):
        self.assertIn("flat", self._score(0, 0)[0])
        self.assertIn("noise", self._score(500, 0)[0])


class FakeBoard:
    """Serial port stand-in. Ignores input while booting, like a real board after reset."""
    BOOT_S = 1.6

    def __init__(self, neurohome=True):
        self.neurohome = neurohome
        self.relay = False
        self.out = b""
        self.booted = False
        self.start = time.monotonic()

    def _tick(self):
        if not self.booted and time.monotonic() - self.start >= self.BOOT_S:
            self.booted = True
            self.out += b"NEUROHOME:ESP32_READY\r\n" if self.neurohome else b"Distance: 0\r\n"

    @property
    def in_waiting(self):
        self._tick()
        return len(self.out)

    def read(self, n):
        data, self.out = self.out[:n], self.out[n:]
        return data

    def write(self, data):
        self._tick()
        if not self.booted or not self.neurohome:
            return
        cmd = data.decode().strip()
        if cmd in ("BULB_ON", "BULB_OFF"):
            self.relay = cmd == "BULB_ON"
        self.out += b"OK:ON\r\n" if self.relay else b"OK:OFF\r\n"

    def close(self):
        pass


class TestHardwareCommunication(unittest.TestCase):
    def _connect(self, board):
        hw = HardwareCommunication()
        with mock.patch("backend.control.hardware_communication.serial.Serial", return_value=board):
            return hw, hw.connect("ESP32", "COM99")

    def test_commands_reach_relay_and_are_confirmed(self):
        board = FakeBoard()
        hw, ok = self._connect(board)
        self.assertTrue(ok, hw.last_error)
        controller = BulbController()
        for state, relay in (("ALERT", True), ("ALERT", True), ("RELAXED", True),
                             ("ALERT", False), ("RELAXED", False), ("ALERT", True)):
            controller.update(state, hw)
            self.assertTrue(hw.wait_for_state("ON" if relay else "OFF"))
            self.assertEqual(board.relay, relay)

    def test_screen_state_follows_board(self):
        board = FakeBoard()
        hw, ok = self._connect(board)
        self.assertTrue(ok, hw.last_error)
        controller = BulbController()
        controller.manual_set(True, hw)
        self.assertTrue(hw.wait_for_state("ON"))
        # Board resets by itself: relay drops out and the heartbeat says OFF
        board.relay = False
        board.out += b"HEARTBEAT:OFF\r\n"
        hw.read_response()
        self.assertTrue(controller.sync_with_hardware(hw, True))
        self.assertFalse(controller.bulb_state)
        # Disconnecting while ON switches the real relay OFF as well
        controller.manual_set(True, hw)
        self.assertTrue(hw.wait_for_state("ON"))
        hw.release()
        self.assertFalse(board.relay)
        self.assertFalse(controller.sync_with_hardware(hw, True))
        self.assertFalse(controller.bulb_state)

    def test_wrong_firmware_is_rejected(self):
        hw, ok = self._connect(FakeBoard(neurohome=False))
        self.assertFalse(ok)
        self.assertFalse(hw.is_connected)
        self.assertIn("different program", hw.last_error)

    def test_unplugged_board_disconnects(self):
        hw, ok = self._connect(FakeBoard())
        self.assertTrue(ok, hw.last_error)
        hw._serial_conn = mock.Mock(write=mock.Mock(side_effect=OSError("gone")))
        self.assertFalse(hw.send_bulb_command("BULB_ON"))
        self.assertFalse(hw.is_connected)


if __name__ == "__main__":
    unittest.main()
