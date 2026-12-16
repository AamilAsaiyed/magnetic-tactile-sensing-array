const int PINS[4] = {34, 35, 32, 33};

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
}

void loop() {
  for (int i = 0; i < 4; i++) {
    long sum = 0;
    for (int s = 0; s < 32; s++) sum += analogRead(PINS[i]);
    Serial.print(sum / 32);
    if (i < 3) Serial.print(",");
  }
  Serial.println();
  delay(25);
}
