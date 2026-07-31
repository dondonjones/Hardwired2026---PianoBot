// 12-Channel Relay Board — Wonderwall (Oasis), vocal melody, folded into one octave
// Pin 13 = middle C, going right = ascending chromatically to pin 2 = B
// Type 1-9, A/B/C to toggle a channel manually, or P to play the song

const int NUM_CHANNELS = 12;
const int relayPins[NUM_CHANNELS] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, A1}; // 13 moved to A1 (LED/SPI SCK glitch)

const bool ACTIVE_LOW = false; // most relay boards are active-LOW; set false if yours isn't

bool relayState[NUM_CHANNELS] = {false, false, false, false, false, false, false, false, false, false, false, false};

const int MAX_ACTIVE_CHANNELS = 3; // never energize more coils than this at once

// Note -> pin lookup (13=C descending to 2=B, ascending pitch)
const int PIN_C  = A1;
const int PIN_Db = 12;
const int PIN_D  = 11;
const int PIN_Eb = 10;
const int PIN_E  = 9;
const int PIN_F  = 8;
const int PIN_Gb = 7;
const int PIN_G  = 6;
const int PIN_Ab = 5;
const int PIN_A  = 4;
const int PIN_Bb = 3;
const int PIN_B  = 2;

// Melody, one entry per note (0 = rest); source: OASIS.Wonderwall K.mid vocal track,
// folded to pitch class (octave ignored) to fit one octave
const int melody[] = {
  PIN_Db, PIN_B, PIN_A, PIN_B, PIN_B, PIN_B, PIN_A, PIN_B, PIN_B,
  PIN_A, PIN_B, PIN_B, PIN_B, PIN_A, PIN_B, PIN_Db, PIN_A, PIN_Db,
  PIN_B, PIN_A, PIN_B, PIN_B, PIN_A, PIN_B, PIN_B, PIN_A, PIN_B,
  PIN_B, PIN_A, PIN_B, PIN_Db, PIN_A, PIN_Db, PIN_E, PIN_Db, PIN_E,
  PIN_E, PIN_Gb, PIN_E, PIN_B, PIN_A, PIN_B, PIN_B, PIN_B, PIN_B,
  PIN_Db, PIN_A, PIN_Gb, PIN_Gb, PIN_A, PIN_Gb, PIN_Db, PIN_B, PIN_A,
  PIN_B, PIN_B, PIN_B, PIN_A, PIN_B, PIN_B, PIN_A, PIN_B, PIN_B,
  PIN_B, PIN_A, PIN_B, PIN_Db, PIN_A, PIN_Db, PIN_B, PIN_A, PIN_B,
  PIN_B, PIN_B, PIN_A, PIN_B, PIN_B, PIN_A, PIN_B, PIN_B, PIN_B,
  PIN_A, PIN_B, PIN_Db, PIN_A, PIN_Db, PIN_E, PIN_Db, PIN_E, PIN_E,
  PIN_Gb, PIN_E, PIN_B, PIN_A, PIN_B, PIN_B, PIN_B, PIN_Db, PIN_A,
  PIN_Gb, PIN_Gb, PIN_A, PIN_Gb, PIN_Ab, PIN_A, PIN_B, PIN_Gb, PIN_Ab,
  PIN_A, PIN_B, PIN_Gb, PIN_Ab, PIN_A, PIN_Gb, PIN_Ab, PIN_A, PIN_B,
  PIN_Gb, PIN_Ab, PIN_A, PIN_B, PIN_Gb, PIN_Ab, PIN_A, PIN_Gb, PIN_A,
  PIN_B, PIN_Gb, PIN_Ab, PIN_A, PIN_B, PIN_Gb, PIN_A, PIN_Db, PIN_A,
  PIN_B, PIN_Db, PIN_A, PIN_A, PIN_A, PIN_B, PIN_Db, PIN_Gb, PIN_Db,
  PIN_Db, PIN_Db, PIN_A, PIN_Gb, PIN_A, PIN_Gb, PIN_A, PIN_Gb, PIN_A,
  PIN_A, PIN_Db, PIN_A, PIN_Db, PIN_D, PIN_E, PIN_A, PIN_Db, PIN_Db,
  PIN_D, PIN_Db, PIN_A, PIN_Db, PIN_B, PIN_A, PIN_B, PIN_B, PIN_B,
  PIN_A, PIN_B, PIN_B, PIN_A, PIN_B, PIN_B, PIN_B, PIN_A, PIN_B,
  PIN_Db, PIN_A, PIN_Db, PIN_B, PIN_A, PIN_B, PIN_B, PIN_A, PIN_B,
  PIN_B, PIN_A, PIN_B, PIN_B, PIN_A, PIN_B, PIN_Db, PIN_A, PIN_Db,
  PIN_E, PIN_Db, PIN_E, PIN_E, PIN_Gb, PIN_E, PIN_B, PIN_A, PIN_B,
  PIN_B, PIN_B, PIN_Db, PIN_A, PIN_Gb, PIN_Gb, PIN_A, PIN_Gb, PIN_Ab,
  PIN_A, PIN_B, PIN_Gb, PIN_Ab, PIN_A, PIN_B, PIN_Gb, PIN_Ab, PIN_A,
  PIN_Gb, PIN_Ab, PIN_A, PIN_B, PIN_Gb, PIN_Ab, PIN_A, PIN_B, PIN_Gb,
  PIN_Ab, PIN_A, PIN_Gb, PIN_A, PIN_B, PIN_Gb, PIN_Ab, PIN_A, PIN_B,
  PIN_Gb, PIN_A, PIN_Db, PIN_A, PIN_B, PIN_Db, PIN_A, PIN_A, PIN_A,
  PIN_B, PIN_Db, PIN_Gb, PIN_A, PIN_Db, PIN_Db, PIN_A, PIN_Gb, PIN_A,
  PIN_Gb, PIN_A, PIN_Gb, PIN_A, PIN_A, PIN_Db, PIN_A, PIN_Db, PIN_D,
  PIN_E, PIN_A, PIN_Db, PIN_Db, PIN_D, PIN_Db, PIN_A, PIN_A, PIN_Db,
  PIN_Db, PIN_A, PIN_Gb, PIN_A, PIN_Gb, PIN_A, PIN_Gb, PIN_A, PIN_A,
  PIN_Db, PIN_A, PIN_Db, PIN_D, PIN_E, PIN_A, PIN_Db, PIN_Db, PIN_D,
  PIN_Db, PIN_A, PIN_A, PIN_Db, PIN_Db, PIN_A, PIN_Gb, PIN_A, PIN_Gb,
  PIN_A, PIN_Gb, PIN_A, PIN_A, PIN_Db, PIN_A, PIN_Gb, PIN_A, PIN_Gb,
  PIN_A, PIN_Gb, PIN_A, PIN_A, PIN_Db, PIN_A, PIN_Gb, PIN_A, PIN_Gb,
  PIN_A, PIN_Gb, PIN_A, PIN_A, PIN_Db, PIN_A
};

// Duration per note, in beats (1 beat = a sixteenth note, the shortest note here)
const int durations[] = {
  2, 3, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2, 1, 11, 2, 3, 1,
  1, 1, 2, 2, 1, 1, 2, 1, 1, 2, 1, 9, 1, 1, 1, 3, 1, 3, 1, 2,
  3, 1, 2, 1, 2, 1, 4, 1, 2, 1, 35, 2, 3, 1, 1, 1, 1, 1, 2, 1,
  1, 1, 1, 1, 1, 2, 1, 11, 2, 3, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1,
  1, 1, 2, 1, 9, 1, 1, 1, 3, 1, 3, 1, 2, 3, 3, 1, 2, 1, 4, 1,
  2, 1, 32, 1, 2, 1, 3, 1, 3, 1, 3, 1, 3, 12, 1, 3, 1, 3, 1, 3,
  1, 3, 1, 3, 14, 2, 1, 3, 1, 3, 1, 4, 1, 3, 1, 2, 1, 3, 1, 1,
  2, 1, 30, 1, 2, 2, 20, 1, 2, 1, 1, 1, 2, 2, 3, 19, 2, 2, 4, 22,
  2, 2, 2, 4, 60, 2, 3, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2,
  1, 11, 2, 3, 1, 1, 1, 2, 2, 1, 1, 2, 1, 1, 2, 1, 9, 1, 1, 1,
  3, 1, 3, 1, 2, 3, 3, 1, 2, 1, 4, 1, 2, 1, 32, 1, 2, 1, 3, 1,
  3, 1, 3, 1, 3, 12, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 14, 2, 1, 3,
  1, 3, 1, 4, 1, 3, 1, 2, 1, 3, 1, 1, 2, 1, 30, 1, 2, 2, 20, 1,
  2, 1, 1, 1, 2, 2, 3, 19, 2, 2, 4, 22, 2, 2, 2, 4, 31, 1, 2, 2,
  20, 1, 2, 1, 1, 1, 2, 2, 3, 19, 2, 2, 4, 22, 2, 2, 2, 4, 31, 1,
  2, 2, 20, 1, 2, 1, 1, 1, 2, 2, 3, 19, 1, 2, 1, 1, 1, 2, 2, 3,
  19, 1, 2, 1, 1, 1, 2, 2, 3, 1
};

const int NUM_NOTES = sizeof(melody) / sizeof(melody[0]);

const unsigned int BEAT_MS   = 167; // length of one beat — lower = faster tempo (matches ~90 BPM)
const unsigned int STRIKE_MS = 80;  // how long each relay stays energized per note

void setup() {
  Serial.begin(9600);

  for (int i = 0; i < NUM_CHANNELS; i++) {
    pinMode(relayPins[i], OUTPUT);
    setRelay(i, false); // start all OFF
  }

  Serial.println("Relay control ready. Type 1-9/A/B/C to toggle a channel, or P to play the song.");
  Serial.print("Safety limit: max ");
  Serial.print(MAX_ACTIVE_CHANNELS);
  Serial.println(" channels energized at once.");
  printStatus();
}

void loop() {
  if (Serial.available() > 0) {
    char c = Serial.read();
    int index = -1;

    if (c >= '1' && c <= '9') {
      index = c - '1'; // '1' -> 0 ... '9' -> 8
    } else if (c == 'A' || c == 'a') {
      index = 9;  // channel 10
    } else if (c == 'B' || c == 'b') {
      index = 10; // channel 11
    } else if (c == 'C' || c == 'c') {
      index = 11; // channel 12
    } else if (c == 'P' || c == 'p') {
      playSong();
      return;
    } else if (c == 'Q' || c == 'q') {
      allOff();
      Serial.println("All channels off.");
      printStatus();
      return;
    }

    if (index >= 0 && index < NUM_CHANNELS) {
      setRelaySafe(index, !relayState[index]);
      printStatus();
    }
  }
}

void playSong() {
  Serial.println("Playing Wonderwall...");

  while (Serial.available() > 0) { // discard buffered input from before 'P'
    Serial.read();
  }

  for (int n = 0; n < NUM_NOTES; n++) {
    int pin = melody[n];
    unsigned int noteLength = durations[n] * BEAT_MS;

    if (pin != 0) {
      strikePin(pin);
    }

    if (noteLength > STRIKE_MS) {
      delay(noteLength - STRIKE_MS);
    } else {
      delay(noteLength);
    }

    while (Serial.available() > 0) { // check for mid-song quit; drop everything else
      char cmd = Serial.read();
      if (cmd == 'Q' || cmd == 'q') {
        allOff();
        Serial.println("Stopped.");
        printStatus();
        return;
      }
    }
  }

  Serial.println("Done.");
  printStatus();
}

void strikePin(int pin) {
  int index = -1;
  for (int i = 0; i < NUM_CHANNELS; i++) {
    if (relayPins[i] == pin) {
      index = i;
      break;
    }
  }
  if (index == -1) return;

  if (setRelaySafe(index, true)) {
    delay(STRIKE_MS);
    setRelaySafe(index, false);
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

bool setRelaySafe(int index, bool on) { // enforces MAX_ACTIVE_CHANNELS for all callers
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

void allOff() {
  for (int i = 0; i < NUM_CHANNELS; i++) {
    setRelaySafe(i, false);
  }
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
