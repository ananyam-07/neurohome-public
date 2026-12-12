"""
REST API Routes for NEUROHOME
Exposes endpoints for device scanning/connection, recording sessions, calibration,
ML training & evaluation, hardware control, dataset management, and settings.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import asyncio
import json
from pathlib import Path

from backend.config import (
    DEFAULT_HYSTERESIS, CONFIRM_WINDOWS,
    RAW_DATASETS_DIR, PROCESSED_DATASETS_DIR, MODELS_DIR,
    PUBLIC_DEMO, MAX_UPLOAD_BYTES
)
from backend.eeg.gelo_adapter import gelo_adapter
from backend.eeg.bluetooth_manager import bluetooth_manager
from backend.eeg.eeg_acquisition import eeg_acquisition
from backend.eeg.baseline_calibration import baseline_calibrator
from backend.control.threshold_detection import threshold_detector
from backend.control.bulb_controller import bulb_controller
from backend.control.hardware_communication import hardware_comm
from backend.data.dataset_manager import dataset_manager
from backend.data.data_logger import logger
from backend.ml.ml_training import ml_trainer
from backend.ml.ml_prediction import ml_predictor

router = APIRouter(prefix="/api")


class ConnectHeadsetRequest(BaseModel):
    mode: str = "demo"
    address: str = "DEMO"


class DemoProfileRequest(BaseModel):
    profile: str  # "auto_cycle", "relaxed", "alert"


class RecordingStartRequest(BaseModel):
    session_name: str
    condition: str
    participant_id: str = "P001"


class HardwareConnectRequest(BaseModel):
    platform: str = "Arduino"
    port: str = "COM3"
    baud: int = 9600


class BulbCommandRequest(BaseModel):
    state: str  # "ON", "OFF", "TOGGLE"


class ThresholdSettingsRequest(BaseModel):
    threshold: float
    hysteresis: Optional[float] = DEFAULT_HYSTERESIS
    confirm_windows: Optional[int] = CONFIRM_WINDOWS


class TrainRequest(BaseModel):
    csv_filename: str
    feature_cols: Optional[List[str]] = None
    algorithms: Optional[List[str]] = None


# --- Status Endpoint ---
@router.get("/status")
async def get_system_status():
    return {
        "headset": gelo_adapter.get_status(),
        "acquisition": {
            "is_acquiring": eeg_acquisition.is_acquiring,
            "signal_quality": round(eeg_acquisition.signal_quality, 1),
            "last_value": round(eeg_acquisition.last_sample_val, 2),
            "problem": (gelo_adapter.contact_problem or eeg_acquisition.signal_problem())
            if gelo_adapter.mode == "ble" and eeg_acquisition.is_acquiring else None
        },
        "bulb": bulb_controller.get_status(),
        "hardware": hardware_comm.get_status(),
        "threshold": {
            "threshold": threshold_detector.threshold,
            "hysteresis": threshold_detector.hysteresis,
            "confirm_windows": threshold_detector.confirm_windows,
            "current_state": threshold_detector._current_state
        },
        "ml": {
            "current_model": ml_predictor.current_model_name,
            "is_loaded": ml_predictor.is_loaded,
            "last_prediction": ml_predictor.last_prediction,
            "last_confidence": ml_predictor.last_confidence,
        },
        "recording": {
            "is_recording": dataset_manager.is_recording,
            "session": dataset_manager._current_session
        },
        "calibration": baseline_calibrator.get_status(),
    }


# --- Headset Endpoints ---
@router.get("/headset/scan")
async def scan_ble_headsets():
    devices = await bluetooth_manager.scan(timeout=4.5)
    diag = bluetooth_manager.check_windows_bt_diagnostics()
    return {
        "devices": devices,
        "conflict_warning": diag.get("conflict_warning"),
        "adapters": diag.get("adapters", []),
    }


@router.post("/headset/connect")
async def connect_headset(req: ConnectHeadsetRequest):
    if PUBLIC_DEMO and req.mode == "ble":
        raise HTTPException(
            status_code=400,
            detail="This is the online demo. A real headset works only in the app running on your own computer."
        )
    gelo_adapter.mode = req.mode
    success = await gelo_adapter.connect(req.address)
    if success:
        eeg_acquisition.configure(gelo_adapter._sample_rate)
        baseline_calibrator.use_source(live=req.mode == "ble")
        threshold_detector.apply_calibration(baseline_calibrator.results)
        threshold_detector.reset()
        eeg_acquisition.start()
        return {
            "status": "connected",
            "mode": req.mode,
            "device": gelo_adapter._device_name,
            "address": gelo_adapter._device_address,
        }
    raise HTTPException(
        status_code=400,
        detail=gelo_adapter.last_error or "Failed to connect to headset."
    )


@router.post("/headset/disconnect")
async def disconnect_headset():
    await gelo_adapter.disconnect()
    eeg_acquisition.stop()
    return {"status": "disconnected"}


@router.post("/headset/demo_profile")
async def set_demo_profile(req: DemoProfileRequest):
    try:
        prof = gelo_adapter.set_demo_profile(req.profile)
        return {"demo_profile": prof}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/eeg/start")
async def start_eeg():
    eeg_acquisition.start()
    return {"status": "acquisition_started"}


@router.post("/eeg/stop")
async def stop_eeg():
    eeg_acquisition.stop()
    return {"status": "acquisition_stopped"}


# --- Recording Endpoints ---
@router.post("/recording/start")
async def start_recording(req: RecordingStartRequest):
    try:
        session = dataset_manager.start_recording(req.session_name, req.condition, req.participant_id)
        return {"status": "recording_started", "session": session}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/recording/stop")
async def stop_recording():
    try:
        session = dataset_manager.stop_recording()
        return {"status": "recording_stopped", "session": session}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/recordings")
async def list_recordings():
    sessions = dataset_manager.list_sessions()
    return {"sessions": sessions}


@router.delete("/recordings/{session_id}")
async def delete_recording(session_id: str):
    success = dataset_manager.delete_session(session_id)
    return {"deleted": success, "session_id": session_id}


# --- Calibration Endpoints ---
@router.post("/calibration/start")
async def start_calibration(duration: float = 30.0):
    if not eeg_acquisition.is_acquiring:
        eeg_acquisition.start()
    baseline_calibrator.start_calibration(duration_per_step=duration)
    return {"status": "calibration_started", **baseline_calibrator.get_status()}


@router.post("/calibration/stop")
async def stop_calibration():
    baseline_calibrator.stop_calibration()
    return {"status": "calibration_stopped", **baseline_calibrator.get_status()}


@router.get("/calibration/results")
async def get_calibration_results():
    return baseline_calibrator.results


@router.post("/calibration/manual_threshold")
async def set_manual_threshold(threshold: float = Form(...)):
    baseline_calibrator.set_manual_threshold(threshold)
    threshold_detector.set_threshold(threshold)
    return {"threshold": threshold_detector.threshold}


# --- ML Endpoints ---
@router.post("/ml/train")
async def train_ml_models(req: TrainRequest):
    csv_path = PROCESSED_DATASETS_DIR / Path(req.csv_filename).name
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail=f"Dataset {req.csv_filename} not found.")

    try:
        results = ml_trainer.train_models(
            str(csv_path),
            feature_cols=req.feature_cols,
            algorithms=req.algorithms
        )
        ml_predictor.load_model(results["best_model"])
        return results
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Training failed: {str(e)}")


@router.get("/ml/models")
async def list_available_models():
    models = []
    for f in sorted(MODELS_DIR.glob("*_meta.json")):
        try:
            with open(f, "r", encoding="utf-8") as meta_f:
                models.append(json.load(meta_f))
        except Exception:
            pass
    return {"models": models, "active_model": ml_predictor.current_model_name}


@router.post("/ml/select")
async def select_active_model(model_name: str = Form(...)):
    success = ml_predictor.load_model(model_name)
    if success:
        return {"status": "model_loaded", "model_name": model_name}
    raise HTTPException(status_code=404, detail="Model could not be loaded.")


# --- Hardware & Appliance Endpoints ---
@router.get("/hardware/ports")
async def get_hardware_ports():
    from backend.control.hardware_communication import SERIAL_AVAILABLE
    ports = hardware_comm.get_available_ports()
    return {
        "ports": ports,
        "serial_available": SERIAL_AVAILABLE,
        "public_demo": PUBLIC_DEMO,
    }


@router.post("/hardware/connect")
async def connect_hardware(req: HardwareConnectRequest):
    if PUBLIC_DEMO:
        raise HTTPException(
            status_code=400,
            detail="This is the online demo. A controller board works only in the app running on your own computer."
        )
    # Runs in a thread: the board handshake takes a few seconds and must not freeze EEG
    success = await asyncio.to_thread(hardware_comm.connect, req.platform, req.port, req.baud)
    if not success:
        raise HTTPException(
            status_code=400,
            detail=hardware_comm.last_error or f"Failed to connect to {req.platform} on {req.port}."
        )
    # Start from the state the relay is really in
    bulb_controller.bulb_state = hardware_comm.reported_state == "ON"
    return {"connected": True, "status": hardware_comm.get_status()}


@router.post("/hardware/disconnect")
async def disconnect_hardware():
    await asyncio.to_thread(hardware_comm.release)
    return {"connected": False}


@router.post("/hardware/test")
async def test_hardware():
    res = await asyncio.to_thread(hardware_comm.test_connection)
    if not res["ok"]:
        raise HTTPException(status_code=400, detail=res["error"] or "Hardware test failed.")
    return res


@router.post("/hardware/bulb")
async def set_bulb_state(req: BulbCommandRequest):
    if not hardware_comm.is_connected and not PUBLIC_DEMO:
        raise HTTPException(
            status_code=409,
            detail="The controller board is not connected, so the bulb was not changed. Connect it on the Hardware page."
        )
    if req.state.upper() == "TOGGLE":
        new_state = not bulb_controller.bulb_state
    else:
        new_state = (req.state.upper() == "ON")
    bulb_controller.manual_set(new_state, hardware_comm)
    if PUBLIC_DEMO:
        return {**bulb_controller.get_status(), "hardware_confirmed": False}
    confirmed = await asyncio.to_thread(hardware_comm.wait_for_state, "ON" if new_state else "OFF")
    if not confirmed:
        raise HTTPException(
            status_code=502,
            detail=hardware_comm.last_error or "The board did not confirm the command. Check the USB cable."
        )
    return {**bulb_controller.get_status(), "hardware_confirmed": confirmed}


@router.post("/control/mode")
async def set_control_mode(mode: str = Form(...)):
    bulb_controller.set_mode(mode)
    return {"mode": bulb_controller.mode}


@router.post("/control/reset")
async def reset_bulb_controller():
    threshold_detector.reset()
    bulb_controller.reset()
    if hardware_comm.is_connected:
        hardware_comm.send_bulb_command("BULB_OFF")  # keep the real bulb in step with the reset
    return bulb_controller.get_status()


# --- Settings & Logs ---
@router.post("/settings/threshold")
async def update_threshold_settings(req: ThresholdSettingsRequest):
    threshold_detector.set_threshold(req.threshold)
    if req.hysteresis is not None:
        threshold_detector.set_hysteresis(req.hysteresis)
    if req.confirm_windows is not None:
        threshold_detector.set_confirm_windows(req.confirm_windows)
    return {
        "threshold": threshold_detector.threshold,
        "hysteresis": threshold_detector.hysteresis,
        "confirm_windows": threshold_detector.confirm_windows
    }


@router.get("/logs")
async def get_system_logs(limit: int = 150, level: str = "ALL"):
    logs = logger.get_logs(limit=limit, level_filter=level)
    return {"logs": logs}


# --- Datasets ---
@router.get("/datasets")
async def list_datasets():
    raw_files = [
        {"name": f.name, "size": f.stat().st_size}
        for f in sorted(RAW_DATASETS_DIR.glob("*.csv"))
    ]
    proc_files = [
        {"name": f.name, "size": f.stat().st_size}
        for f in sorted(PROCESSED_DATASETS_DIR.glob("*.csv"))
    ]
    return {"raw": raw_files, "processed": proc_files}


@router.post("/datasets/upload")
async def upload_dataset(file: UploadFile = File(...), dataset_type: str = Form("processed")):
    target_dir = PROCESSED_DATASETS_DIR if dataset_type == "processed" else RAW_DATASETS_DIR
    # Keep only the last part of the name, so an upload can never land outside the datasets folder
    filename = Path((file.filename or "").replace("\\", "/")).name
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files can be uploaded.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File is larger than {MAX_UPLOAD_BYTES // 1024 // 1024} MB.")
    dest_path = target_dir / filename
    dest_path.write_bytes(content)
    logger.log("INFO", f"Uploaded dataset: {filename}")
    return {"filename": filename, "size": dest_path.stat().st_size}


@router.get("/datasets/download/{dataset_type}/{filename}")
async def download_dataset(dataset_type: str, filename: str):
    base_dir = PROCESSED_DATASETS_DIR if dataset_type == "processed" else RAW_DATASETS_DIR
    file_path = (base_dir / filename).resolve()
    if not file_path.is_file() or file_path.parent != base_dir.resolve():
        raise HTTPException(status_code=404, detail="Dataset file not found.")
    return FileResponse(path=str(file_path), filename=filename, media_type="text/csv")


@router.delete("/datasets/{dataset_type}/{filename}")
async def delete_dataset(dataset_type: str, filename: str):
    base_dir = PROCESSED_DATASETS_DIR if dataset_type == "processed" else RAW_DATASETS_DIR
    file_path = (base_dir / filename).resolve()
    if not file_path.is_file() or file_path.parent != base_dir.resolve():
        raise HTTPException(status_code=404, detail="Dataset file not found.")
    file_path.unlink()
    logger.log("INFO", f"Deleted dataset ({dataset_type}): {filename}")
    return {"deleted": True, "filename": filename}
