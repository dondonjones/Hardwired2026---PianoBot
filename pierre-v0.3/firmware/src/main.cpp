// Pierre - Uno firmware for chained one-octave solenoid driver boards.
// Settings are in include/config.h. Setup and wiring are in SETUP.md.
//
// How it works: time is cut into 0.26 ms slots, 8 slots to a 2 ms frame. Every
// slot sends the state of EVERY coil to the boards, whether or not anything
// changed, then updates one eighth of the coils. Switching a coil on in only
// some of the 8 slots is what dims it.
//
// Messages from the computer are 4 bytes: [command, a, b, check]. Only the
// command byte has its top bit set, so a lost byte can spoil one message but
// never the ones after it. python/pierre_link.py is the other end.
#include <Arduino.h>
#include <SPI.h>
#include <avr/wdt.h>
#include <string.h>
#include "config.h"

#pragma GCC optimize("O2")   // faster than the Arduino default of small size

#define FW_VERSION "0.3.4"

const uint8_t CH_PER_BOARD = 16;
const uint8_t NUM_CH    = NUM_BOARDS * CH_PER_BOARD;
const uint8_t NUM_BYTES = NUM_BOARDS * 2;
const uint8_t SLOTS     = 8;
const uint16_t SLOT_US  = 260;   // never less: v0.3's board timer may ignore closer latch pulses

const uint8_t PIN_LATCH  = 10;   // -> J3 pin 7
const uint8_t PIN_ENABLE = 9;    // -> J3 pin 9
// DATA = D11 (MOSI) -> J3 pin 3, CLK = D13 (SCK) -> J3 pin 5

const uint8_t COILS_ON  = BOARD_REV >= 3 ? HIGH : LOW;
const uint8_t COILS_OFF = BOARD_REV >= 3 ? LOW : HIGH;

// Heat unit: 1/16 of full power for 1 ms.
const uint8_t  FULL        = 16;
const uint16_t HEAT_LIMIT  = (uint16_t)MAX_FULL_POWER_MS * (FULL - CONTINUOUS_SIXTEENTHS);
const uint16_t HEAT_RESUME = HEAT_LIMIT / 2;

static_assert(BOARD_REV == 2 || BOARD_REV == 3, "BOARD_REV must be 2 or 3");
static_assert(NUM_BOARDS >= 1 && NUM_BOARDS <= 7, "NUM_BOARDS must be 1 to 7 (7 covers 88 keys)");
static_assert((uint32_t)MAX_FULL_POWER_MS * (FULL - CONTINUOUS_SIXTEENTHS) <= 60000UL, "MAX_FULL_POWER_MS too long");
static_assert(CONTINUOUS_SIXTEENTHS >= 1 && CONTINUOUS_SIXTEENTHS < FULL, "CONTINUOUS_SIXTEENTHS must be 1 to 15");
static_assert(MIN_PRESS_MS <= 200 && MIN_RELEASE_MS <= 200 && STRIKE_MS <= 200 && MAX_WAIT_MS <= 200, "key timings must be 200 ms or less");
static_assert(HOLD_LEVEL >= 1 && HOLD_LEVEL <= FULL && STRIKE_LEVEL_MIN >= 1 && STRIKE_LEVEL_MIN <= FULL, "power levels must be 1 to 16");
static_assert(HOLD_LEVEL <= STRIKE_LEVEL_MIN, "HOLD_LEVEL must not be above STRIKE_LEVEL_MIN");
static_assert(MAX_COILS_TOTAL >= 1 && MAX_COILS_TOTAL <= 56, "MAX_COILS_TOTAL must be 1 to 56");

// ---- Coil state -------------------------------------------------------------
struct Coil {
    uint8_t level;      // power now, 0 (off) to 16 (full)
    uint8_t sinceMs;    // time since it last switched on or off (stops at 255)
    uint8_t strike;     // power of a strike waiting to start, 0 = none
    uint8_t waitMs;     // how long that strike has waited
    bool    held;       // the computer wants the key down
    bool    resting;    // cut off for heat, not yet cooled
    uint8_t shown;      // slots per frame it is on now, 0 to 8
};
Coil    coil[NUM_CH];
uint8_t slotBits[SLOTS][NUM_BYTES];   // what to send in each slot
uint8_t onBoard[NUM_BOARDS];          // coils on, per board
uint8_t onTotal;
uint16_t onPower;                     // power of all coils together, in sixteenths of a coil

// Heat survives a restart (the Uno restarts whenever a program opens its USB
// port), so restarting can't be used to dodge the limit. The marks show whether
// the memory is still valid; after a power cut it is not.
struct Kept { uint32_t markA; uint16_t heat[NUM_CH]; uint32_t markB; };
Kept kept __attribute__((section(".noinit")));
const uint32_t MARK_A = 0x50494552UL, MARK_B = 0xA6B5BAADUL;

// ---- Reports to the computer --------------------------------------------------
// Queued and sent one character at a time, so reporting never delays the coils.
enum Report : uint8_t { REP_HOT, REP_REFUSED_HOT, REP_REFUSED_FULL, REP_BAD, REP_LINK, REP_LATE };
struct QueuedReport { uint8_t what, arg; };
const uint8_t QUEUE = 16;
QueuedReport queue[QUEUE];
uint8_t qHead, qCount;
char    line[72];
uint8_t lineLen, linePos;
bool    helloWanted;

void report(uint8_t what, uint8_t arg) {
    if (qCount == QUEUE) return;               // full: drop it rather than wait
    QueuedReport &q = queue[(uint8_t)(qHead + qCount) % QUEUE];
    q.what = what; q.arg = arg;
    qCount++;
}

void put(const __FlashStringHelper *text) {
    PGM_P p = reinterpret_cast<PGM_P>(text);
    char c;
    while ((c = pgm_read_byte(p++)) && lineLen < sizeof(line) - 1) line[lineLen++] = c;
}
void putNum(uint8_t n) {
    if (lineLen > sizeof(line) - 5) return;
    if (n >= 100) line[lineLen++] = '0' + n / 100;
    if (n >= 10)  line[lineLen++] = '0' + (n / 10) % 10;
    line[lineLen++] = '0' + n % 10;
}

void sendReports() {
    if (linePos < lineLen) {
        if (Serial.availableForWrite() > 0) Serial.write((uint8_t)line[linePos++]);
        return;
    }
    lineLen = linePos = 0;
    if (helloWanted) {
        helloWanted = false;
        put(F("READY fw=" FW_VERSION " board=")); putNum(BOARD_REV);
        put(F(" boards="));   putNum(NUM_BOARDS);
        put(F(" max="));      putNum(MAX_COILS_PER_BOARD);
        put(F("/"));          putNum(MAX_COILS_TOTAL);
        put(F(" dimming="));  putNum(DIMMING);
    } else if (qCount) {
        QueuedReport q = queue[qHead];
        qHead = (qHead + 1) % QUEUE; qCount--;
        switch (q.what) {
            case REP_HOT:          put(F("HOT "));          break;   // cut off mid-note
            case REP_REFUSED_HOT:  put(F("REFUSED hot "));  break;   // still cooling
            case REP_REFUSED_FULL: put(F("REFUSED full ")); break;   // too many coils on
            case REP_BAD:          put(F("BAD "));          break;   // damaged message
            case REP_LINK:         put(F("LINK lost "));    break;
            case REP_LATE:         put(F("LATE "));         break;   // fell behind schedule
        }
        putNum(q.arg);
    } else return;
    line[lineLen++] = '\n';
}

// ---- Driving the boards ---------------------------------------------------------
void pushSlot(uint8_t slot) {
    const uint8_t *bits = slotBits[slot];
    SPI.beginTransaction(SPISettings(2000000, MSBFIRST, SPI_MODE0));
    for (uint8_t b = NUM_BYTES; b-- > 0; ) SPI.transfer(bits[b]);   // farthest byte first
    SPI.endTransaction();
    digitalWrite(PIN_LATCH, HIGH);
    digitalWrite(PIN_LATCH, LOW);
}

// Spread `eighths` on-slots over the frame, starting just after this coil's own
// slot. Coils in different slots therefore never switch at the same instant.
void setPattern(uint8_t ch, uint8_t eighths) {
    if (coil[ch].shown == eighths) return;
    coil[ch].shown = eighths;
    uint8_t byteNo = ch >> 3, slot = ch & 7, mask = 1 << slot;
    for (uint8_t i = 0; i < SLOTS; i++) {
        slot = (slot + 1) & (SLOTS - 1);
        if (i < eighths) slotBits[slot][byteNo] |= mask;
        else             slotBits[slot][byteNo] &= ~mask;
    }
}

void switchCoil(uint8_t ch, uint8_t level) {
    Coil &c = coil[ch];
    bool wasOn = c.level, isOn = level;
    if (wasOn != isOn) {
        c.sinceMs = 0;
        if (isOn) { onBoard[ch >> 4]++; onTotal++; }
        else      { onBoard[ch >> 4]--; onTotal--; }
    }
    onPower = onPower - c.level + level;
    c.level = level;
    if (!isOn) setPattern(ch, 0);
}

void stopAll() {
    digitalWrite(PIN_ENABLE, COILS_OFF);
    memset(slotBits, 0, sizeof(slotBits));
    for (uint8_t ch = 0; ch < NUM_CH; ch++) {
        Coil &c = coil[ch];
        c.held = false;
        c.strike = 0;
        c.shown = 0;
        if (c.level) { c.level = 0; c.sinceMs = 0; }
    }
    memset(onBoard, 0, sizeof(onBoard));
    onTotal = 0;
    onPower = 0;
}

uint8_t addTime(uint8_t t, uint8_t ms) { return t > 255 - ms ? 255 : t + ms; }

// Is there supply power left for this strike? A dimmed coil uses less, so up to
// twice MAX_COILS_TOTAL may be on once the earlier ones have dropped to hold power.
bool powerFor(uint8_t strike) {
    return onPower + strike <= (uint16_t)MAX_COILS_TOTAL * FULL && onTotal < 2 * MAX_COILS_TOTAL;
}

bool struckThisSlot;   // at most one strike starts per slot

// A coil that is off with nothing waiting: the usual case, so keep it quick.
inline void updateIdle(Coil &c, uint16_t &heat, uint8_t ms, uint16_t cooling) {
    c.sinceMs = addTime(c.sinceMs, ms);
    if (heat) heat = heat > cooling ? heat - cooling : 0;
    if (c.resting && heat <= HEAT_RESUME) c.resting = false;
}

void updateBusy(uint8_t ch, uint8_t ms, uint16_t cooling, bool oddFrame) {
    Coil &c = coil[ch];
    uint16_t &heat = kept.heat[ch];
    c.sinceMs = addTime(c.sinceMs, ms);

    // Heat: always cooling, and warming in proportion to power while on.
    uint16_t warming = (uint16_t)ms * c.level;
    if (warming > cooling) heat += warming - cooling;
    else heat = heat > cooling - warming ? heat - (cooling - warming) : 0;

    if (heat >= HEAT_LIMIT) {
        heat = HEAT_LIMIT;
        if (c.level) {
            switchCoil(ch, 0);
            c.held = false;
            c.strike = 0;
            c.resting = true;
            report(REP_HOT, ch);
        }
    } else if (c.resting && heat <= HEAT_RESUME) {
        c.resting = false;
    }

    if (c.level) {
        if ((!c.held || c.strike) && c.sinceMs >= MIN_PRESS_MS) switchCoil(ch, 0);
        else if (DIMMING && c.sinceMs >= STRIKE_MS) switchCoil(ch, HOLD_LEVEL);
    } else if (c.strike) {
        if (c.resting) {
            c.strike = 0; c.held = false;
            report(REP_REFUSED_HOT, ch);
        } else if (c.sinceMs >= MIN_RELEASE_MS && !struckThisSlot &&
                   powerFor(c.strike) && onBoard[ch >> 4] < MAX_COILS_PER_BOARD) {
            switchCoil(ch, c.strike);
            c.strike = 0;
            struckThisSlot = true;
        } else if (c.waitMs >= MAX_WAIT_MS) {
            c.strike = 0; c.held = false;
            report(REP_REFUSED_FULL, ch);
        }
    }
    if (c.strike) c.waitMs = addTime(c.waitMs, ms);

    // 8 slots give 8 power steps; alternating two of them gives 16.
    if (c.level) setPattern(ch, (c.level + oddFrame) >> 1);
}

// ---- Messages from the computer ----------------------------------------------------
enum Command : uint8_t { CMD_NOTE = 0x90, CMD_ALIVE = 0xA0, CMD_STOP = 0xB0, CMD_HELLO = 0xC0 };
uint8_t  msg[4];
uint8_t  msgLen;
uint8_t  badCount;
uint32_t lastHeard;
bool     linkUp;

uint8_t crc7(const uint8_t *p, uint8_t n) {
    uint8_t crc = 0x5A;
    while (n--) {
        crc ^= *p++;
        for (uint8_t i = 0; i < 8; i++) crc = crc & 0x80 ? (crc << 1) ^ 0x12 : crc << 1;
    }
    return crc >> 1;
}

void damaged() { report(REP_BAD, ++badCount); }

void note(uint8_t ch, uint8_t loudness) {
    if (ch >= NUM_CH) { damaged(); return; }
    Coil &c = coil[ch];
    if (loudness) {
        c.held = true;
        c.strike = DIMMING ? STRIKE_LEVEL_MIN + (((FULL - STRIKE_LEVEL_MIN) * loudness + 64) >> 7) : FULL;
        c.waitMs = 0;
    } else {
        c.held = false;   // a strike still waiting is played first, then released
    }
}

void receive(uint8_t byteIn) {
    if (byteIn & 0x80) {
        if (msgLen) damaged();             // the last message was cut short
        msg[0] = byteIn; msgLen = 1;
        return;
    }
    if (!msgLen) {                         // not part of any message
        damaged();
        return;
    }
    msg[msgLen++] = byteIn;
    if (msgLen < 4) return;
    msgLen = 0;
    if (crc7(msg, 3) != msg[3]) { damaged(); return; }
    lastHeard = millis();
    linkUp = true;
    switch (msg[0]) {
        case CMD_NOTE:  note(msg[1], msg[2]);  break;
        case CMD_ALIVE:                        break;
        case CMD_STOP:  stopAll();             break;
        case CMD_HELLO: helloWanted = true;    break;
        default:        damaged();
    }
}

// ---- Main loop --------------------------------------------------------------------
uint8_t  slotNo;
uint16_t slotDue;
uint16_t frameStart;
uint8_t  frameMs;
bool     oddFrame;

void runSlot() {
    pushSlot(slotNo);
    // The enable line is on only while a coil is on. It follows the push, so the
    // boards already hold good data.
    digitalWrite(PIN_ENABLE, onTotal ? COILS_ON : COILS_OFF);

    struckThisSlot = false;
    uint8_t ms = frameMs;
    uint16_t cooling = (uint16_t)ms * CONTINUOUS_SIXTEENTHS;
    Coil *c = &coil[slotNo];
    uint16_t *heat = &kept.heat[slotNo];
    for (uint8_t ch = slotNo; ch < NUM_CH; ch += SLOTS, c += SLOTS, heat += SLOTS) {
        if (c->level || c->strike) updateBusy(ch, ms, cooling, oddFrame);
        else                       updateIdle(*c, *heat, ms, cooling);
    }

    if (++slotNo == SLOTS) {
        slotNo = 0;
        oddFrame = !oddFrame;
        uint16_t now = millis();
        uint16_t took = now - frameStart;    // real time, so heat stays right if we run late
        frameMs = took > 200 ? 200 : took;
        frameStart = now;
        if (linkUp && millis() - lastHeard > LINK_TIMEOUT_MS) {
            linkUp = false;
            msgLen = 0;
            stopAll();
            report(REP_LINK, 0);
        }
        wdt_reset();                         // only after every coil was sent and checked
    }
}

#ifdef __AVR__
// After a watchdog restart the watchdog is still running, on its shortest time.
// Turn it off before anything else so that the Uno can start.
void watchdogOff() __attribute__((naked, used, section(".init3")));
void watchdogOff() { MCUSR = 0; wdt_disable(); }
#endif

void setup() {
    digitalWrite(PIN_ENABLE, COILS_OFF);     // level first, then output: no blip
    pinMode(PIN_ENABLE, OUTPUT);
    digitalWrite(PIN_LATCH, LOW);
    pinMode(PIN_LATCH, OUTPUT);

    bool warm = kept.markA == MARK_A && kept.markB == MARK_B;
    for (uint8_t ch = 0; ch < NUM_CH; ch++) {
        // After a power cut we can't know how hot the coils are: assume half.
        if (!warm) kept.heat[ch] = HEAT_RESUME;
        else if (kept.heat[ch] > HEAT_LIMIT) kept.heat[ch] = HEAT_LIMIT;
        coil[ch] = Coil();
        coil[ch].sinceMs = 255;
    }
    kept.markA = MARK_A; kept.markB = MARK_B;
    stopAll();

    SPI.begin();
    pushSlot(0);                             // clear every board
    Serial.begin(BAUD);
    helloWanted = true;
    frameStart = millis();
    slotDue = micros();
    wdt_enable(WDTO_250MS);
}

void loop() {
    uint16_t now = micros();
    uint16_t late = now - slotDue;
    if (late < 0x8000) {
        if (late > 1000) report(REP_LATE, late > 25500 ? 255 : late / 100);
        slotDue = now + SLOT_US;             // a full slot from now: never rush to catch up
        runSlot();
    }
    sendReports();
    for (uint8_t i = 0; i < 4 && Serial.available(); i++) receive(Serial.read());
}
