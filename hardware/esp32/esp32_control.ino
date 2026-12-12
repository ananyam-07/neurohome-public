/*
  NEUROHOME – ESP32 Bulb Controller
  Firmware for EEG-Based Smart Appliances Control System
  Supports USB Serial & Optional Wi-Fi / WebSocket connectivity.

  WIRING CONNECTION TABLE:
  -------------------------------------------------------------
  ESP32 Pin        |  Relay Module Pin   |  Notes
  -------------------------------------------------------------
  GPIO 16          |  IN (yellow)        |  12th pin from the top on the RIGHT side
                   |                     |  (antenna up, USB down). Labelled 16 or RX2
  5V (VIN)         |  VCC / DC+ (red)    |  Relay coil needs 5V, NOT 3.3V
  GND              |  GND / DC- (black)  |  Common ground
  -------------------------------------------------------------
  Relay COM + NO   |  In series with ONE bulb wire (leave NC empty)
  Relay jumper     |  Set to H (high level trigger)

  POWER: use the USB cable OR the 5V adapter, never both together.
  NEUROHOME sends its commands over USB, so unplug the 5V adapter.

  SAFETY PRECAUTION:
  - Use isolated optocoupler relay modules.
  - Test initial setup with a 3.3V-5V LED lamp before connecting AC loads.
*/

#define RELAY_PIN 16
#define LED_PIN 2

bool bulbState = false;
unsigned long lastHeartbeat = 0;
const unsigned long HEARTBEAT_INTERVAL = 5000;

// Set to true if active-low relay module is used
const bool RELAY_ACTIVE_LOW = false;

void setRelay(bool on) {
  bulbState = on;
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, on ? LOW : HIGH);
  } else {
    digitalWrite(RELAY_PIN, on ? HIGH : LOW);
  }
  digitalWrite(LED_PIN, on ? HIGH : LOW);
}

void setup() {
  Serial.begin(9600);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(LED_PIN, OUTPUT);

  // Initialize in OFF state
  setRelay(false);

  Serial.println("NEUROHOME:ESP32_READY");
}

void loop() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    cmd.toUpperCase();

    if (cmd == "BULB_ON") {
      setRelay(true);
      Serial.println("OK:ON");
    } else if (cmd == "BULB_OFF") {
      setRelay(false);
      Serial.println("OK:OFF");
    } else if (cmd == "TOGGLE") {
      setRelay(!bulbState);
      Serial.println(bulbState ? "OK:TOGGLED:ON" : "OK:TOGGLED:OFF");
    } else if (cmd == "STATUS") {
      Serial.println(bulbState ? "OK:ON" : "OK:OFF");
    } else if (cmd.length() > 0) {
      Serial.print("ERROR:UNKNOWN_CMD:");
      Serial.println(cmd);
    }
  }

  if (millis() - lastHeartbeat >= HEARTBEAT_INTERVAL) {
    lastHeartbeat = millis();
    Serial.println(bulbState ? "HEARTBEAT:ON" : "HEARTBEAT:OFF");
  }
}
