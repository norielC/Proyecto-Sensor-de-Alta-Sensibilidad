// Centinela Acústico - ESP32
// Sensor de sonido en GPIO 34, LEDs en GPIO 25 (verde), 26 (amarillo), 27 (rojo)

#include <WiFi.h>
#include <HTTPClient.h>

// ---------- CONFIGURACIÓN (cámbiala) ----------
const char* WIFI_SSID  = "TU_WIFI";
const char* WIFI_PASS  = "TU_CLAVE";
const char* SERVER_URL = "http://IP_DEL_SERVIDOR:5000/api/lecturas";
const char* DISPOSITIVO = "centinela-01";

// ---------- PINES ----------
const int PIN_SENSOR   = 34;
const int LED_VERDE    = 25;
const int LED_AMARILLO = 26;
const int LED_ROJO     = 27;

// ---------- UMBRALES (calibrar con el Monitor Serial) ----------
int UMBRAL_1 = 300;    // por encima: actividad moderada
int UMBRAL_2 = 1200;   // por encima: ruido crítico

// ---------- TIEMPOS ----------
const unsigned long VENTANA_MS      = 50;     // ventana de muestreo
const unsigned long ENVIO_MS        = 5000;   // envío periódico
const unsigned long CRITICO_MS      = 3000;   // ruido crítico sostenido para alerta
const unsigned long ESPERA_ALERTA_MS = 60000; // tiempo mínimo entre alertas
const unsigned long REINTENTO_WIFI_MS = 10000;

// ---------- ESTADO ----------
unsigned long ultimoEnvio = 0;
unsigned long inicioCritico = 0;
unsigned long ultimaAlerta = 0;
unsigned long ultimoIntentoWifi = 0;
int maxPeriodo = 0;

// Amplitud pico a pico en una ventana corta
int leerNivel() {
  unsigned long inicio = millis();
  int minimo = 4095, maximo = 0;
  while (millis() - inicio < VENTANA_MS) {
    int v = analogRead(PIN_SENSOR);
    if (v < minimo) minimo = v;
    if (v > maximo) maximo = v;
  }
  return maximo - minimo;
}

const char* clasificar(int nivel) {
  if (nivel >= UMBRAL_2) return "alerta";
  if (nivel >= UMBRAL_1) return "moderado";
  return "calma";
}

void mostrarLeds(int nivel) {
  digitalWrite(LED_VERDE,    nivel < UMBRAL_1);
  digitalWrite(LED_AMARILLO, nivel >= UMBRAL_1 && nivel < UMBRAL_2);
  digitalWrite(LED_ROJO,     nivel >= UMBRAL_2);
}

void asegurarWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  if (millis() - ultimoIntentoWifi < REINTENTO_WIFI_MS) return;
  ultimoIntentoWifi = millis();
  Serial.println("WiFi caido, reconectando...");
  WiFi.disconnect();
  WiFi.begin(WIFI_SSID, WIFI_PASS);
}

void enviar(int nivel, const char* estado, bool esAlerta) {
  if (WiFi.status() != WL_CONNECTED) return;

  String json = "{\"dispositivo\":\"" + String(DISPOSITIVO) + "\"," +
                "\"variable\":\"nivel_sonido\"," +
                "\"valor\":" + String(nivel) + "," +
                "\"unidad\":\"adc\"," +
                "\"estado\":\"" + String(estado) + "\"," +
                "\"alerta\":" + String(esAlerta ? "true" : "false") + "}";

  HTTPClient http;
  http.setTimeout(3000);
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  int codigo = http.POST(json);
  Serial.printf("POST %s -> %d\n", json.c_str(), codigo);
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_AMARILLO, OUTPUT);
  pinMode(LED_ROJO, OUTPUT);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
}

void loop() {
  asegurarWifi();

  int nivel = leerNivel();
  mostrarLeds(nivel);
  if (nivel > maxPeriodo) maxPeriodo = nivel;

  // Para calibrar: abre el Monitor Serial y observa estos valores
  Serial.println(nivel);

  // Ruido crítico sostenido -> alerta (con tiempo de espera entre alertas)
  if (nivel >= UMBRAL_2) {
    if (inicioCritico == 0) inicioCritico = millis();
    if (millis() - inicioCritico >= CRITICO_MS &&
        millis() - ultimaAlerta >= ESPERA_ALERTA_MS) {
      enviar(nivel, "alerta", true);
      ultimaAlerta = millis();
    }
  } else {
    inicioCritico = 0;
  }

  // Envío periódico del valor máximo del periodo
  if (millis() - ultimoEnvio >= ENVIO_MS) {
    enviar(maxPeriodo, clasificar(maxPeriodo), false);
    ultimoEnvio = millis();
    maxPeriodo = 0;
  }
}
