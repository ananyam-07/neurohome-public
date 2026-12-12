"""
Generate sample raw and processed EEG datasets for initial testing, replay, and ML training.
Uses Python's standard csv module so it runs in any standard Python environment.
"""
import time
import csv
import math
import random
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "datasets" / "raw"
PROC_DIR = BASE_DIR / "datasets" / "processed"

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)

def generate_datasets():
    random.seed(42)
    fs = 256
    
    # 1. Generate Raw EEG for a 60-second session (half relaxed, half alert)
    total_secs = 60
    total_samples = total_secs * fs
    raw_file = RAW_DIR / "SESSION_20261124_Benchmark_Run_raw.csv"
    
    with open(raw_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp", "session_id", "participant_id", "channel",
            "eeg_amplitude", "signal_quality", "recording_condition"
        ])
        
        base_time = time.time() - total_secs
        for i in range(total_samples):
            ti = i / fs
            t_curr = base_time + ti
            if ti < 30.0:
                # RELAXED: strong alpha (10Hz)
                sig = 18.0 * math.sin(2 * math.pi * 10.0 * ti) + 4.0 * math.sin(2 * math.pi * 18.0 * ti) + random.gauss(0, 2.0)
                cond = "RELAXED"
            else:
                # ALERT: suppressed alpha, prominent beta (20Hz)
                sig = 5.0 * math.sin(2 * math.pi * 10.0 * ti) + 16.0 * math.sin(2 * math.pi * 20.0 * ti) + random.gauss(0, 2.0)
                cond = "ALERT"
                
            writer.writerow([
                f"{t_curr:.4f}",
                "SESSION_20261124_Benchmark_Run",
                "P001",
                "EEG",
                f"{sig:.4f}",
                "95.0",
                cond
            ])
            
    print(f"Generated raw dataset: {raw_file} ({total_samples} samples)")
    
    # 2. Generate Processed Features Dataset with 200 labeled epochs (100 ALERT, 100 RELAXED)
    proc_file = PROC_DIR / "training_features_dataset.csv"
    write_processed_dataset(proc_file, 200)
    print(f"Generated processed dataset: {proc_file} (200 rows)")


def write_processed_dataset(proc_file, n_epochs, session_id="SESSION_20261124_Training_Set", half_alert=True):
    """Write a processed features CSV with the same columns and label balance."""
    with open(proc_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp", "session_id", "participant_id",
            "mean_amplitude", "rms", "variance", "std_dev", "peak_to_peak",
            "alpha_power", "beta_power", "theta_power", "delta_power",
            "total_power", "relative_alpha", "relative_beta", "alpha_beta_ratio",
            "iapf", "alertness_score", "label"
        ])

        split = n_epochs // 2 if half_alert else n_epochs
        base_time = time.time() - 1000
        for i in range(n_epochs):
            is_alert = (i >= split)
            label = "ALERT" if is_alert else "RELAXED"

            if is_alert:
                alpha = max(0.5, random.gauss(4.5, 1.2))
                beta  = max(0.5, random.gauss(15.0, 2.5))
                theta = max(0.5, random.gauss(5.0, 1.0))
                delta = max(0.5, random.gauss(7.0, 1.5))
                score = min(98.0, max(65.0, random.gauss(78.0, 6.0)))
            else:
                alpha = max(0.5, random.gauss(18.0, 3.0))
                beta  = max(0.5, random.gauss(5.0, 1.5))
                theta = max(0.5, random.gauss(8.0, 1.5))
                delta = max(0.5, random.gauss(9.0, 2.0))
                score = min(60.0, max(10.0, random.gauss(38.0, 7.0)))

            total = alpha + beta + theta + delta
            mean_amp = random.gauss(0, 0.5)
            rms = random.gauss(12.0, 2.0)
            var = random.gauss(140.0, 20.0)
            std = random.gauss(11.8, 1.0)
            ptp = random.gauss(45.0, 5.0)
            iapf = random.gauss(10.2, 0.4)

            writer.writerow([
                f"{base_time + i * 2.0:.4f}",
                session_id,
                "P001",
                f"{mean_amp:.4f}",
                f"{rms:.4f}",
                f"{var:.4f}",
                f"{std:.4f}",
                f"{ptp:.4f}",
                f"{alpha:.4f}",
                f"{beta:.4f}",
                f"{theta:.4f}",
                f"{delta:.4f}",
                f"{total:.4f}",
                f"{alpha / total:.4f}",
                f"{beta / total:.4f}",
                f"{alpha / beta:.4f}",
                f"{iapf:.2f}",
                f"{score:.2f}",
                label
            ])

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--extended":
        n = int(sys.argv[2])
        random.seed(42)
        ext_file = PROC_DIR / f"training_features_dataset_extended_{n}.csv"
        write_processed_dataset(ext_file, n, "SESSION_20261212_Extended_Training_Set")
        print(f"Generated extended processed dataset: {ext_file} ({n} rows)")
    else:
        generate_datasets()
