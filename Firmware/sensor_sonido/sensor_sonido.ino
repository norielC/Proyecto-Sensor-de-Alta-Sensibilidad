const int MIC = 34;
const int LEDS[3] = {25, 26, 27}; // verde, amarillo, rojo

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 3; i++) pinMode(LEDS[i], OUTPUT);
}

void loop() {
  int mn = 4095, mx = 0;
  unsigned long t = millis();
  while (millis() - t < 50) {
    int v = analogRead(MIC);
    if (v < mn) mn = v;
    if (v > mx) mx = v;
  }
  int nivel = mx - mn;
  Serial.println(nivel);

  digitalWrite(LEDS[0], nivel > 100);
  digitalWrite(LEDS[1], nivel > 400);
  digitalWrite(LEDS[2], nivel > 900);
} esto?