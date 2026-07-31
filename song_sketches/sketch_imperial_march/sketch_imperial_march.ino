// 12-Channel Relay Board — The Imperial March (Star Wars), solenoid-piano reduction
// Source: imperialmarch.mid, a full 15-track orchestral arrangement — only the
// Trumpet track (the famous "dun dun dun" motif) was extracted, since the Trombone
// track doubles it an octave lower with nothing lost. Rubato tempo (46 changes),
// so durations were computed from the real tempo map, not a single BPM value.
// Long inter-phrase rests were clamped to the encoding's ~2s max.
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

// Song data — stored in flash (PROGMEM), not RAM, same approach as the other songs.
const int NUM_NOTES = 168;
float TEMPO_SCALE = 1.0; // >1.0 = slower, <1.0 = faster; applied to every note uniformly
const unsigned int DUR_UNIT_MS = 8; // each duration unit below = this many real-tempo milliseconds

// Up to 3 simultaneous channel indices per chord; 255 = no note in that voice.
const uint8_t chordCh1[NUM_NOTES] PROGMEM = {
  4, 4, 4, 8, 1, 4, 8, 1, 4, 9, 9, 9, 8, 1, 5, 8, 1, 4, 4, 4, 4, 4, 5, 6, 7, 8, 7, 3, 10, 11, 0, 1, 2, 1, 8, 5, 8, 5, 1, 4,
  1, 9, 4, 4, 4, 4, 5, 6, 7, 8, 7, 3, 10, 11, 0, 1, 2, 1, 8, 5, 8, 1, 4, 8, 1, 4, 1, 9, 9, 9, 9, 3, 3, 3, 11, 6, 2, 10, 2, 10,
  2, 1, 5, 9, 5, 1, 9, 5, 1, 3, 11, 3, 11, 3, 11, 2, 2, 10, 2, 5, 1, 5, 1, 9, 5, 1, 3, 3, 3, 7, 2, 10, 6, 2, 6, 2, 9, 1, 5, 1,
  9, 5, 1, 9, 3, 7, 3, 7, 3, 7, 2, 2, 6, 2, 1, 9, 1, 9, 1, 9, 4, 11, 4, 11, 4, 11, 4, 11, 11, 4, 4, 4, 11, 11, 4, 11, 4, 11, 4, 11,
  11, 4, 4, 4, 11, 11, 4, 4
};
const uint8_t chordCh2[NUM_NOTES] PROGMEM = {
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255,
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 7, 7, 7, 255, 255, 255, 255, 6, 255,
  6, 255, 255, 255, 9, 255, 255, 255, 255, 7, 255, 7, 255, 7, 255, 6, 6, 255, 6, 9, 255, 9, 255, 255, 255, 255, 7, 7, 11, 255, 255, 255, 255, 10, 255, 6, 255, 255, 255, 5,
  255, 255, 255, 255, 11, 255, 11, 255, 11, 255, 6, 10, 255, 6, 5, 255, 5, 255, 5, 255, 11, 255, 11, 255, 255, 255, 255, 255, 255, 11, 11, 255, 255, 255, 11, 255, 255, 255, 255, 255,
  255, 11, 11, 255, 255, 255, 11, 11
};
const uint8_t chordCh3[NUM_NOTES] PROGMEM = {
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255,
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 11, 11, 255, 255, 255, 255, 255, 255, 255,
  10, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 10, 255, 255, 10, 255, 255, 255, 255, 255, 255, 255, 11, 11, 255, 255, 255, 255, 255, 255, 255, 10, 255, 255, 255, 255,
  255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 10, 255, 255, 10, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255,
  255, 255, 255, 255, 255, 255, 255, 255
};
// Real-tempo gap until the next chord, in DUR_UNIT_MS units.
const uint8_t chordDur[NUM_NOTES] PROGMEM = {
  77, 75, 69, 53, 20, 75, 56, 19, 146, 72, 75, 74, 53, 19, 72, 55, 20, 149, 69, 60, 17, 74, 57, 16, 17, 15, 77, 39, 73, 55, 20, 18, 19, 74, 36, 72, 57, 19, 74, 54,
  19, 148, 69, 60, 17, 74, 57, 16, 17, 15, 77, 39, 73, 55, 20, 18, 19, 74, 36, 72, 57, 19, 74, 54, 19, 255, 21, 255, 158, 157, 255, 14, 12, 1, 12, 1, 1, 12, 1, 11,
  15, 1, 1, 12, 1, 10, 1, 1, 52, 1, 13, 1, 10, 1, 14, 12, 1, 11, 16, 1, 12, 1, 9, 1, 1, 51, 14, 12, 1, 12, 1, 1, 12, 1, 11, 15, 1, 1, 12, 1,
  10, 1, 1, 52, 1, 13, 1, 10, 1, 14, 12, 1, 11, 16, 1, 12, 1, 10, 1, 18, 1, 75, 40, 1, 1, 74, 1, 1, 76, 78, 79, 1, 1, 78, 40, 1, 1, 74, 1, 1,
  76, 78, 79, 1, 1, 76, 42, 62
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
  Serial.println("Playing The Imperial March...");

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
