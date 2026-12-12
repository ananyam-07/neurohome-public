"""
NEUROHOME Configuration Module
"""
import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "backend" / "models" / "saved"
DATASETS_DIR = BASE_DIR / "datasets"
RAW_DATASETS_DIR = DATASETS_DIR / "raw"
PROCESSED_DATASETS_DIR = DATASETS_DIR / "processed"
LOG_FILE = BASE_DIR / "neurohome.log"

MODELS_DIR.mkdir(parents=True, exist_ok=True)
RAW_DATASETS_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATASETS_DIR.mkdir(parents=True, exist_ok=True)

# EEG Specifications
SAMPLE_RATE = 256  # Hz
CHANNELS = ["EEG"]
WINDOW_SECS = 4.0
OVERLAP = 0.5  # 50% overlap
ARTIFACT_THRESHOLD_UV = 150.0  # Peak-to-peak threshold for artifact detection

# Frequency Bands (Hz)
BANDS = {
    "delta": (0.5, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 13.0),
    "beta": (13.0, 30.0)
}

# Control & Threshold Defaults
DEFAULT_THRESHOLD = 65.0  # Alertness score percentage (0-100)
DEFAULT_HYSTERESIS = 5.0
CONFIRM_WINDOWS = 2       # Consecutive windows required for state change confirmation

# Hardware Defaults
DEFAULT_BAUD_RATE = 9600
DEFAULT_HARDWARE_PORT = "COM3"
SUPPORTED_PLATFORMS = ["Arduino", "ESP32", "RaspberryPi"]

# Server Settings
HOST = os.getenv("BACKEND_HOST", "0.0.0.0")
PORT = int(os.getenv("BACKEND_PORT", 8000))
# Hosted website without headset or controller board: synthetic EEG and an on-screen bulb only
PUBLIC_DEMO = os.getenv("PUBLIC_DEMO", "0") == "1"
MAX_UPLOAD_BYTES = (10 if PUBLIC_DEMO else 500) * 1024 * 1024
MAX_PUBLIC_RECORDING_SECS = 300

# Comma-separated list of website addresses allowed to call this API
CORS_ORIGINS = [
    o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
] or [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
