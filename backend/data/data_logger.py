"""
Data Logger Module for NEUROHOME
Maintains thread-safe in-memory and persistent logs with export functionality.
"""
import threading
import json
from datetime import datetime
from typing import List, Dict, Any
from backend.config import LOG_FILE

class DataLogger:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DataLogger, cls).__new__(cls)
                cls._instance._init()
            return cls._instance

    def _init(self):
        self._logs: List[Dict[str, Any]] = []
        self._log_lock = threading.Lock()
        self.log("INFO", "System logger initialized.")

    def log(self, level: str, message: str) -> Dict[str, Any]:
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level.upper(),
            "message": message
        }
        with self._log_lock:
            self._logs.append(entry)
            if len(self._logs) > 2000:
                self._logs = self._logs[-2000:]

        # Append to persistent log file
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"[{entry['timestamp']}] [{entry['level']}] {entry['message']}\n")
        except Exception:
            pass

        return entry

    def get_logs(self, limit: int = 200, level_filter: str = "ALL") -> List[Dict[str, Any]]:
        with self._log_lock:
            if level_filter == "ALL":
                filtered = self._logs
            else:
                filtered = [l for l in self._logs if l["level"] == level_filter.upper()]
            return filtered[-limit:]

    def export_logs(self, export_path: str = None) -> str:
        with self._log_lock:
            logs_copy = list(self._logs)
        
        path = export_path or str(LOG_FILE)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(logs_copy, f, indent=2)
        return path

logger = DataLogger()
