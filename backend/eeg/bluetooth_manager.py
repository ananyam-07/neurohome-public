"""
Bluetooth Manager for Gelo BCI Headset
Scans for Gelo / Neiry / BrainBit headsets using pyneurosdk2 (primary) and
bleak BLE scanner (secondary fallback), plus Windows Bluetooth adapter diagnostics.
"""
import asyncio
import subprocess
import sys
from typing import List, Dict, Any, Optional, Callable
from backend.data.data_logger import logger

try:
    from neurosdk.scanner import Scanner
    from neurosdk.cmn_types import SensorFamily
    NEUROSDK_AVAILABLE = True
except ImportError:
    NEUROSDK_AVAILABLE = False
    logger.log("WARNING", "pyneurosdk2 package not available.")

try:
    from bleak import BleakScanner, BleakClient
    BLEAK_AVAILABLE = True
except ImportError:
    BLEAK_AVAILABLE = False
    logger.log("WARNING", "bleak package not available. Raw BLE fallback disabled.")

GELO_KEYWORDS = ("headphone", "headband", "brainbit", "gelo", "capsule", "neiry")


class BluetoothManager:
    def __init__(self):
        self._client: Optional[Any] = None
        self._connected = False
        self._device_info: Optional[Dict[str, Any]] = None
        self._notification_callbacks: Dict[str, Callable] = {}
        self._neuro_scanner: Optional[Any] = None
        self._neuro_sensors: Dict[str, Any] = {}
        self.last_error: Optional[str] = None

    @property
    def is_connected(self) -> bool:
        return self._connected and self._client is not None and getattr(self._client, "is_connected", False)

    def get_neurosdk_scanner(self):
        return self._neuro_scanner

    def get_neurosdk_sensor_info(self, address: str):
        return self._neuro_sensors.get(address.upper())

    def check_windows_bt_diagnostics(self) -> Dict[str, Any]:
        """Inspect Windows Bluetooth adapters for common dongle vs built-in conflicts."""
        if sys.platform != "win32":
            return {"adapters": [], "conflict_warning": None}
        try:
            cmd = (
                "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | "
                "Where-Object {$_.InstanceId -like 'USB\\*'} | "
                "Select-Object FriendlyName,Status,Problem | ConvertTo-Json"
            )
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", cmd],
                capture_output=True, text=True, timeout=5
            )
            import json
            raw = res.stdout.strip()
            if not raw:
                return {"adapters": [], "conflict_warning": None}
            parsed = json.loads(raw)
            adapters = parsed if isinstance(parsed, list) else [parsed]

            has_error_dongle = any(a.get("Status") == "Error" for a in adapters)
            has_ok_builtin = any(
                a.get("Status") == "OK" and any(k in (a.get("FriendlyName") or "").lower() for k in ("mediatek", "realtek", "intel"))
                for a in adapters
            )
            warning = None
            if has_error_dongle and has_ok_builtin:
                err_names = ", ".join(a.get("FriendlyName", "USB Dongle") for a in adapters if a.get("Status") == "Error")
                ok_names = ", ".join(a.get("FriendlyName", "Built-in BT") for a in adapters if a.get("Status") == "OK")
                warning = (
                    f"Bluetooth adapter conflict detected: '{err_names}' is in Error state while "
                    f"built-in adapter '{ok_names}' is active. Per the Gelo/Capsule manual, disable "
                    f"'{ok_names}' in Device Manager and replug the USB dongle, OR remove and re-pair "
                    f"the headset in Windows Bluetooth settings."
                )
            return {"adapters": adapters, "conflict_warning": warning}
        except Exception:
            return {"adapters": [], "conflict_warning": None}

    def _scan_neurosdk_sync(self, timeout: float = 4.5) -> List[Dict[str, Any]]:
        if not NEUROSDK_AVAILABLE:
            return []
        import time
        families = [
            SensorFamily.LEHeadPhones2,
            SensorFamily.LEHeadband,
            SensorFamily.LEBrainBit,
            SensorFamily.LEBrainBit2,
            SensorFamily.LEBrainBitBlack,
            SensorFamily.LEBrainBitPro,
            SensorFamily.LEBrainBitFlex,
            SensorFamily.LENeuroEEG,
        ]
        # Recreate scanner cleanly to avoid stale Windows BLE state
        self._neuro_scanner = Scanner(families)
        self._neuro_scanner.start()
        time.sleep(timeout)
        self._neuro_scanner.stop()
        sensors = self._neuro_scanner.sensors()

        found = []
        self._neuro_sensors.clear()
        for s in sensors:
            addr = (s.Address or "").upper()
            self._neuro_sensors[addr] = s
            found.append({
                "name": s.Name or "Gelo Headset",
                "address": s.Address,
                "rssi": getattr(s, "RSSI", -60),
                "is_gelo": True,
                "sdk": "pyneurosdk2",
                "family": str(s.SensFamily).replace("SensorFamily.", ""),
                "serial": getattr(s, "SerialNumber", ""),
                "pairing_required": bool(getattr(s, "PairingRequired", False)),
            })
        return found

    def repair_pairing(self, address: str) -> bool:
        """
        Pair again when Windows holds a half-removed entry for the headset (it then reports
        can_pair=False and the SDK fails with 'Forbidden pairing'). Call from a worker thread.
        """
        if sys.platform != "win32":
            return False
        try:
            return asyncio.run(asyncio.wait_for(self._repair_pairing_winrt(address), 45))
        except Exception as e:
            logger.log("WARNING", f"Headset pairing repair failed: {e or type(e).__name__}")
            return False

    async def _repair_pairing_winrt(self, address: str) -> bool:
        from winrt.windows.devices.bluetooth import BluetoothAddressType, BluetoothCacheMode, BluetoothLEDevice
        from winrt.windows.devices.enumeration import (
            DevicePairingKinds, DevicePairingProtectionLevel, DevicePairingResultStatus
        )
        logger.log("INFO", "Repairing the Windows pairing of the headset...")
        if await BleakScanner.find_device_by_address(address, timeout=15) is None:
            logger.log("WARNING", "Pairing repair: the headset is not transmitting.")
            return False
        device = await BluetoothLEDevice.from_bluetooth_address_with_bluetooth_address_type_async(
            int(address.replace(":", ""), 16), BluetoothAddressType.RANDOM
        )
        if device is None:
            return False
        try:
            # Opens the radio link; pairing is refused without it
            await device.get_gatt_services_with_cache_mode_async(BluetoothCacheMode.UNCACHED)
            custom = device.device_information.pairing.custom
            token = custom.add_pairing_requested(lambda _sender, args: args.accept())
            try:
                result = await custom.pair_with_protection_level_async(
                    DevicePairingKinds.CONFIRM_ONLY, DevicePairingProtectionLevel.ENCRYPTION
                )
            finally:
                custom.remove_pairing_requested(token)
            logger.log("INFO", f"Pairing repair result: {result.status.name}")
            return result.status in (DevicePairingResultStatus.PAIRED, DevicePairingResultStatus.ALREADY_PAIRED)
        finally:
            device.close()

    async def scan(self, timeout: float = 4.5) -> List[Dict[str, Any]]:
        """Scan for nearby Gelo / Neiry / BLE devices."""
        self.last_error = None
        results: List[Dict[str, Any]] = []
        seen_addrs = set()

        # 1. Primary scan via pyneurosdk2
        if NEUROSDK_AVAILABLE:
            try:
                logger.log("INFO", f"Starting pyneurosdk2 scan ({timeout}s)...")
                neuro_devs = await asyncio.to_thread(self._scan_neurosdk_sync, timeout)
                for d in neuro_devs:
                    addr = d["address"].upper()
                    seen_addrs.add(addr)
                    results.append(d)
                logger.log("INFO", f"pyneurosdk2 scan found {len(neuro_devs)} Gelo/Neiry device(s).")
            except Exception as e:
                logger.log("WARNING", f"pyneurosdk2 scan failed: {e}")

        # 2. Supplement with raw BLE scan via bleak
        if BLEAK_AVAILABLE:
            try:
                logger.log("INFO", "Scanning raw BLE advertisements via bleak...")
                devs = await BleakScanner.discover(timeout=3.0, return_adv=True)
                for addr, (d, adv) in devs.items():
                    if addr.upper() in seen_addrs:
                        continue
                    name = d.name or ""
                    if not name:
                        continue
                    is_gelo = any(k in name.lower() for k in GELO_KEYWORDS)
                    seen_addrs.add(addr.upper())
                    results.append({
                        "name": name,
                        "address": d.address,
                        "rssi": getattr(adv, "rssi", -90),
                        "is_gelo": is_gelo,
                        "sdk": "bleak",
                        "family": "BLE",
                        "serial": "",
                        "pairing_required": False,
                    })
            except Exception as e:
                logger.log("WARNING", f"bleak BLE scan error: {e}")

        if not NEUROSDK_AVAILABLE and not BLEAK_AVAILABLE:
            logger.log("WARNING", "Neither pyneurosdk2 nor bleak is installed.")

        results.sort(key=lambda x: (not x["is_gelo"], -(x.get("rssi") or -100)))
        logger.log("INFO", f"BLE scan finished. Total named devices: {len(results)}.")
        return results

    async def connect(self, address: str) -> bool:
        if not BLEAK_AVAILABLE:
            logger.log("WARNING", "Cannot connect to real BLE device: bleak not installed.")
            return False

        logger.log("INFO", f"Connecting to BLE device: {address}...")
        try:
            self._client = BleakClient(address, timeout=12.0)
            connected = await self._client.connect()
            self._connected = connected
            if connected:
                self._device_info = {"address": address}
                logger.log("INFO", f"Successfully connected to BLE device: {address}")
                for char_uuid, cb in self._notification_callbacks.items():
                    await self._client.start_notify(char_uuid, cb)
                return True
            else:
                logger.log("ERROR", f"Failed to connect to {address}")
                return False
        except Exception as e:
            self.last_error = str(e)
            logger.log("ERROR", f"BLE connection exception: {str(e)}")
            self._connected = False
            self._client = None
            return False

    async def disconnect(self):
        if self._client:
            try:
                await self._client.disconnect()
            except Exception:
                pass
        self._connected = False
        self._client = None
        self._device_info = None
        logger.log("INFO", "BLE device disconnected.")

    async def register_notification(self, char_uuid: str, callback: Callable):
        self._notification_callbacks[char_uuid] = callback
        if self.is_connected:
            try:
                await self._client.start_notify(char_uuid, callback)
            except Exception as e:
                logger.log("ERROR", f"Failed to start notification on {char_uuid}: {e}")


bluetooth_manager = BluetoothManager()
