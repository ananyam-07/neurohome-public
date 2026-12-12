"""
NEUROHOME – Raspberry Pi Bulb Controller
Controls relay module connected to Raspberry Pi GPIO pins.
Can receive commands over USB/UART Serial or standard input.

WIRING CONNECTION TABLE:
-------------------------------------------------------------
Raspberry Pi Pin  |  Relay Module Pin   |  Notes
-------------------------------------------------------------
GPIO 17 (Pin 11)  |  IN                 |  BCM numbering
3.3V (Pin 1)      |  VCC                |  Use 3.3V compatible relay
GND (Pin 6/9/14)  |  GND                |  Common ground
-------------------------------------------------------------

INSTALLATION:
  pip install RPi.GPIO pyserial

USAGE:
  python raspberry_control.py --gpio 17 --mode stdin
  OR
  python raspberry_control.py --gpio 17 --mode serial --port /dev/ttyUSB0 --baud 9600
"""
import sys
import time
import signal
import argparse

try:
    import RPi.GPIO as GPIO
    RPI_AVAILABLE = True
except ImportError:
    RPI_AVAILABLE = False
    print("[WARNING] RPi.GPIO not installed. Running in simulation mode.")

bulb_state = False

def set_bulb(pin: int, state: bool):
    global bulb_state
    bulb_state = state
    if RPI_AVAILABLE:
        GPIO.output(pin, GPIO.HIGH if state else GPIO.LOW)
    print(f"OK:{'ON' if state else 'OFF'}", flush=True)

def handle_command(cmd: str, pin: int):
    global bulb_state
    cmd = cmd.strip().upper()
    if cmd == "BULB_ON":
        set_bulb(pin, True)
    elif cmd == "BULB_OFF":
        set_bulb(pin, False)
    elif cmd == "TOGGLE":
        set_bulb(pin, not bulb_state)
    elif cmd == "STATUS":
        print(f"OK:{'ON' if bulb_state else 'OFF'}", flush=True)
    elif cmd:
        print(f"ERROR:UNKNOWN_CMD:{cmd}", flush=True)

def main():
    parser = argparse.ArgumentParser(description="NEUROHOME Raspberry Pi Relay Controller")
    parser.add_argument("--gpio", type=int, default=17, help="BCM GPIO pin number (default: 17)")
    parser.add_argument("--mode", choices=["stdin", "serial"], default="stdin")
    parser.add_argument("--port", type=str, default="/dev/ttyUSB0")
    parser.add_argument("--baud", type=int, default=9600)
    args = parser.parse_args()

    if RPI_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(args.gpio, GPIO.OUT, initial=GPIO.LOW)

    def cleanup(signum=None, frame=None):
        if RPI_AVAILABLE:
            GPIO.cleanup()
        sys.exit(0)

    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    print(f"NEUROHOME:RPI_READY:GPIO_{args.gpio}", flush=True)

    if args.mode == "stdin":
        for line in sys.stdin:
            handle_command(line, args.gpio)
    elif args.mode == "serial":
        import serial
        ser = serial.Serial(args.port, args.baud, timeout=1)
        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode("utf-8", errors="ignore")
                handle_command(line, args.gpio)
            time.sleep(0.01)

if __name__ == "__main__":
    main()
