// 12-Channel Relay Board — He's a Pirate (Pirates of the Caribbean), solenoid-piano reduction
// Source: hes_a_pirate_1oct_3keys.mid, pre-arranged to 1 octave / max 3 voices.
// Constant 200 BPM, timing safe throughout. TEMPO_SCALE is a uniform speed
// multiplier (1.0 = as authored).
//
// Pin 13 = middle C, going right = ascending chromatically to pin 2 = B
// Type 1-9, A/B/C to toggle a channel manually, or P to play the song

#include <avr/pgmspace.h>

const int NUM_CHANNELS = 12;
const int relayPins[NUM_CHANNELS] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, A1};
// 13 moved to A1 (LED/SPI SCK glitch). Channel index -> pitch: 0=B 1=Bb 2=A 3=Ab 4=G 5=Gb 6=F 7=E 8=Eb 9=D 10=Db 11=C

const bool ACTIVE_LOW = false; // most relay boards are active-LOW; set false if yours isn't

bool relayState[NUM_CHANNELS] = {false, false, false, false, false, false, false, false, false, false, false, false};

const int MAX_ACTIVE_CHANNELS = 3; // never energize more coils than this at once

// Song data — stored in flash (PROGMEM), not RAM, same approach as Rush E / Bohemian Rhapsody.
const int NUM_NOTES = 429;
float TEMPO_SCALE = 1.0; // >1.0 = slower, <1.0 = faster; applied to every note uniformly
const unsigned int DUR_UNIT_MS = 8; // each duration unit below = this many real-tempo milliseconds

// Up to 3 simultaneous channel indices per chord; 255 = no note in that voice.
const uint8_t chordCh1[NUM_NOTES] PROGMEM = {
  9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 2, 11, 2, 2, 9, 2, 2, 1, 1, 1, 1, 1, 2, 2, 2,
  2, 2, 2, 2, 9, 9, 2, 9, 1, 1, 1, 1, 1, 2, 2, 6, 6, 4, 7, 7, 2, 2, 2, 2, 9, 9, 2, 9, 2, 2, 9, 2, 2, 1, 1, 1, 4, 1, 1, 1,
  4, 2, 4, 2, 9, 9, 9, 9, 7, 1, 1, 1, 1, 1, 2, 9, 9, 9, 9, 6, 2, 2, 2, 6, 0, 2, 2, 2, 2, 2, 2, 2, 9, 2, 2, 1, 1, 1, 1, 1,
  2, 2, 2, 2, 2, 2, 2, 9, 9, 2, 9, 1, 1, 1, 1, 1, 2, 2, 6, 6, 4, 7, 7, 2, 2, 2, 2, 9, 9, 2, 9, 2, 2, 9, 2, 2, 1, 1, 1, 4,
  1, 1, 1, 4, 2, 4, 2, 9, 9, 9, 9, 7, 1, 1, 1, 1, 1, 2, 9, 9, 9, 9, 6, 2, 2, 2, 9, 2, 2, 2, 2, 6, 6, 6, 1, 2, 6, 2, 2, 2,
  2, 2, 2, 2, 2, 1, 4, 4, 1, 1, 1, 4, 4, 4, 2, 7, 2, 2, 2, 2, 2, 2, 6, 2, 2, 2, 9, 2, 9, 1, 2, 9, 9, 9, 9, 4, 4, 11, 4, 11,
  4, 2, 6, 6, 6, 6, 2, 2, 9, 2, 9, 1, 2, 9, 9, 9, 9, 2, 2, 2, 2, 2, 2, 9, 9, 9, 7, 2, 9, 9, 4, 2, 4, 6, 11, 7, 11, 2, 4, 6,
  2, 6, 4, 11, 11, 6, 4, 2, 6, 6, 4, 6, 2, 2, 2, 2, 2, 2, 9, 9, 7, 9, 2, 9, 9, 9, 7, 2, 9, 9, 7, 6, 4, 6, 11, 4, 11, 2, 4, 6,
  6, 6, 1, 1, 1, 1, 1, 2, 2, 9, 2, 9, 1, 1, 4, 1, 4, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 9, 9, 9, 9, 1, 4, 4, 4, 4, 2, 2, 6,
  2, 6, 2, 4, 11, 11, 11, 11, 1, 4, 4, 4, 4, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 9, 9, 7, 6, 2, 9, 9, 7, 6, 1, 1, 1, 1, 1, 2, 2,
  6, 6, 6, 2, 4, 11, 11, 11, 11, 1, 4, 4, 4, 4, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 9, 9, 9, 9
};
const uint8_t chordCh2[NUM_NOTES] PROGMEM = {
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 6, 6, 255, 6, 7, 6, 6, 255, 6, 4, 7, 7, 255,
  9, 4, 9, 9, 255, 255, 255, 11, 6, 6, 255, 9, 7, 6, 6, 255, 11, 6, 11, 11, 255, 9, 11, 6, 255, 255, 255, 11, 6, 6, 255, 9, 6, 4, 4, 255, 9, 2, 4, 4,
  255, 6, 7, 6, 255, 255, 255, 255, 9, 6, 6, 255, 4, 255, 6, 255, 255, 255, 255, 9, 7, 7, 255, 9, 2, 7, 255, 255, 255, 11, 6, 6, 255, 6, 7, 6, 6, 255, 6, 4,
  7, 7, 255, 9, 4, 9, 9, 255, 255, 255, 11, 6, 6, 255, 9, 7, 6, 6, 255, 11, 6, 11, 11, 255, 9, 11, 6, 255, 255, 255, 11, 6, 6, 255, 9, 6, 4, 4, 255, 9,
  2, 4, 4, 255, 6, 7, 6, 255, 255, 255, 255, 9, 6, 6, 255, 4, 255, 6, 255, 255, 255, 255, 9, 7, 7, 255, 255, 10, 9, 9, 7, 9, 11, 255, 4, 9, 255, 255, 255, 6,
  9, 255, 255, 255, 255, 4, 255, 255, 4, 4, 4, 255, 255, 255, 7, 10, 255, 4, 255, 6, 255, 255, 255, 4, 6, 6, 255, 6, 255, 6, 6, 255, 255, 255, 255, 7, 7, 255, 7, 255,
  6, 6, 255, 255, 255, 255, 6, 6, 255, 6, 255, 6, 6, 255, 255, 255, 255, 4, 6, 255, 7, 255, 6, 255, 255, 255, 9, 6, 255, 255, 255, 9, 11, 11, 255, 11, 255, 6, 6, 255,
  6, 255, 7, 255, 255, 11, 11, 6, 255, 255, 6, 255, 7, 6, 255, 7, 255, 6, 255, 255, 255, 11, 6, 255, 255, 255, 9, 6, 255, 255, 9, 9, 11, 11, 255, 11, 255, 6, 6, 255,
  11, 255, 6, 255, 255, 9, 7, 6, 4, 255, 9, 255, 4, 4, 255, 4, 255, 6, 255, 255, 4, 7, 9, 255, 255, 7, 10, 6, 255, 255, 255, 255, 4, 255, 255, 255, 255, 6, 6, 255,
  6, 255, 7, 255, 255, 255, 255, 255, 4, 255, 255, 255, 255, 6, 255, 255, 255, 255, 6, 4, 255, 7, 255, 6, 255, 255, 9, 9, 6, 255, 255, 9, 9, 6, 255, 9, 7, 6, 6, 6,
  255, 11, 255, 7, 255, 255, 255, 255, 255, 4, 255, 255, 255, 255, 6, 255, 255, 255, 255, 6, 4, 255, 7, 255, 6, 255, 255, 255, 255
};
const uint8_t chordCh3[NUM_NOTES] PROGMEM = {
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 9, 9, 255, 9, 11, 9, 9, 255, 9, 9, 11, 11, 255,
  255, 11, 11, 255, 255, 255, 255, 255, 9, 9, 255, 255, 255, 11, 11, 255, 255, 11, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 9, 255, 255, 9, 9, 9, 255, 255, 9, 9, 9,
  255, 255, 255, 9, 255, 255, 255, 255, 255, 9, 9, 255, 9, 255, 9, 255, 255, 255, 255, 255, 10, 10, 255, 255, 9, 10, 255, 255, 255, 255, 9, 9, 255, 9, 11, 9, 9, 255, 9, 9,
  11, 11, 255, 255, 11, 11, 255, 255, 255, 255, 255, 9, 9, 255, 255, 255, 11, 11, 255, 255, 11, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 9, 255, 255, 9, 9, 9, 255, 255,
  9, 9, 9, 255, 255, 255, 9, 255, 255, 255, 255, 255, 9, 9, 255, 9, 255, 9, 255, 255, 255, 255, 255, 10, 10, 255, 255, 255, 255, 255, 11, 11, 255, 255, 9, 255, 255, 255, 255, 255,
  255, 255, 255, 255, 255, 9, 255, 255, 255, 9, 255, 255, 255, 255, 10, 255, 255, 9, 255, 10, 255, 255, 255, 255, 9, 9, 255, 9, 255, 9, 9, 255, 255, 255, 255, 11, 11, 255, 11, 255,
  7, 11, 255, 255, 255, 255, 9, 9, 255, 9, 255, 9, 9, 255, 255, 255, 255, 7, 10, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 255, 255, 255, 255, 255, 11, 11, 255,
  11, 255, 11, 255, 255, 255, 255, 11, 255, 255, 255, 255, 10, 10, 255, 10, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 11, 255,
  255, 255, 9, 255, 255, 255, 255, 9, 9, 255, 255, 255, 9, 9, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 11, 11, 255,
  11, 255, 11, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 11, 11,
  255, 255, 255, 11, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255, 9, 255, 255, 255, 255, 255, 255, 255, 255, 255, 9, 255, 255, 255, 255
};
// Real-tempo gap until the next chord, in DUR_UNIT_MS units.
const uint8_t chordDur[NUM_NOTES] PROGMEM = {
  38, 19, 38, 19, 38, 19, 19, 19, 19, 38, 19, 38, 19, 38, 19, 19, 19, 19, 38, 19, 38, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19,
  19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19,
  19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19,
  38, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19,
  19, 38, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 38, 38, 38, 19, 19, 38, 19, 19, 19, 19, 19,
  19, 38, 19, 38, 19, 38, 19, 19, 19, 19, 38, 19, 38, 19, 19, 19, 19, 38, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19,
  19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19,
  19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19,
  19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19,
  19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19,
  19, 19, 19, 19, 19, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 38, 19, 19, 19, 19, 56, 19, 19, 19, 38
};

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
  Serial.println("Playing He's a Pirate...");

  while (Serial.available() > 0) { // discard buffered input from before 'P'
    Serial.read();
  }

  for (int n = 0; n < NUM_NOTES; n++) {
    uint8_t c1 = pgm_read_byte(&chordCh1[n]);
    uint8_t c2 = pgm_read_byte(&chordCh2[n]);
    uint8_t c3 = pgm_read_byte(&chordCh3[n]);
    uint8_t durUnits = pgm_read_byte(&chordDur[n]);

    unsigned long noteLength = (unsigned long)(durUnits * DUR_UNIT_MS * TEMPO_SCALE);

    strikeChord(c1, c2, c3);

    if (noteLength > STRIKE_MS) {
      delay(noteLength - STRIKE_MS);
    }
    // if noteLength <= STRIKE_MS, strikeChord already spent the floor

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

// Strikes up to 3 channels at once (a chord); 255 = no note in that voice
void strikeChord(uint8_t ch1, uint8_t ch2, uint8_t ch3) {
  uint8_t chans[3] = {ch1, ch2, ch3};
  bool fired[3] = {false, false, false};

  for (int k = 0; k < 3; k++) {
    if (chans[k] == 255) continue;
    fired[k] = setRelaySafe(chans[k], true);
  }

  delay(STRIKE_MS);

  for (int k = 0; k < 3; k++) {
    if (fired[k]) {
      setRelaySafe(chans[k], false);
    }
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
