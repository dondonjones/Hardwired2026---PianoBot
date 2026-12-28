// Just enough of the Arduino library to run the firmware on a computer.
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define PGM_P const char *
#define pgm_read_byte(p) (*(p))
class __FlashStringHelper;
#define F(s) reinterpret_cast<const __FlashStringHelper *>(s)
uint32_t millis();
uint32_t micros();
void pinMode(uint8_t, uint8_t);
void digitalWrite(uint8_t, uint8_t);
struct MockSerial {
    void begin(unsigned long);
    int available();
    int read();
    int availableForWrite();
    size_t write(uint8_t);
};
extern MockSerial Serial;
