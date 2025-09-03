#include <Arduino.h>

// --- Pin assignments ---
const int INDEX_PROX_PIN  = 15;
const int INDEX_MID_PIN   = 14;
const int INDEX_DIST_PIN  = 41;

const int MIDDLE_PROX_PIN = 18;
const int MIDDLE_MID_PIN  = 17;
const int MIDDLE_DIST_PIN = 16;

// --- Sampling period ---
const unsigned long PERIOD_US = 10000UL; // 10 ms => 100 Hz

void setup() {
  Serial.begin(115200);

  unsigned long start = millis();
  while (!Serial && (millis() - start) < 2000) {
    ; // wait for USB serial
  }

  // Configure ADC
  analogReadResolution(12); // 12-bit resolution (0..4095)
  analogReadAveraging(4);

  Serial.println("index_prox,index_mid,index_dist,middle_prox,middle_mid,middle_dist");
}

void loop() {
  unsigned long t0 = micros();

  // --- Read all joints ---
  int idx_prox  = analogRead(INDEX_PROX_PIN);
  int idx_mid   = analogRead(INDEX_MID_PIN);
  int idx_dist  = analogRead(INDEX_DIST_PIN);

  int mid_prox  = analogRead(MIDDLE_PROX_PIN);
  int mid_mid   = analogRead(MIDDLE_MID_PIN);
  int mid_dist  = analogRead(MIDDLE_DIST_PIN);

  // --- Stream as CSV ---
  Serial.print(idx_prox);
  Serial.print(",");
  Serial.print(idx_mid);
  Serial.print(",");
  Serial.print(idx_dist);
  Serial.print(",");
  Serial.print(mid_prox);
  Serial.print(",");
  Serial.print(mid_mid);
  Serial.print(",");
  Serial.println(mid_dist);

  // --- Maintain 100 Hz ---
  unsigned long elapsed = micros() - t0;
  if (elapsed < PERIOD_US) {
    delayMicroseconds(PERIOD_US - elapsed);
  }
}
