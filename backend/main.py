"""
NEUROHOME Main FastAPI Application & Background Streaming Worker
Coordinates real-time EEG ingestion, filtering, feature calculation, ML prediction,
threshold state detection, NOT-gate bulb toggling, WebSocket broadcasting,
and production static frontend hosting.
"""
import asyncio
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import BASE_DIR, CORS_ORIGINS, HOST, PORT, PUBLIC_DEMO, MAX_PUBLIC_RECORDING_SECS
from backend.api.routes import router as api_router
from backend.api.websocket_manager import ws_manager
from backend.eeg.gelo_adapter import gelo_adapter
from backend.eeg.eeg_acquisition import eeg_acquisition
from backend.eeg.feature_extraction import feature_extractor
from backend.eeg.baseline_calibration import baseline_calibrator
from backend.control.threshold_detection import threshold_detector
from backend.control.bulb_controller import bulb_controller
from backend.control.hardware_communication import hardware_comm
from backend.data.dataset_manager import dataset_manager
from backend.data.data_logger import logger
from backend.ml.ml_prediction import ml_predictor

_worker_task = None


async def eeg_processing_worker():
    """
    Continuous real-time loop running at ~25Hz (every 40ms).
    """
    logger.log("INFO", "Real-time EEG processing background worker started.")
    feature_calc_counter = 0
    hw_was_connected = False

    while True:
        try:
            loop_start = time.time()

            # Always poll serial responses if hardware is connected
            if hardware_comm.is_connected:
                hardware_comm.read_response()
            hw_was_connected = bulb_controller.sync_with_hardware(hardware_comm, hw_was_connected)

            if PUBLIC_DEMO and dataset_manager.is_recording:
                if time.time() - dataset_manager._current_session["start_time"] > MAX_PUBLIC_RECORDING_SECS:
                    dataset_manager.stop_recording()

            if eeg_acquisition.is_acquiring:
                num_samples = 10
                raw_block = gelo_adapter.get_sample_block(num_samples)

                if len(raw_block) > 0:
                    filtered_block = eeg_acquisition.push_sample_block(raw_block)

                    if dataset_manager.is_recording:
                        for s in filtered_block:
                            dataset_manager.write_raw_sample(float(s), eeg_acquisition.signal_quality)

                    await ws_manager.broadcast_eeg_sample(
                        time.time(),
                        eeg_acquisition.last_sample_val,
                        eeg_acquisition.signal_quality
                    )

                feature_calc_counter += 1
                if feature_calc_counter >= 6:  # ~240ms interval
                    feature_calc_counter = 0

                    epoch = eeg_acquisition.get_window()
                    features = feature_extractor.extract(epoch)

                    # Real headset: never calibrate or switch the bulb on missing or noisy EEG
                    live = gelo_adapter.mode == "ble"
                    usable = not live or (gelo_adapter.contact_problem or eeg_acquisition.signal_problem()) is None

                    # Update calibration if running and auto-apply calculated threshold when done
                    calibrating = baseline_calibrator.is_calibrating
                    if calibrating and usable:
                        finished = baseline_calibrator.add_feature_snapshot(features)
                        if finished:
                            threshold_detector.apply_calibration(baseline_calibrator.results)

                    # Run ML prediction
                    predicted_state, confidence = ml_predictor.predict(features)
                    alertness_score = features.get("alertness_score", 50.0)

                    # Confirm state using threshold detector with hysteresis
                    toggle_event = None
                    if usable and not (live and calibrating):
                        confirmed_state = threshold_detector.update(alertness_score)
                        # Apply NOT-Gate Toggle Logic
                        toggle_event = bulb_controller.update(confirmed_state, hardware_comm)
                    else:
                        confirmed_state = threshold_detector._current_state

                    if dataset_manager.is_recording:
                        dataset_manager.write_processed_sample(features, confirmed_state)

                    await ws_manager.broadcast_features(features)
                    await ws_manager.broadcast({
                        "type": "classification",
                        "data": {
                            "state": confirmed_state,
                            "alertness_score": round(alertness_score, 1),
                            "threshold": round(threshold_detector.threshold, 1),
                            "model": ml_predictor.current_model_name,
                            "ml_prediction": predicted_state,
                            "ml_confidence": round(confidence, 1),
                        }
                    })

                    if toggle_event:
                        await ws_manager.broadcast_bulb_event(toggle_event)

            elapsed = time.time() - loop_start
            sleep_time = max(0.005, 0.040 - elapsed)
            await asyncio.sleep(sleep_time)

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.log("ERROR", f"Error in EEG worker loop: {str(e)}")
            await asyncio.sleep(0.1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _worker_task
    saved_thresh = baseline_calibrator.results.get("calculated_threshold")
    if saved_thresh is not None:
        threshold_detector.set_threshold(float(saved_thresh))
    await gelo_adapter.connect("DEMO-001")
    eeg_acquisition.start()
    _worker_task = asyncio.create_task(eeg_processing_worker())
    logger.log("INFO", "NEUROHOME Backend API online.")
    yield
    if _worker_task:
        _worker_task.cancel()
    await gelo_adapter.disconnect()
    hardware_comm.release()
    logger.log("INFO", "NEUROHOME Backend API shutdown.")


app = FastAPI(
    title="NEUROHOME – EEG Smart Appliance Control",
    description="Brainwave-Based Intelligent Home Automation REST & WebSocket API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)


# --- Serve Built React Frontend for Single-Port Hosting ---
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api" or full_path == "ws":
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST.resolve())):
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=HOST, port=PORT, reload=False)
