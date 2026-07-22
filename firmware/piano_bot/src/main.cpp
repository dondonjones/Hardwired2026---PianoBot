#include <Arduino.h>      // ← this line is the only difference from the .ino

#define NUM_SOLENOIDS 13

const int solenoidPins[NUM_SOLENOIDS] = {
    2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, A0, A1
};

void setup() {
    Serial.begin(115200);
    for (int i = 0; i < NUM_SOLENOIDS; i++) {
        pinMode(solenoidPins[i], OUTPUT);
        digitalWrite(solenoidPins[i], LOW);
    }
}

void loop() {
    if (Serial.available() >= 2) {
        int pin   = Serial.read();
        int state = Serial.read();
        if (pin >= 0 && pin < NUM_SOLENOIDS) {
            digitalWrite(solenoidPins[pin], state == 1 ? HIGH : LOW);
        }
    }
}