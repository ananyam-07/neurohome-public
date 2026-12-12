"""
Dataset Manager Module for NEUROHOME
Handles recording sessions, saving raw and processed CSVs, and managing dataset exports.
"""
import os
import re
import csv
import json
import time
import shutil
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from backend.config import RAW_DATASETS_DIR, PROCESSED_DATASETS_DIR
from backend.data.data_logger import logger

RAW_HEADERS = [
    "timestamp", "session_id", "participant_id", "channel",
    "eeg_amplitude", "signal_quality", "recording_condition"
]

PROCESSED_HEADERS = [
    "timestamp", "session_id", "participant_id",
    "mean_amplitude", "rms", "variance", "std_dev", "peak_to_peak",
    "alpha_power", "beta_power", "theta_power", "delta_power",
    "total_power", "relative_alpha", "relative_beta", "alpha_beta_ratio",
    "iapf", "alertness_score", "label"
]

class DatasetManager:
    def __init__(self):
        self._lock = threading.Lock()
        self._current_session: Optional[Dict[str, Any]] = None
        self._raw_file = None
        self._raw_writer = None
        self._proc_file = None
        self._proc_writer = None
        self.is_recording = False

    def start_recording(self, session_name: str, condition: str, participant_id: str = "P001") -> Dict[str, Any]:
        with self._lock:
            if self.is_recording:
                raise RuntimeError("Recording session already in progress.")

            ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            session_id = f"SESSION_{ts}_{re.sub(r'[^A-Za-z0-9_-]', '_', session_name)[:60]}"

            raw_path = RAW_DATASETS_DIR / f"{session_id}_raw.csv"
            proc_path = PROCESSED_DATASETS_DIR / f"{session_id}_processed.csv"

            # Open files
            self._raw_file = open(raw_path, "w", newline="", encoding="utf-8")
            self._raw_writer = csv.writer(self._raw_file)
            self._raw_writer.writerow(RAW_HEADERS)

            self._proc_file = open(proc_path, "w", newline="", encoding="utf-8")
            self._proc_writer = csv.writer(self._proc_file)
            self._proc_writer.writerow(PROCESSED_HEADERS)

            self._current_session = {
                "session_id": session_id,
                "session_name": session_name,
                "condition": condition,
                "participant_id": participant_id,
                "start_time": time.time(),
                "start_iso": datetime.utcnow().isoformat() + "Z",
                "raw_file": str(raw_path),
                "processed_file": str(proc_path),
                "raw_samples_count": 0,
                "processed_samples_count": 0,
                "duration_seconds": 0.0
            }
            self.is_recording = True
            logger.log("INFO", f"Recording started: {session_id} [{condition}]")
            return dict(self._current_session)

    def write_raw_sample(self, amplitude: float, quality: float, channel: str = "EEG"):
        if not self.is_recording or self._raw_writer is None:
            return
        with self._lock:
            ts = time.time()
            self._raw_writer.writerow([
                f"{ts:.4f}",
                self._current_session["session_id"],
                self._current_session["participant_id"],
                channel,
                f"{amplitude:.4f}",
                f"{quality:.1f}",
                self._current_session["condition"]
            ])
            self._current_session["raw_samples_count"] += 1

    def write_processed_sample(self, features: Dict[str, float], label: str):
        if not self.is_recording or self._proc_writer is None:
            return
        with self._lock:
            ts = time.time()
            row = [
                f"{ts:.4f}",
                self._current_session["session_id"],
                self._current_session["participant_id"],
                f"{features.get('mean_amplitude', 0.0):.4f}",
                f"{features.get('rms', 0.0):.4f}",
                f"{features.get('variance', 0.0):.4f}",
                f"{features.get('std_dev', 0.0):.4f}",
                f"{features.get('peak_to_peak', 0.0):.4f}",
                f"{features.get('alpha_power', 0.0):.4f}",
                f"{features.get('beta_power', 0.0):.4f}",
                f"{features.get('theta_power', 0.0):.4f}",
                f"{features.get('delta_power', 0.0):.4f}",
                f"{features.get('total_power', 0.0):.4f}",
                f"{features.get('relative_alpha', 0.0):.4f}",
                f"{features.get('relative_beta', 0.0):.4f}",
                f"{features.get('alpha_beta_ratio', 0.0):.4f}",
                f"{features.get('iapf', 10.0):.2f}",
                f"{features.get('alertness_score', 50.0):.2f}",
                label
            ]
            self._proc_writer.writerow(row)
            self._current_session["processed_samples_count"] += 1

    def stop_recording(self) -> Dict[str, Any]:
        with self._lock:
            if not self.is_recording:
                raise RuntimeError("No recording is currently active.")

            session = self._current_session
            session["end_time"] = time.time()
            session["end_iso"] = datetime.utcnow().isoformat() + "Z"
            session["duration_seconds"] = round(session["end_time"] - session["start_time"], 2)

            if self._raw_file:
                self._raw_file.flush()
                self._raw_file.close()
            if self._proc_file:
                self._proc_file.flush()
                self._proc_file.close()

            # Save metadata json
            meta_path = RAW_DATASETS_DIR / f"{session['session_id']}_meta.json"
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(session, f, indent=2)

            self.is_recording = False
            self._raw_file = None
            self._raw_writer = None
            self._proc_file = None
            self._proc_writer = None
            self._current_session = None

            logger.log("INFO", f"Recording stopped: {session['session_id']} (duration {session['duration_seconds']}s)")
            return session

    def list_sessions(self) -> List[Dict[str, Any]]:
        sessions = []
        for meta_file in RAW_DATASETS_DIR.glob("*_meta.json"):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                    sessions.append(meta)
            except Exception:
                pass
        sessions.sort(key=lambda s: s.get("start_time", 0), reverse=True)
        return sessions

    def delete_session(self, session_id: str) -> bool:
        deleted = False
        session_id = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)
        for p in [
            RAW_DATASETS_DIR / f"{session_id}_raw.csv",
            RAW_DATASETS_DIR / f"{session_id}_meta.json",
            PROCESSED_DATASETS_DIR / f"{session_id}_processed.csv"
        ]:
            if p.exists():
                p.unlink()
                deleted = True
        if deleted:
            logger.log("INFO", f"Deleted session: {session_id}")
        return deleted

    def import_csv(self, file_path: str, dataset_type: str = "processed") -> Dict[str, Any]:
        target_dir = PROCESSED_DATASETS_DIR if dataset_type == "processed" else RAW_DATASETS_DIR
        dest = target_dir / Path(file_path).name
        shutil.copyfile(file_path, dest)
        logger.log("INFO", f"Imported CSV dataset to {dest.name}")
        return {"filename": dest.name, "path": str(dest), "size_bytes": dest.stat().st_size}

dataset_manager = DatasetManager()
