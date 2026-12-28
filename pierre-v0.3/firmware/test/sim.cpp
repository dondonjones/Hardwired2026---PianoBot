// The firmware plus a simulated Uno and a simulated chain of boards, built as a
// library that test_firmware.py drives. Time only moves when the sim moves it.
#include "../src/main.cpp"
#include <deque>
#include <stdlib.h>

MockSerial Serial;
MockSPI SPI;

static double   now_us;
static double   loop_cost = 8;            // time for one pass of loop()
static int      boards;
static uint8_t  shiftReg[32], latched[32];
static uint8_t  pinLevel[20], pinIsOutput[20];
static bool     power12 = true;
// v0.3 board timer (74HC123, R62 = 33k, C24 = 100 nF), restarted by LATCH.
#ifndef TIMER_US
#define TIMER_US 1485                     // coils go off this long after the last restart
#endif
#ifndef RETRIGGER_US
#define RETRIGGER_US 198                  // a pulse this soon after another may not count
#endif
static double   lastLatch = -1e9;         // the last pulse that restarted the timer
static double   lastPulse = -1e9;         // the last pulse of any kind
static bool     timeoutOn = false;
static std::deque<uint8_t> rx; static std::deque<uint8_t> tx;
static double   txFreeAt;
static double   wdtAt = -1; static int wdtFired; static bool frozen;
static bool     lit[256]; static double litTime[256], offAt[256], onAt[256], minOff[256], minOn[256], maxOff[256];
static double   peakPower;
static int      rises[256], peakOn, edgesNow, peakEdges; static double edgeTime = -1;

static bool enabled() {
    if (!pinIsOutput[PIN_ENABLE]) return false;        // board resistor holds it off
    return pinLevel[PIN_ENABLE] == (BOARD_REV >= 3 ? 1 : 0);
}
static bool alive() {
    if (!power12 || !enabled()) return false;
    return BOARD_REV < 3 || (timeoutOn && now_us - lastLatch < TIMER_US);
}
static void look() {                      // record what every coil is doing now
    bool a = alive(); int count = 0, edges = 0;
    for (int ch = 0; ch < boards * 16; ch++) {
        bool on = a && (latched[ch >> 3] >> (ch & 7) & 1);
        count += on;
        if (on == lit[ch]) continue;
        edges++;
        if (on) { rises[ch]++; if (now_us - offAt[ch] > maxOff[ch]) maxOff[ch] = now_us - offAt[ch]; if (now_us - offAt[ch] < minOff[ch]) minOff[ch] = now_us - offAt[ch]; onAt[ch] = now_us; }
        else    { if (now_us - onAt[ch] < minOn[ch]) minOn[ch] = now_us - onAt[ch]; offAt[ch] = now_us; }
        lit[ch] = on;
    }
    if (count > peakOn) peakOn = count;
    if (now_us != edgeTime) { edgesNow = 0; edgeTime = now_us; }
    edgesNow += edges;
    if (edgesNow > peakEdges) peakEdges = edgesNow;
}
static void pass(double us) {
    look();
    for (int ch = 0; ch < boards * 16; ch++) if (lit[ch]) litTime[ch] += us;
    now_us += us;
}

uint32_t micros() { return (uint32_t)(uint64_t)now_us & ~3u; }
uint32_t millis() { return (uint32_t)(uint64_t)(now_us / 1000); }
void pinMode(uint8_t p, uint8_t m) { pinIsOutput[p] = m; look(); }
void digitalWrite(uint8_t p, uint8_t v) {
    if (p == PIN_LATCH && v && !pinLevel[p]) {
        memcpy(latched, shiftReg, sizeof latched);
        // Worst case: while the timer runs, a pulse too close to the one before is ignored.
        bool running = timeoutOn && now_us - lastLatch < TIMER_US;
        if (!running || now_us - lastPulse >= RETRIGGER_US) { lastLatch = now_us; timeoutOn = enabled(); }
        lastPulse = now_us;
    }
    pinLevel[p] = v;
    if (p == PIN_ENABLE && !enabled()) timeoutOn = false;
    if (BOARD_REV < 3) timeoutOn = true;
    look();
}
uint8_t MockSPI::transfer(uint8_t d) {
    for (int i = 7; i >= 0; i--) {
        int c = d >> i & 1;
        for (int k = 0; k < boards * 2; k++) { int o = shiftReg[k] >> 7; shiftReg[k] = shiftReg[k] << 1 | c; c = o; }
    }
    pass(4.5);
    return 0;
}
void MockSerial::begin(unsigned long) { rx.clear(); }
int MockSerial::available() { return rx.size(); }
int MockSerial::read() { int c = rx.front(); rx.pop_front(); return c; }
int MockSerial::availableForWrite() { return txFreeAt - now_us > 60 * 87 ? 0 : 1; }
size_t MockSerial::write(uint8_t c) { tx.push_back(c); txFreeAt = (txFreeAt > now_us ? txFreeAt : now_us) + 87; return 1; }
void wdt_reset() { if (wdtAt >= 0) wdtAt = now_us + 250000; }
void wdt_enable(int) { wdtAt = now_us + 250000; }

static void restartUno() {                // pins float, then setup() runs again
    memset(pinIsOutput, 0, sizeof pinIsOutput); memset(pinLevel, 0, sizeof pinLevel);
    timeoutOn = false; wdtAt = -1; rx.clear();
    look();
    pass(1000000);                        // bootloader
    memset(coil, 0, sizeof coil); memset(slotBits, 0, sizeof slotBits); memset(onBoard, 0, sizeof onBoard);
    onPower = 0; onTotal = qHead = qCount = lineLen = linePos = msgLen = badCount = slotNo = frameMs = 0;
    helloWanted = linkUp = oddFrame = false; lastHeard = 0;
    setup();
}

extern "C" {
void sim_start(int n, int seed, double startUs, int cold) {
    boards = n; now_us = startUs; srand(seed); power12 = true; frozen = false; wdtFired = 0; peakOn = peakEdges = 0;
    tx.clear(); txFreeAt = 0; lastLatch = lastPulse = -1e9; edgeTime = -1; loop_cost = 8;
    for (int i = 0; i < 32; i++) shiftReg[i] = latched[i] = rand();
    for (int c = 0; c < 256; c++) { lit[c] = false; litTime[c] = 0; offAt[c] = -1e12; onAt[c] = 0; minOff[c] = minOn[c] = 1e12; rises[c] = 0; }
    if (cold) { kept.markA = rand(); for (int c = 0; c < NUM_CH; c++) kept.heat[c] = rand(); }
    restartUno();
}
void sim_heat(int v) { for (int c = 0; c < NUM_CH; c++) kept.heat[c] = v; }
void sim_run(double ms) {
    double end = now_us + ms * 1000;
    while (now_us < end) {
        if (wdtAt >= 0 && now_us > wdtAt) { wdtFired++; frozen = false; restartUno(); }
        if (!frozen) loop();
        int p = 0; for (int c = 0; c < NUM_CH; c++) p += coil[c].level;
        if (p > peakPower) peakPower = p;
        if (p != onPower) { peakPower = 9999; }     // the firmware's own sum must match
        pass(loop_cost);
    }
}
void sim_send(const uint8_t *p, int n) { while (n--) rx.push_back(*p++); }
int  sim_recv(uint8_t *p, int n) { int k = 0; while (k < n && !tx.empty()) { p[k++] = tx.front(); tx.pop_front(); } return k; }
void sim_freeze() { frozen = true; }
void sim_restart() { restartUno(); }
void sim_loop_cost(double us) { loop_cost = us; }
void sim_power12(int on) { power12 = on; if (on) for (int i = 0; i < 32; i++) shiftReg[i] = latched[i] = rand(); }
void sim_noise() { for (int i = 0; i < 32; i++) latched[i] = rand(); }
int  sim_lit(int c) { look(); return lit[c]; }
int  sim_count() { look(); int n = 0; for (int c = 0; c < boards * 16; c++) n += lit[c]; return n; }
double sim_on_ms(int c) { return litTime[c] / 1000; }
double sim_min_off_ms(int c) { return minOff[c] / 1000; }
double sim_max_off_ms(int c) { return maxOff[c] / 1000; }
int  sim_rises(int c) { return rises[c]; }
int  sim_peak_on() { return peakOn; }
int  sim_peak_edges() { return peakEdges; }
int  sim_wdt() { return wdtFired; }
int  sim_peak_power() { return peakPower; }
void sim_clear_stats() { look(); peakPower = 0; peakOn = peakEdges = 0; for (int c = 0; c < 256; c++) { litTime[c] = 0; rises[c] = 0; minOff[c] = 1e12; maxOff[c] = 0; } }
}
