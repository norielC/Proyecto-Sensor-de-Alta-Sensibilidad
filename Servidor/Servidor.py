import os

import smtplib
import threading
import urllib.parse
import urllib.request
from email.message import EmailMessage

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()
app = Flask(__name__)

# Segundos mínimos entre alertas del mismo dispositivo
ENFRIAMIENTO_SEG = 60


def conectar():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "centinela"),
    )


def enviar_whatsapp(texto):
    """Envía un WhatsApp con la API de TextMeBot."""
    telefono = os.getenv("WHATSAPP_PHONE")  # formato internacional, ej: 50768034065 o +50768034065
    apikey = os.getenv("WHATSAPP_APIKEY")
    if not telefono or not apikey:
        print("WhatsApp no configurado (faltan WHATSAPP_PHONE / WHATSAPP_APIKEY)")
        return False

    url = (
        "https://api.textmebot.com/send.php?"
        + urllib.parse.urlencode(
            {"recipient": telefono, "text": texto, "apikey": apikey}
        )
    )
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            respuesta = r.read().decode("utf-8", errors="replace").strip()
            print("Respuesta TextMeBot:", r.status, respuesta)
            return r.status == 200 and "error" not in respuesta.lower()
    except Exception as e:
        print("Error enviando WhatsApp:", e)
        return False


def enviar_correo(asunto, texto):
    usuario = os.getenv("GMAIL_USER")
    clave = os.getenv("GMAIL_APP_PASS")
    destino = os.getenv("ALERTA_DESTINO", usuario)
    if not usuario or not clave:
        print("Gmail no configurado (faltan GMAIL_USER / GMAIL_APP_PASS)")
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = asunto
        msg["From"] = usuario
        msg["To"] = destino
        msg.set_content(texto)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(usuario, clave)
            smtp.send_message(msg)
        return True
    except Exception as e:
        print("Error enviando correo:", e)
        return False


def procesar_alerta(id_evento, dispositivo, valor, unidad):
    """Envía las alertas en segundo plano para no hacer esperar a la ESP32."""
    texto = (
        f"🚨 Ruido excesivo en la biblioteca ({dispositivo}): "
        f"{valor:.0f} {unidad}"
    )
    ok_wa = enviar_whatsapp(texto)
    ok_mail = enviar_correo("Alerta: ruido excesivo en la biblioteca", texto)
    if ok_wa or ok_mail:
        con = conectar()
        try:
            cur = con.cursor()
            cur.execute(
                "UPDATE eventos SET alerta_enviada=1 WHERE id=%s", (id_evento,)
            )
            con.commit()
        finally:
            con.close()


@app.post("/api/lecturas")
def recibir():
    d = request.get_json(silent=True)
    requeridos = ["dispositivo", "variable", "valor", "unidad"]
    if not d or any(k not in d for k in requeridos):
        return jsonify(error="JSON incompleto"), 400

    try:
        valor = float(d["valor"])
    except (TypeError, ValueError):
        return jsonify(error="valor no numérico"), 400

    estado = d.get("estado", "")
    alerta = bool(d.get("alerta", False))
    id_evento = None

    con = conectar()
    try:
        cur = con.cursor()
        cur.execute(
            "INSERT INTO lecturas (dispositivo, variable, valor, unidad, estado) "
            "VALUES (%s, %s, %s, %s, %s)",
            (d["dispositivo"], d["variable"], valor, d["unidad"], estado),
        )

        if alerta:
            cur.execute(
                "SELECT COUNT(*) FROM eventos WHERE dispositivo=%s "
                "AND fecha_hora > NOW() - INTERVAL %s SECOND",
                (d["dispositivo"], ENFRIAMIENTO_SEG),
            )
            if cur.fetchone()[0] == 0:
                cur.execute(
                    "INSERT INTO eventos (dispositivo, nivel_maximo, alerta_enviada) "
                    "VALUES (%s, %s, 0)",
                    (d["dispositivo"], valor),
                )
                id_evento = cur.lastrowid
        con.commit()
    finally:
        con.close()

    if id_evento:
        threading.Thread(
            target=procesar_alerta,
            args=(id_evento, d["dispositivo"], valor, d["unidad"]),
            daemon=True,
        ).start()

    return jsonify(ok=True), 201


@app.get("/api/lecturas")
def listar():
    try:
        limite = max(1, min(int(request.args.get("limit", 50)), 1000))
    except ValueError:
        return jsonify(error="limit inválido"), 400
    con = conectar()
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(
            "SELECT id, dispositivo, fecha_hora, variable, valor, unidad, estado "
            "FROM lecturas ORDER BY id DESC LIMIT %s",
            (limite,),
        )
        filas = cur.fetchall()
    finally:
        con.close()
    for f in filas:
        f["fecha_hora"] = f["fecha_hora"].isoformat()
    return jsonify(filas)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
