// 12-Channel Relay Board — Web Serial live control mode
// No onboard song data: a companion website parses MIDI client-side and streams
// note-on/note-off over USB serial at 115200 baud.
//
// Binary protocol (host -> Arduino), one byte per command:
//   0x80 | channel (0x80-0x8B) -> channel ON | 0x00-0x0B -> channel OFF | 0xFF -> panic all-off
// ASCII manual-toggle protocol also still supported: '1'-'9'/'A'-'C' toggle, 'P' no-op, 'Q' panic
//
// 13 moved to A1 (LED/SPI SCK glitch). Channel index -> pitch: 0=B 1=Bb 2=A 3=Ab 4=G 5=Gb 6=F 7=E 8=Eb 9=D 10=Db 11=C

const int NUM_CHANNELS = 12;
const int relayPins[NUM_CHANNELS] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, A1};

const bool ACTIVE_LOW = false; // most relay boards are active-LOW; set false if yours isn't

bool relayState[NUM_CHANNELS] = {false, false, false, false, false, false, false, false, false, false, false, false};

const int MAX_ACTIVE_CHANNELS = 3; // enforced on the Arduino, not trusted to the web client

const unsigned int STRIKE_MS = 80; // minimum safe relay energize time

const uint8_t CMD_ON_MASK  = 0x80; // 0x80-0x8B: turn channel (byte & 0x0F) ON
const uint8_t CMD_OFF_MAX  = 0x0B; // 0x00-0x0B: turn channel OFF
const uint8_t CMD_PANIC    = 0xFF; // all-off / panic

void setup() {
  Serial.begin(115200);

  for (int i = 0; i < NUM_CHANNELS; i++) {
    pinMode(relayPins[i], OUTPUT);
    setRelay(i, false); // start all OFF
  }

  Serial.println("Relay control ready. Web Serial live mode.");
  Serial.print("Safety limit: max ");
  Serial.print(MAX_ACTIVE_CHANNELS);
  Serial.println(" channels energized at once.");
  Serial.println("Type 1-9/A/B/C to toggle a channel manually, or P for song info.");

  // handshake line the web app reads to confirm firmware + channel count/cap
  Serial.print("READY channels=");
  Serial.print(NUM_CHANNELS);
  Serial.print(" maxActive=");
  Serial.print(MAX_ACTIVE_CHANNELS);
  Serial.println(" protocol=1");

  printStatus();
}

void loop() {
  if (Serial.available() > 0) { // non-blocking: no delay() here
    uint8_t b = (uint8_t)Serial.read();
    handleByte(b);
  }
}

void handleByte(uint8_t b) {
  // --- Binary protocol ---
  if (b == CMD_PANIC) {
    panicAllOff();
    return;
  }

  if (b & CMD_ON_MASK) { // 0x80-0x8B valid; anything else with the high bit set is out of range
    uint8_t ch = b & 0x7F;
    if (ch < NUM_CHANNELS) {
      if (!setRelaySafe(ch, true)) {
        Serial.print("REFUSED:");
        Serial.println(ch);
      } // stays quiet on success so a fast command stream doesn't flood the console
    }
    return;
  }

  if (b <= CMD_OFF_MAX) { // 0x00-0x0B: OFF is never refused
    uint8_t ch = b;
    setRelaySafe(ch, false);
    return;
  }

  // --- Backward-compatible ASCII manual-toggle protocol ---
  int index = -1;
  char c = (char)b;

  if (c >= '1' && c <= '9') {
    index = c - '1'; // '1' -> 0 ... '9' -> 8
  } else if (c == 'A' || c == 'a') {
    index = 9;  // channel 10
  } else if (c == 'B' || c == 'b') {
    index = 10; // channel 11
  } else if (c == 'C' || c == 'c') {
    index = 11; // channel 12
  } else if (c == 'P' || c == 'p') {
    Serial.println("No onboard song in this mode");
    return;
  } else if (c == 'Q' || c == 'q') {
    panicAllOff();
    Serial.println("All channels off.");
    printStatus();
    return;
  }

  if (index >= 0 && index < NUM_CHANNELS) {
    bool turningOn = !relayState[index];
    if (turningOn) {
      if (!setRelaySafe(index, true)) {
        printStatus();
        return;
      }
      printStatus();
    } else {
      setRelaySafe(index, false);
      printStatus();
    }
  }
}

void panicAllOff() {
  for (int i = 0; i < NUM_CHANNELS; i++) {
    setRelay(i, false);
    relayState[i] = false;
  }
}

void setRelay(int index, bool on) {
  bool pinValue = ACTIVE_LOW ? !on : on;
  digitalWrite(relayPins[index], pinValue ? HIGH : LOW);
}

int countActiveChannels() {
  int count = 0;
  for (int i = 0; i < NUM_CHANNELS; i++) {
    if (relayState[i]) count++;
  }
  return count;
}

// Turns a channel on/off, refusing to exceed MAX_ACTIVE_CHANNELS energized at once.
// OFF requests always succeed.
bool setRelaySafe(int index, bool on) {
  if (on && !relayState[index] && countActiveChannels() >= MAX_ACTIVE_CHANNELS) {
    Serial.print("Safety limit hit: ");
    Serial.print(MAX_ACTIVE_CHANNELS);
    Serial.println(" channels already active. Turn one off first.");
    return false;
  }
  setRelay(index, on);
  relayState[index] = on;
  return true;
}

void printStatus() {
  Serial.print("Channels: ");
  for (int i = 0; i < NUM_CHANNELS; i++) {
    Serial.print(i + 1);
    Serial.print("=");
    Serial.print(relayState[i] ? "ON" : "OFF");
    Serial.print("  ");
  }
  Serial.println();
}
