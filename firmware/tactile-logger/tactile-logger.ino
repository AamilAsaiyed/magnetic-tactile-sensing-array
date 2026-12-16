const int PINS[4] = {34, 35, 32, 33};

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  Serial.println("READY");
}

void loop() {
  if (Serial.available()) {
    String label = Serial.readStringUntil('\n');
    label.trim();
    if (label.length() == 0) return;

    for (int n = 0; n < 150; n++) {
      Serial.print(label);
      Serial.print(",");
      Serial.print(millis());
      for (int i = 0; i < 4; i++) {
        long sum = 0;
        for (int s = 0; s < 32; s++) sum += analogRead(PINS[i]);
        Serial.print(",");
        Serial.print(sum / 32);
      }
      Serial.println();
      delay(20);
    }
    Serial.println("DONE");
  }
}
