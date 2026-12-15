# Centinela Acústico

Solución IoT que vigila el nivel de ruido de la biblioteca escolar con un semáforo de LEDs, guarda el historial en una base de datos, lo muestra en un panel y envía una alerta por WhatsApp cuando el ruido excesivo se mantiene.

## Historia del proyecto

**Qué es.** Un dispositivo basado en ESP32 con un sensor de sonido que vigila el nivel de ruido de la biblioteca de la escuela. Tres LEDs funcionan como semáforo visible para todos: verde (silencio adecuado), amarillo (conversación moderada) y rojo (ruido excesivo). Los datos se envían a un servidor, se guardan y se consultan en un panel, y cuando el ruido excesivo se sostiene se avisa por WhatsApp al responsable.

**Qué problema resuelve.** En la biblioteca se necesita silencio para estudiar y leer, pero el bibliotecario no puede estar llamando la atención todo el tiempo ni medir el ruido a oído. Hoy no hay registro: no se sabe a qué horas el ruido es un problema, cuánto dura ni con qué frecuencia ocurre, y las llamadas de atención suelen ser subjetivas y generar conflictos. Centinela Acústico da una señal objetiva y visible, avisa en el momento y deja un historial para tomar decisiones.

**Usuarios.**
- *Bibliotecario o docente encargado:* recibe la alerta por WhatsApp y consulta el panel.
- *Estudiantes y visitantes:* ven el semáforo de LEDs y regulan su volumen.
- *Dirección o coordinación:* usa el histórico para evaluar el uso del espacio.

**Alcance.** Un dispositivo en una sala de lectura, con un sensor de sonido, un semáforo de LEDs, base de datos local, panel de histórico y alerta por WhatsApp. El diseño puede replicarse en aulas o salas de estudio.

**Límites.** El sensor entrega una amplitud en unidades ADC, no decibelios calibrados, y los umbrales se ajustan a mano. No identifica quién hace el ruido ni graba audio. El control del actuador desde el panel no está implementado (es opcional). El dispositivo y el servidor deben estar en la misma red.

**Cómo responde al problema.** El ESP32 mide el sonido y enciende el LED correspondiente. Cada 5 segundos envía el valor máximo al servidor por HTTP. Si el nivel crítico se mantiene 3 segundos, se marca una alerta, el servidor la registra como incidente y envía un mensaje de WhatsApp (y, opcionalmente, un correo). El panel muestra la evolución y la bitácora de incidentes.

## Arquitectura

```mermaid
flowchart LR
    S[Sensor de sonido] --> E[ESP32]
    E --> L[LEDs verde / amarillo / rojo]
    E -- HTTP POST JSON --> F[Servidor Flask]
    F --> D[(MySQL)]
    F -- alerta --> T[WhatsApp CallMeBot]
    F -. opcional .-> G[Correo SMTP / Gmail]
    D --> P[Panel Streamlit]
```

## Conexiones

| Componente | Pin del ESP32 |
|---|---|
| Sensor de sonido (salida analógica) | esp:34 |
| Sensor de sonido (SIG) | Riel superior positivo tp.18 |
| Sensor de sonido (VCC) | Riel superior negativo tn.18 |
| LED verde negativo | Riel superior negativo tn.21 |
| LED verde positivo | c25 |
| Resistor Led verde | b25 - esp:25 |
| LED amarillo negativo | Riel superior negativo tn.26 |
| LED amarillo positivo | c31 |
| Resistor Led amarillo | b31 - esp:26 |
| LED rojo negativo | Riel superior negativo tn.31 |
| LED rojo positivo | c38 |
| Resistor Led rojo | b38 - esp:27 |
| Microcontrolador (GND.1) | Riel superior negativo tn.4 |
| Microcontrolador (3V3) | Riel superior positivo tp.15 |

Alimentación del sensor, resistencias de los LEDs y demás detalles del montaje: **completar según el montaje real** y agregar el diagrama en `docs/conexiones.png`.

## Comunicación

- **Protocolo:** HTTP. `POST /api/lecturas` (envío) y `GET /api/lecturas?limit=50` (consulta).
- **Payload:**

```json
{
  "dispositivo": "centinela-01",
  "variable": "nivel_sonido",
  "valor": 1350,
  "unidad": "adc",
  "estado": "alerta",
  "alerta": true
}
```

- **Estados:** `calma` (< 300), `moderado` (300 a 1199), `alerta` (≥ 1200).
- **Antirrebote de alertas:** 60 s entre alertas, en el firmware y en el servidor.

## Base de datos

MySQL, esquema en `schema.sql`: tabla `lecturas` (dispositivo, fecha_hora, variable, valor, unidad, estado) y tabla `eventos` (dispositivo, fecha_hora, nivel_maximo, alerta_enviada).

## Cómo ejecutarlo

1. Crear la base de datos y las tablas: 
    `mysql -u root -p < base_de_datos/schema.sql`
2. Copiar `.env.example` a `.env` y configurar las variables de entorno: 
    `cp .env.example .env`
3. Instalar dependencias de Python: 
    `pip install -r requirements.txt`
4. Configurar alertas: 
    - *Alerta por WhatsApp (CallMeBot):* registrar el número del bot indicado enla documentación oficial de CallMeBot, enviar el mensaje de activación por WhatsApp, esperar la `apikey` y colocar el teléfono en formato internacional y la clave en `.env`.
    - *Opcional:* configurar remitente, contraseña de aplicación y destinatario en `.env`.
5. Iniciar el servidor: 
    `python servidor/servidor.py`
6. Iniciar el panel de visualización: 
    `streamlit run panel/panel.py`
7. Configurar y cargar el firmware:
    - Copiar `firmware/centinela/secrets.example.h` a `firmware/centinela/secrets.h` y completar SSID, contraseña Wi-Fi y URL/IP del servidor.
    - Subir `firmware/centinela/centinela.ino` a la ESP32.
    - Verificar que la ESP32 y el equipo con el servidor estén en la misma red y que el firewall permita el puerto configurado.

Prueba sin el ESP32:

```
curl -X POST http://localhost:5000/api/lecturas \ 
-H "Content-Type: application/json" \ 
-d '{"dispositivo":"centinela-01","variable":"nivel_sonido","valor":1500,"unidad":"adc","estado":"alerta","alerta":true}'
```

## Evidencia de alerta

La captura de pantalla de la alerta real recibida se guarda en `docs/alerta_whatsapp.png`.

## Registro de aportes

| Integrante | Aporte |
|---|---|
| Deysi Quintero | Hardware, montaje físico y firmware ESP32 |
| Noriel Cortes | Servidor, base de datos MySQL y sistema de alertas |
| Alexander Madrid | Panel histórico, documentación y pruebas de integración |
