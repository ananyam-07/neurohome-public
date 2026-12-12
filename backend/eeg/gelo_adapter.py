"""
Gelo BCI Dry Electrode Headset Adapter
Handles connection, data acquisition, and streaming for the Gelo / Neiry BCI headset.

PROTOCOL & HARDWARE SUPPORT:
- Gelo headsets (including Headphone / LEHeadPhones2, Headband / LEHeadband, BrainBit)
  use the Neiry / Capsule BLE GATT service:
    Service UUID: 7e400001-b534-f393-68a9-e50e24dcca96
    Status Char:  7e400002-b534-f393-68a9-e50e24dcca96
    Command Char: 7e400003-b534-f393-68a9-e50e24dcca96
    Data Char:    7e400004-b534-f393-68a9-e50e24dcca96
- Supported Modes:
  1. 'demo': Synthetic EEG stream (alpha, beta, theta + noise) at 256Hz for testing.
  2. 'ble':  Real hardware connection via pyneurosdk2 (Headphones2 / Headband / BrainBit).
  3. 'csv':  Offline replay of recorded EEG CSV files.
"""
import csv
import asyncio
import threading
import time
from collections import deque
import numpy as np
from typing import Optional, Dict, Any
from backend.config import SAMPLE_RATE
from backend.eeg.bluetooth_manager import bluetooth_manager, NEUROSDK_AVAILABLE
from backend.data.data_logger import logger

if NEUROSDK_AVAILABLE:
    from neurosdk.cmn_types import SensorCommand, SensorFamily, SensorState

# Discovered Neiry / Gelo GATT UUIDs
GELO_EEG_SERVICE_UUID = "7e400001-b534-f393-68a9-e50e24dcca96"
GELO_EEG_STATUS_UUID  = "7e400002-b534-f393-68a9-e50e24dcca96"
GELO_EEG_CMD_UUID     = "7e400003-b534-f393-68a9-e50e24dcca96"
GELO_EEG_CHAR_UUID    = "7e400004-b534-f393-68a9-e50e24dcca96"


class GeloAdapter:
    def __init__(self, mode: str = "demo"):
        self.mode = mode  # "demo", "ble", "csv"
        self.is_streaming = False
        self._phase = 0.0
        self._csv_data: Optional[np.ndarray] = None
        self._csv_index = 0
        self._connected = False
        self._device_name = "Gelo-BCI"
        self._device_address = "DEMO-001"
        self._dongle_detected = True
        self._last_sample_val = 0.0
        self._sample_rate = SAMPLE_RATE

        # Real hardware (pyneurosdk2) state
        self._neuro_sensor = None
        self._sample_queue: deque = deque(maxlen=SAMPLE_RATE * 30)
        self._queue_lock = threading.Lock()
        self.last_error: Optional[str] = None
        self._battery: Optional[int] = None
        self._channel = "Ch1"
        self.contacts_kohm: Dict[str, Optional[int]] = {}
        self.contact_problem: Optional[str] = None
        self.demo_profile: str = "auto_cycle"  # "auto_cycle", "relaxed", "alert"

    @property
    def is_connected(self) -> bool:
        if self.mode == "demo":
            return self._connected
        elif self.mode == "ble":
            return self._connected and self._neuro_sensor is not None
        elif self.mode == "csv":
            return self._csv_data is not None and self._connected
        return False

    def get_status(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "connected": self.is_connected,
            "streaming": self.is_streaming,
            "device_name": self._device_name,
            "device_address": self._device_address,
            "dongle_detected": self._dongle_detected,
            "sample_rate": self._sample_rate,
            "battery": self._battery,
            "contacts_kohm": self.contacts_kohm if self.mode == "ble" else {},
            "last_error": self.last_error,
            "demo_profile": self.demo_profile,
        }

    def set_demo_profile(self, profile: str) -> str:
        allowed = {"auto_cycle", "relaxed", "alert"}
        prof = profile.lower().strip()
        if prof not in allowed:
            raise ValueError(f"Unsupported demo profile: {profile}")
        self.demo_profile = prof
        logger.log("INFO", f"Synthetic demo EEG profile set to: {prof}")
        return self.demo_profile

    def _create_sensor(self, scanner, sensor_info):
        """Open the headset, repairing the Windows pairing once and retrying brief radio failures."""
        repaired = False
        for attempt in range(4):
            try:
                return scanner.create_sensor(sensor_info)
            except Exception as e:
                logger.log("WARNING", f"Headset open attempt {attempt + 1} failed: {e}")
                if attempt == 3:
                    raise
                if "pairing failed" in str(e).lower():
                    if repaired or not bluetooth_manager.repair_pairing(sensor_info.Address):
                        raise
                    repaired = True
                time.sleep(1.5)

    def _select_channel(self, sensor):
        """Measure electrode contact for a few seconds and use the best-connected channel."""
        packets = []
        sensor.resistDataReceived = lambda _s, data: packets.extend(data)
        sensor.exec_command(SensorCommand.StartResist)
        time.sleep(5.0)
        sensor.exec_command(SensorCommand.StopResist)
        sensor.resistDataReceived = None
        self.contacts_kohm = {}
        for ch in ("Ch1", "Ch2", "Ch3", "Ch4"):
            # The first readings are still settling; "inf" means the electrode is not touching skin
            ohms = float(np.median([getattr(p, ch) for p in packets[len(packets) // 2:]])) if packets else np.inf
            self.contacts_kohm[ch] = round(ohms / 1000.0) if np.isfinite(ohms) else None
        touching = {ch: k for ch, k in self.contacts_kohm.items() if k is not None}
        logger.log("INFO", f"Electrode contact (kOhm, None = not touching): {self.contacts_kohm}")
        if touching:
            self._channel = min(touching, key=touching.get)
            self.contact_problem = None
        else:
            self._channel = "Ch1"
            self.contact_problem = (
                "No electrode is touching your skin. Adjust the headset, then disconnect and connect it again."
            )

    def _connect_neurosdk_sync(self, address: str) -> bool:
        scanner = bluetooth_manager.get_neurosdk_scanner()
        sensor_info = bluetooth_manager.get_neurosdk_sensor_info(address) if scanner else None

        if sensor_info is None:
            # Auto-scan once if user clicked Connect before scanning
            bluetooth_manager._scan_neurosdk_sync(timeout=4.5)
            scanner = bluetooth_manager.get_neurosdk_scanner()
            sensor_info = bluetooth_manager.get_neurosdk_sensor_info(address)
            if sensor_info is None and bluetooth_manager._neuro_sensors:
                # Pick first discovered Gelo sensor if address was generic/empty
                sensor_info = next(iter(bluetooth_manager._neuro_sensors.values()))

        if sensor_info is None or scanner is None:
            raise RuntimeError(
                f"Headset '{address}' not found in BLE scan. Make sure the headset is powered ON, "
                "charged, and within Bluetooth range."
            )

        sensor = self._create_sensor(scanner, sensor_info)
        self._neuro_sensor = sensor
        self._device_name = f"{sensor.name} ({str(sensor.sens_family).replace('SensorFamily.', '')})"
        self._device_address = sensor.address

        try:
            self._battery = int(sensor.batt_power)
        except Exception:
            self._battery = None

        try:
            # e.g. SensorSamplingFrequency.FrequencyHz250 -> 250
            self._sample_rate = int(sensor.sampling_frequency.name.replace("FrequencyHz", ""))
        except Exception:
            self._sample_rate = 250

        self.contact_problem = None
        self.contacts_kohm = {}
        if sensor.sens_family == SensorFamily.LEHeadPhones2:
            self._select_channel(sensor)
            self._device_name += f" - {self._channel}"

        sensor.signalDataReceived = self._on_neuro_signal
        sensor.batteryChanged = self._on_neuro_battery
        sensor.sensorStateChanged = self._on_neuro_state
        sensor.exec_command(SensorCommand.StartSignal)
        self.is_streaming = True
        return True

    def _on_neuro_battery(self, sensor, battery: int):
        self._battery = int(battery)

    def _on_neuro_state(self, sensor, state):
        if NEUROSDK_AVAILABLE and state == SensorState.StateOutOfRange:
            self._connected = False
            self.is_streaming = False
            self.last_error = "Headset went out of range or disconnected."
            logger.log("WARNING", self.last_error)

    def _on_neuro_signal(self, sensor, data: list):
        """Convert incoming pyneurosdk2 packet list into µV float32 samples."""
        if not data:
            return
        extracted = []
        for pkt in data:
            # Headphones2: Ch1..Ch4 | Headband/BrainBit: O1,O2,T3,T4 | BrainBit2/NeuroEEG: Samples
            if hasattr(pkt, "Ch1"):
                val = float(getattr(pkt, self._channel))
            elif hasattr(pkt, "O1"):
                val = float(pkt.O1)
            elif hasattr(pkt, "Samples") and pkt.Samples:
                val = float(pkt.Samples[0])
            else:
                continue

            # NeuroSDK always delivers Volts. Dry electrodes add a DC offset of up to +/-0.4 V,
            # so the size of a value says nothing about its unit.
            extracted.append(val * 1e6)

        if extracted:
            with self._queue_lock:
                self._sample_queue.extend(extracted)
            self._last_sample_val = extracted[-1]

    async def connect(self, address: str = "DEMO") -> bool:
        self.last_error = None

        if self.mode == "demo":
            await self.disconnect()
            self.mode = "demo"
            self._connected = True
            self.is_streaming = True
            self._sample_rate = SAMPLE_RATE
            self._device_name = "Gelo BCI Dry Electrode (Demo)"
            self._device_address = address
            logger.log("INFO", "Gelo Adapter connected in DEMO mode.")
            return True

        elif self.mode == "ble":
            await self.disconnect()
            self.mode = "ble"
            if not NEUROSDK_AVAILABLE:
                self.last_error = "pyneurosdk2 is not installed on the backend."
                logger.log("ERROR", self.last_error)
                return False

            if not address or address == "DEMO":
                self.last_error = "Please click 'Scan BLE Devices' and select your headset first."
                logger.log("WARNING", self.last_error)
                return False

            try:
                await asyncio.to_thread(self._connect_neurosdk_sync, address)
                self._connected = True
                logger.log("INFO", f"Connected to real headset: {self._device_name} [{self._device_address}]")
                return True
            except Exception as e:
                err_str = str(e)
                diag = bluetooth_manager.check_windows_bt_diagnostics()
                if "pairing failed" in err_str.lower():
                    self.last_error = (
                        f"{err_str} — Windows has a broken pairing entry for this headset. In Windows Settings > "
                        "Bluetooth & devices > Devices, remove 'Headphones', turn Bluetooth off and on, restart "
                        "the headset, then scan and connect here again."
                    )
                elif "Can not read Serial number" in err_str or "Unreachable" in err_str:
                    hint = diag.get("conflict_warning") or (
                        "Windows could not complete the BLE GATT handshake (device unreachable / stale pairing). "
                        "In Windows Settings > Bluetooth & devices, remove 'Headphones' / 'Headphone', turn the "
                        "headset OFF and back ON, re-pair it (or disable the built-in MediaTek Bluetooth adapter "
                        "so your ASUS USB-BT500 dongle takes over), then scan and connect again."
                    )
                    self.last_error = f"{err_str} — {hint}"
                else:
                    self.last_error = err_str
                logger.log("ERROR", f"Headset BLE connect failed: {self.last_error}")
                self._connected = False
                self._neuro_sensor = None
                return False

        elif self.mode == "csv":
            self._sample_rate = SAMPLE_RATE
            self._connected = self._csv_data is not None
            self.is_streaming = self._connected
            logger.log("INFO", "Gelo Adapter connected in CSV playback mode.")
            return self._connected

        return False

    async def disconnect(self):
        if self._neuro_sensor is not None:
            sensor = self._neuro_sensor
            self._neuro_sensor = None
            def _stop_and_close():
                try:
                    sensor.exec_command(SensorCommand.StopSignal)
                except Exception:
                    pass
                try:
                    sensor.disconnect()
                except Exception:
                    pass
            await asyncio.to_thread(_stop_and_close)

        if self.mode == "ble":
            await bluetooth_manager.disconnect()

        with self._queue_lock:
            self._sample_queue.clear()
        self._connected = False
        self.is_streaming = False
        logger.log("INFO", "Gelo Adapter disconnected.")

    def load_csv(self, file_path: str) -> bool:
        try:
            amplitudes = []
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                if not headers:
                    return False

                col_idx = -1
                for target in ["eeg_amplitude", "amplitude", "EEG", "raw_uv", "value"]:
                    if target in headers:
                        col_idx = headers.index(target)
                        break
                if col_idx == -1:
                    col_idx = 4 if len(headers) > 4 else 0

                for row in reader:
                    if len(row) > col_idx:
                        try:
                            amplitudes.append(float(row[col_idx]))
                        except ValueError:
                            pass

            if len(amplitudes) == 0:
                return False

            self._csv_data = np.array(amplitudes, dtype=np.float32)
            self._csv_index = 0
            self._connected = True
            self.mode = "csv"
            logger.log("INFO", f"Loaded CSV for Gelo playback: {len(self._csv_data)} samples.")
            return True
        except Exception as e:
            logger.log("ERROR", f"Failed to load CSV for Gelo playback: {e}")
            return False

    def get_sample_block(self, num_samples: int = 10) -> np.ndarray:
        """
        Produce a block of samples (~39ms at 256Hz).
        Returns np.ndarray of float32 samples (empty array in BLE mode if waiting for packets).
        """
        if self.mode == "demo":
            t = np.arange(num_samples) / SAMPLE_RATE + self._phase
            self._phase += num_samples / SAMPLE_RATE

            if self.demo_profile == "alert":
                is_alert_phase = True
            elif self.demo_profile == "relaxed":
                is_alert_phase = False
            else:
                # Auto-cycle every 16 seconds: 8s RELAXED -> 8s ALERT
                is_alert_phase = (self._phase % 16.0) >= 8.0

            if is_alert_phase:
                # High Beta (20Hz), suppressed Alpha (10Hz) -> Alertness ~85-95%
                alpha = 4.0 * np.sin(2 * np.pi * 10.2 * t)
                beta  = 18.0 * np.sin(2 * np.pi * 20.0 * t)
                theta = 3.0 * np.sin(2 * np.pi * 6.0 * t)
            else:
                # Dominant Alpha (10Hz), low Beta -> Alertness ~5-15%
                alpha = 20.0 * np.sin(2 * np.pi * 10.2 * t)
                beta  = 4.0 * np.sin(2 * np.pi * 18.5 * t)
                theta = 8.0 * np.sin(2 * np.pi * 6.0 * t)

            noise = np.random.normal(0, 2.0, num_samples)
            samples = alpha + beta + theta + noise
            return samples.astype(np.float32)

        elif self.mode == "csv":
            if self._csv_data is None or len(self._csv_data) == 0:
                return np.zeros(num_samples, dtype=np.float32)

            end_idx = self._csv_index + num_samples
            if end_idx <= len(self._csv_data):
                block = self._csv_data[self._csv_index:end_idx]
                self._csv_index = end_idx
            else:
                part1 = self._csv_data[self._csv_index:]
                wrap_len = num_samples - len(part1)
                part2 = self._csv_data[:wrap_len]
                block = np.concatenate([part1, part2])
                self._csv_index = wrap_len
            return block.astype(np.float32)

        elif self.mode == "ble":
            with self._queue_lock:
                if not self._sample_queue:
                    return np.array([], dtype=np.float32)
                take = min(len(self._sample_queue), max(num_samples, 20))
                out = [self._sample_queue.popleft() for _ in range(take)]
            return np.array(out, dtype=np.float32)

        return np.zeros(num_samples, dtype=np.float32)


gelo_adapter = GeloAdapter(mode="demo")
