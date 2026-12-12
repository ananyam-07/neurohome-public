/*
  NEUROHOME – Arduino Uno Bulb Controller
  Firmware for EEG-Based Smart Appliances Control System
  
  WIRING CONNECTION TABLE:
  -------------------------------------------------------------
  Arduino Uno Pin  |  Relay Module Pin   |  Notes
  -------------------------------------------------------------
  Digital Pin 7    |  IN                 |  Active-HIGH or Active-LOW logic
  5V               |  VCC                |  Module supply
  GND              |  GND                |  Common ground
  -------------------------------------------------------------
  Relay COM        |  Mains Live (AC) / Low-Voltage Supply (+)
  Relay NO         |  Bulb Live / (+)
  Mains Neutral    |  Bulb Neutral / (-)
  -------------------------------------------------------------

  SAFETY WARNING:
  - For educational and laboratory testing, ALWAYS use a 5V/12V low-voltage DC LED bulb.
  - Never touch exposed contacts when connected to 110V/220V AC mains electricity!
  - AC mains connections should strictly be verified by a qualified instructor or technician.

  COMMAND PROTOCOL (Serial @ 9600 baud, newline terminated):
  - "BULB_ON"   -> Turns relay ON, responds with "OK:ON"
  - "BULB_OFF"  -> Turns relay OFF, responds with "OK:OFF"
  - "TOGGLE"    -> Inverts current state, responds with "OK:TOGGLED:ON" or "OK:TOGGLED:OFF"
  - "STATUS"    -> Responds with current state ("OK:ON" or "OK:OFF")
*/

#define RELAY_PIN 7
#define STATUS_LED 13

// true  = pin 7 LOW switches the bulb ON (matches the relay as wired in this project)
// false = pin 7 HIGH switches the bulb ON (use if the bulb works in reverse)
const bool RELAY_ACTIVE_LOW = true;

bool bulbState = false;
unsigned long lastHeartbeat = 0;
const unsigned long HEARTBEAT_INTERVAL = 5000; // ms

void setRelay(bool on) {
  bulbState = on;
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, on ? LOW : HIGH);
  } else {
    digitalWrite(RELAY_PIN, on ? HIGH : LOW);
  }
  digitalWrite(STATUS_LED, on ? HIGH : LOW);
}

void setup() {
  Serial.begin(9600);
  // Select the OFF level before enabling the output, so the bulb does not flash at start-up
  setRelay(false);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(STATUS_LED, OUTPUT);
  
  Serial.println("NEUROHOME:ARDUINO_READY");
}

void loop() {
  // Read incoming serial commands from Python backend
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

  // Periodic heartbeat
  if (millis() - lastHeartbeat >= HEARTBEAT_INTERVAL) {
    lastHeartbeat = millis();
    Serial.println(bulbState ? "HEARTBEAT:ON" : "HEARTBEAT:OFF");
  }
}
