"""
Bulb Controller & NOT-Gate-Inspired Edge-Triggered Toggle Logic
Controls the physical smart appliance (bulb) via hardware relays.

CORE BEHAVIOR & RULES:
1. bulb_state initializes to OFF (False).
2. Only a confirmed transition from RELAXED -> ALERT triggers a toggle.
3. Once in ALERT, the bulb DOES NOT continuously toggle.
4. When state remains ALERT, bulb stays in its current state.
5. When state transitions from ALERT -> RELAXED, bulb DOES NOT toggle.
6. The system waits until the user relaxes, and ONLY the NEXT new ALERT event toggles again.
7. Manual overrides do NOT corrupt the automatic previous_state or alert counter.
"""
from datetime import datetime
from typing import Dict, Any, Optional, List
from backend.data.data_logger import logger

class BulbController:
    def __init__(self):
        self.bulb_state: bool = False  # False = OFF, True = ON
        self.previous_state: str = "RELAXED"
        self.alert_event_count: int = 0
        self.on_count: int = 0
        self.off_count: int = 0
        self.mode: str = "AUTO"  # "AUTO" or "MANUAL"
        self.event_history: List[Dict[str, Any]] = []

    def update(self, current_state: str, hw_comm: Any) -> Optional[Dict[str, Any]]:
        """
        Evaluates state transition. If edge RELAXED -> ALERT occurs in AUTO mode,
        toggles the bulb state and issues hardware command.
        """
        event = None

        if self.mode == "AUTO":
            # Edge-Triggered NOT-Gate Logic:
            # Only trigger when transitioning from RELAXED to ALERT
            if current_state == "ALERT" and self.previous_state == "RELAXED":
                self.bulb_state = not self.bulb_state
                self.alert_event_count += 1

                if self.bulb_state:
                    self.on_count += 1
                    action_str = f"ALERT EVENT #{self.alert_event_count} → BULB ON"
                else:
                    self.off_count += 1
                    action_str = f"ALERT EVENT #{self.alert_event_count} → BULB OFF"

                # Send command to hardware controller (transmits target state)
                cmd = "BULB_ON" if self.bulb_state else "BULB_OFF"
                if hw_comm:
                    hw_comm.send_bulb_command(cmd)

                event = {
                    "event_num": self.alert_event_count,
                    "timestamp": datetime.utcnow().isoformat() + "Z",
                    "action": action_str,
                    "bulb_state": "ON" if self.bulb_state else "OFF",
                    "trigger": "RELAXED -> ALERT"
                }
                self.event_history.append(event)
                logger.log("INFO", f"Bulb Controller: {action_str}")

        self.previous_state = current_state
        return event

    def manual_set(self, state: bool, hw_comm: Any):
        """Manual test override from GUI."""
        self.bulb_state = state
        cmd = "BULB_ON" if self.bulb_state else "BULB_OFF"
        if hw_comm:
            hw_comm.send_bulb_command(cmd)

        action_str = f"MANUAL OVERRIDE → BULB {'ON' if state else 'OFF'}"
        event = {
            "event_num": len(self.event_history) + 1,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": action_str,
            "bulb_state": "ON" if state else "OFF",
            "trigger": "MANUAL_COMMAND"
        }
        self.event_history.append(event)
        logger.log("INFO", f"Bulb Controller: {action_str}")

    def sync_with_hardware(self, hw_comm: Any, was_connected: bool) -> bool:
        """
        Make bulb_state follow the relay state reported by the board. Once the board is
        disconnected the bulb counts as OFF. Returns the current connection state.
        """
        connected = hw_comm.is_connected
        reported = hw_comm.reported_state
        if connected:
            actual = self.bulb_state if reported is None else reported == "ON"
        else:
            actual = False if was_connected else self.bulb_state
        if actual != self.bulb_state:
            self.bulb_state = actual
            logger.log("INFO", f"Bulb state synchronised with hardware: {'ON' if actual else 'OFF'}")
        return connected

    def set_mode(self, mode: str):
        self.mode = "AUTO" if mode.upper() == "AUTO" else "MANUAL"
        logger.log("INFO", f"Bulb Controller mode set to: {self.mode}")

    def reset(self):
        self.bulb_state = False
        self.previous_state = "RELAXED"
        self.alert_event_count = 0
        self.on_count = 0
        self.off_count = 0
        self.event_history.clear()
        logger.log("INFO", "Bulb Controller state reset.")

    def get_status(self) -> Dict[str, Any]:
        return {
            "bulb_state": "ON" if self.bulb_state else "OFF",
            "mode": self.mode,
            "alert_event_count": self.alert_event_count,
            "on_count": self.on_count,
            "off_count": self.off_count,
            "previous_state": self.previous_state,
            "event_history": self.event_history[-50:]  # Last 50 events
        }

bulb_controller = BulbController()
