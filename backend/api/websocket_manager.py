"""
WebSocket Connection Manager for NEUROHOME
Manages live active client connections and broadcasts real-time EEG samples,
features, ML predictions, bulb events, hardware status, and logs.
"""
import json
import asyncio
from typing import Set, Dict, Any
from fastapi import WebSocket
from backend.data.data_logger import logger

class WebSocketManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self.active_connections.add(websocket)
        logger.log("DEBUG", f"WebSocket client connected. Active: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
        logger.log("DEBUG", f"WebSocket client disconnected. Active: {len(self.active_connections)}")

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcasts a JSON message to all connected clients."""
        if not self.active_connections:
            return

        payload = json.dumps(message)
        disconnected = []

        async with self._lock:
            for ws in self.active_connections:
                try:
                    await ws.send_text(payload)
                except Exception:
                    disconnected.append(ws)

            for ws in disconnected:
                if ws in self.active_connections:
                    self.active_connections.remove(ws)

    async def broadcast_eeg_sample(self, timestamp: float, amplitude: float, quality: float):
        await self.broadcast({
            "type": "eeg_sample",
            "data": {
                "timestamp": timestamp,
                "amplitude": round(amplitude, 2),
                "quality": round(quality, 1)
            }
        })

    async def broadcast_features(self, features: Dict[str, Any]):
        await self.broadcast({
            "type": "eeg_features",
            "data": features
        })

    async def broadcast_classification(self, state: str, score: float, threshold: float, model: str):
        await self.broadcast({
            "type": "classification",
            "data": {
                "state": state,
                "alertness_score": round(score, 1),
                "threshold": round(threshold, 1),
                "model": model
            }
        })

    async def broadcast_bulb_event(self, event: Dict[str, Any]):
        await self.broadcast({
            "type": "bulb_event",
            "data": event
        })

    async def broadcast_status(self, status: Dict[str, Any]):
        await self.broadcast({
            "type": "status",
            "data": status
        })

    async def broadcast_log(self, log_entry: Dict[str, Any]):
        await self.broadcast({
            "type": "log",
            "data": log_entry
        })

ws_manager = WebSocketManager()
