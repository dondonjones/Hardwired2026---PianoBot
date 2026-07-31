#define SDA_PIN PB7
#define SCL_PIN PB6
#define BUFFER_SIZE 2000

uint8_t sdaBuf[BUFFER_SIZE];
uint8_t sclBuf[BUFFER_SIZE];

void setup() {
  pinMode(SDA_PIN, INPUT);
  pinMode(SCL_PIN, INPUT);
  Serial.begin(115200);
  delay(2000);
  Serial.println("Ready. Send 'c' to capture.");
}

void loop() {
  if (Serial.available() && Serial.read() == 'c') {
    // Tight capture loop - no Serial calls inside, to maximize sample rate
    for (int i = 0; i < BUFFER_SIZE; i++) {
      sdaBuf[i] = digitalRead(SDA_PIN);
      sclBuf[i] = digitalRead(SCL_PIN);
    }
    // Dump results after capture completes
    for (int i = 0; i < BUFFER_SIZE; i++) {
      Serial.print(sdaBuf[i]);
      Serial.print(",");
      Serial.println(sclBuf[i]);
    }
    Serial.println("DONE");
  }
}