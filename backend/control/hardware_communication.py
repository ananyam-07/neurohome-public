"""
Hardware Communication Interface
Manages USB serial and GPIO communication with Arduino Uno, ESP32, and Raspberry Pi.
"""
import threading
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from backend.data.data_logger import logger

try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    logger.log("WARNING", "pyserial not available. Hardware serial communication disabled.")


# USB vendor IDs of the supported boards. CP210x / CH340 / CH910x are the USB chips on ESP32 boards
# (CH340 is also used on Uno clones, so it does not identify the board by itself).
USB_BOARDS = {
    0x2341: "Arduino", 0x2A03: "Arduino",
    0x10C4: "ESP32", 0x303A: "ESP32",
}

BOOT_WAIT_S = 2.5        # Opening the port resets the board; it ignores commands while booting
HANDSHAKE_TIMEOUT_S = 7.0


class HardwareCommunication:
    def __init__(self):
        self.platform = "ESP32"  # "Arduino", "ESP32", "RaspberryPi"
        self.port: Optional[str] = None
        self.baud: int = 9600
        self._serial_conn = None
        self._rx_buffer = b""
        self._lock = threading.RLock()
        self.is_connected = False
        self.reported_state: Optional[str] = None  # "ON"/"OFF" as last reported by the board
        self.serial_logs: List[str] = []
        self.last_error: Optional[str] = None

    def get_available_ports(self) -> List[Dict[str, Any]]:
        """USB ports first. Bluetooth COM ports open fine but have no board behind them."""
        if not SERIAL_AVAILABLE:
            return []
        try:
            ports = []
            for p in serial.tools.list_ports.comports():
                desc = (p.description or "").lower()
                # Some CH340/CP210x drivers report no USB vendor id. A USB-serial driver
                # name still means the port is a real cable, not a Bluetooth link.
                is_usb = p.vid is not None or any(
                    tag in desc for tag in ("usb", "ch340", "cp210", "ch910", "ftdi")
                )
                ports.append({
                    "port": p.device,
                    "description": p.description,
                    "is_usb": is_usb,
                    "board": USB_BOARDS.get(p.vid),
                })
            return sorted(ports, key=lambda p: (not p["is_usb"], p["port"]))
        except Exception as e:
            logger.log("ERROR", f"Could not list serial ports: {e}")
            return []

    def connect(self, platform: str, port: str, baud: int = 9600) -> bool:
        """Open the port and report success only after the NEUROHOME firmware has answered."""
        with self._lock:
            self.disconnect()
            self.platform = platform
            self.port = port
            self.baud = baud
            self.last_error = None
            self.reported_state = None
            self._rx_buffer = b""

            if not SERIAL_AVAILABLE:
                return self._fail_connect("pyserial is not installed. Run: pip install pyserial")

            if any(p["port"] == port and not p["is_usb"] and "bluetooth" in p["description"].lower()
                   for p in self.get_available_ports()):
                return self._fail_connect(
                    f"{port} is a Bluetooth port, not the controller board. Plug the board in with a "
                    "USB data cable and choose its USB port."
                )

            try:
                self._serial_conn = serial.Serial(port, baud, timeout=0, write_timeout=2)
                other_output = self._handshake()
            except Exception as e:
                err = str(e)
                if "PermissionError" in err or "Access is denied" in err:
                    err += " (Close Arduino IDE Serial Monitor or any other app using this port)"
                return self._fail_connect(err)

            if self.reported_state is None:
                if other_output:
                    reason = f"The board is running a different program (it sent '{other_output[:40]}')."
                else:
                    reason = "The board did not answer."
                sketch = ("hardware/arduino/arduino_control.ino" if platform == "Arduino"
                          else "hardware/esp32/esp32_control.ino")
                return self._fail_connect(
                    f"{reason} Upload {sketch} from the Arduino IDE, close its Serial Monitor, then "
                    "connect again at 9600 baud."
                )

            self.is_connected = True
            msg = f"Connected to {platform} on {port} @ {baud} baud (relay is {self.reported_state})"
            self._log_serial(msg)
            logger.log("INFO", msg)
            return True

    def _handshake(self) -> Optional[str]:
        """Ask for STATUS until the firmware replies. Returns the last unrelated line, if any."""
        other_output = None
        start = time.monotonic()
        next_query = start + BOOT_WAIT_S
        while time.monotonic() - start < HANDSHAKE_TIMEOUT_S:
            for line in self._read_lines():
                if line.startswith("NEUROHOME:"):
                    next_query = time.monotonic()
                elif self.reported_state is None:
                    other_output = line
            if self.reported_state is not None:
                break
            if time.monotonic() >= next_query:
                self._write("STATUS")
                next_query = time.monotonic() + 1.0
            time.sleep(0.05)
        return other_output

    def _fail_connect(self, reason: str) -> bool:
        self._close_port()
        self.last_error = reason
        msg = f"Failed to connect to {self.platform} on {self.port}: {reason}"
        self._log_serial(msg)
        logger.log("ERROR", msg)
        return False

    def _close_port(self):
        if self._serial_conn:
            try:
                self._serial_conn.close()
            except Exception:
                pass
        self._serial_conn = None
        self.is_connected = False
        self.reported_state = None

    def disconnect(self):
        with self._lock:
            was_connected = self.is_connected
            self._close_port()
            if was_connected:
                msg = f"Disconnected from {self.platform}"
                self._log_serial(msg)
                logger.log("INFO", msg)

    def release(self):
        """Switch the relay OFF, then disconnect, so it is never left ON with nobody in control."""
        if self.send_bulb_command("BULB_OFF") and not self.wait_for_state("OFF"):
            logger.log("WARNING", "The board did not confirm relay OFF before disconnecting.")
        self.disconnect()

    def _write(self, cmd: str):
        self._serial_conn.write(f"{cmd}\n".encode("ascii"))
        self._log_serial(f">> TX: {cmd}")

    def send_bulb_command(self, cmd: str) -> bool:
        """
        Sends command: 'BULB_ON', 'BULB_OFF', 'TOGGLE', or 'STATUS'.
        Returns False if no board is connected or the write failed.
        """
        cmd = cmd.strip().upper()
        if not self.is_connected:
            self._log_serial(f"-- {cmd} not sent (no hardware connected)")
            return False
        with self._lock:
            if not self.is_connected:
                return False
            try:
                self.reported_state = None  # unknown until the board replies
                self._write(cmd)
                return True
            except Exception as e:
                self._connection_lost(f"Serial write failed: {e}")
                return False

    def wait_for_state(self, expected: Optional[str] = None, timeout: float = 1.5) -> bool:
        """Wait until the board reports `expected` ('ON'/'OFF'), or any state if None."""
        deadline = time.monotonic() + timeout
        while self.is_connected and time.monotonic() < deadline:
            self.read_response()
            state = self.reported_state
            if state is not None and (expected is None or state == expected):
                return True
            time.sleep(0.02)
        return False

    def test_connection(self) -> Dict[str, Any]:
        if not self.is_connected:
            return {"ok": False, "response": None, "error": "Hardware controller is not connected."}
        ok = self.send_bulb_command("STATUS") and self.wait_for_state()
        if not ok:
            return {"ok": False, "response": None, "error": self.last_error or "The board did not reply to STATUS."}
        return {"ok": True, "response": f"relay is {self.reported_state}", "error": None}

    def read_response(self) -> Optional[str]:
        """Read whatever has arrived, without blocking. Returns the last complete line."""
        if not self.is_connected or not self._lock.acquire(blocking=False):
            return None
        try:
            if not self.is_connected:
                return None
            lines = self._read_lines()
            return lines[-1] if lines else None
        except Exception as e:
            self._connection_lost(f"Serial read failed (board unplugged?): {e}")
            return None
        finally:
            self._lock.release()

    def _read_lines(self) -> List[str]:
        waiting = self._serial_conn.in_waiting
        if waiting:
            self._rx_buffer += self._serial_conn.read(waiting)
        *complete, rest = self._rx_buffer.split(b"\n")
        self._rx_buffer = rest[-256:]
        lines = []
        for raw in complete:
            line = raw.decode("ascii", errors="ignore").strip()
            if not line:
                continue
            lines.append(line)
            self._log_serial(f"<< RX: {line}")
            # Replies: OK:ON, OK:TOGGLED:OFF. Heartbeats: HEARTBEAT:ON
            kind, _, value = line.partition(":")
            state = value.rpartition(":")[2]
            if kind in ("OK", "HEARTBEAT") and state in ("ON", "OFF"):
                self.reported_state = state
        return lines

    def _connection_lost(self, reason: str):
        self.last_error = reason
        self._log_serial(f"!! {reason}")
        logger.log("ERROR", reason)
        self.disconnect()

    def _log_serial(self, msg: str):
        entry = f"[{datetime.utcnow().strftime('%H:%M:%S')}] {msg}"
        self.serial_logs.append(entry)
        if len(self.serial_logs) > 200:
            self.serial_logs = self.serial_logs[-200:]

    def get_status(self) -> Dict[str, Any]:
        return {
            "platform": self.platform,
            "port": self.port,
            "baud": self.baud,
            "connected": self.is_connected,
            "reported_state": self.reported_state,
            "last_error": self.last_error,
            "logs": self.serial_logs[-50:]
        }


hardware_comm = HardwareCommunication()
