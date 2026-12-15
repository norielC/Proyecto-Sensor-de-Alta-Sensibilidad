import html
import os

import altair as alt
import mysql.connector
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Centinela Acústico", page_icon="🎧", layout="wide")

VERDE = "#22c55e"
AMBAR = "#f59e0b"
ROJO = "#ef4444"
AZUL = "#38bdf8"
GRIS = "#94a3b8"

ESTADOS = {
    "calma": (VERDE, "🟢", "Calma", "Silencio adecuado"),
    "moderado": (AMBAR, "🟡", "Moderado", "Conversación o actividad"),
    "alerta": (ROJO, "🔴", "Ruido excesivo", "Nivel crítico"),
}

# Estilos que funcionan tanto en tema claro como oscuro
st.markdown(
    """
    <style>
    .bloque-titulo { padding: 4px 0 14px 0; }
    .bloque-titulo h1 { margin: 0; font-size: 2.2rem; }
    .bloque-titulo p { margin: 2px 0 0 0; opacity: .7; font-size: 1.02rem; }
    .banner {
        border-radius: 16px; padding: 18px 24px; margin-bottom: 18px;
        display: flex; align-items: center; gap: 18px;
        border: 1px solid rgba(128,128,128,.25);
    }
    .banner .icono { font-size: 2.6rem; line-height: 1; }
    .banner .estado { font-size: 1.7rem; font-weight: 700; line-height: 1.1; }
    .banner .detalle { opacity: .75; font-size: .98rem; margin-top: 2px; }
    .tarjeta {
        border-radius: 14px; padding: 16px 20px;
        background: rgba(128,128,128,.10);
        border: 1px solid rgba(128,128,128,.25);
        height: 100%;
    }
    .tarjeta .etiqueta { opacity: .7; font-size: .85rem; letter-spacing: .03em;
                         text-transform: uppercase; }
    .tarjeta .valor { font-size: 2.1rem; font-weight: 700; margin-top: 4px; }
    .tarjeta .nota { opacity: .6; font-size: .8rem; margin-top: 2px; }
    .pie { opacity: .55; font-size: .8rem; text-align: right; margin-top: 8px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def consultar(sql, params=()):
    con = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "centinela"),
    )
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql, params)
        return pd.DataFrame(cur.fetchall())
    finally:
        con.close()


def ancho_completo(funcion, objeto, **kw):
    """width="stretch" en Streamlit nuevo; use_container_width en versiones viejas."""
    try:
        return funcion(objeto, width="stretch", **kw)
    except TypeError:
        return funcion(objeto, use_container_width=True, **kw)


def tarjeta(etiqueta, valor, nota="", color=None):
    estilo = f' style="color:{color}"' if color else ""
    return (
        f'<div class="tarjeta"><div class="etiqueta">{html.escape(etiqueta)}</div>'
        f'<div class="valor"{estilo}>{html.escape(str(valor))}</div>'
        f'<div class="nota">{html.escape(nota)}</div></div>'
    )


# ---------------- Barra lateral ----------------
st.sidebar.header("⚙️ Configuración")
umbral = st.sidebar.number_input("Umbral crítico (misma escala del sensor)", value=1200)
umbral_mod = st.sidebar.number_input("Umbral moderado", value=300)
cantidad = st.sidebar.slider("Lecturas a mostrar", 50, 1000, 200)
st.sidebar.caption("El panel se actualiza solo cada 10 segundos.")

# ---------------- Encabezado ----------------
st.markdown(
    """
    <div class="bloque-titulo">
      <h1>🎧 Centinela Acústico</h1>
      <p>Monitoreo del nivel de ruido · Panel histórico</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.fragment(run_every=10)
def panel():
    df = consultar(
        "SELECT fecha_hora, dispositivo, variable, valor, unidad, estado, "
        "TIMESTAMPDIFF(SECOND, fecha_hora, NOW()) AS hace_seg "
        "FROM lecturas ORDER BY id DESC LIMIT %s",
        (cantidad,),
    )
    if df.empty:
        st.info("Aún no hay lecturas en la base de datos.")
        return

    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"])
    df = df.sort_values("fecha_hora")
    ultimo = df.iloc[-1]

    # ----- Banner de estado actual -----
    clave = str(ultimo["estado"]).strip().lower()
    color, icono, titulo, detalle = ESTADOS.get(
        clave, (GRIS, "⚪", str(ultimo["estado"]) or "Sin estado", "")
    )
    st.markdown(
        f"""
        <div class="banner" style="background:{color}22; border-left:8px solid {color};">
          <div class="icono">{icono}</div>
          <div>
            <div class="estado" style="color:{color}">{html.escape(titulo)}</div>
            <div class="detalle">{html.escape(detalle)} · nivel actual
            {ultimo['valor']:.0f}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    hace = ultimo["hace_seg"]
    if pd.notna(hace) and hace > 60:
        st.warning(
            f"No llegan lecturas desde hace {int(hace)} s. "
            "Revisa que el dispositivo esté encendido y conectado al WiFi."
        )

    # ----- Tarjetas -----
    criticas = int((df["valor"] >= umbral).sum())
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(tarjeta("Último nivel", f"{ultimo['valor']:.0f}", "unidades adc"),
                unsafe_allow_html=True)
    c2.markdown(tarjeta("Estado actual", titulo, detalle, color),
                unsafe_allow_html=True)
    c3.markdown(tarjeta("Máximo mostrado", f"{df['valor'].max():.0f}",
                        f"promedio {df['valor'].mean():.0f}"),
                unsafe_allow_html=True)
    c4.markdown(
        tarjeta("Lecturas críticas", criticas, f"de {len(df)} mostradas",
                ROJO if criticas else VERDE),
        unsafe_allow_html=True,
    )

    # ----- Gráfico histórico -----
    st.subheader("📈 Histórico del nivel de sonido")
    ymax = max(float(df["valor"].max()), float(umbral)) * 1.12
    escala = alt.Scale(domain=[0, ymax])

    base = alt.Chart(df).encode(
        x=alt.X("fecha_hora:T", title="Fecha y hora"),
        y=alt.Y("valor:Q", title="Nivel de sonido (adc)", scale=escala),
        tooltip=[
            alt.Tooltip("fecha_hora:T", title="Hora", format="%d/%m %H:%M:%S"),
            alt.Tooltip("valor:Q", title="Nivel", format=".0f"),
            alt.Tooltip("estado:N", title="Estado"),
        ],
    )
    area = base.mark_area(
        line={"color": AZUL, "strokeWidth": 2},
        color=alt.Gradient(
            gradient="linear",
            stops=[
                alt.GradientStop(color="rgba(56,189,248,0.04)", offset=0),
                alt.GradientStop(color="rgba(56,189,248,0.45)", offset=1),
            ],
            x1=1, x2=1, y1=1, y2=0,
        ),
    )
    puntos = base.mark_circle(size=70, color=ROJO).transform_filter(
        alt.datum.valor >= umbral
    )
    zona = (
        alt.Chart(pd.DataFrame({"y": [umbral], "y2": [ymax]}))
        .mark_rect(color=ROJO, opacity=0.10)
        .encode(y=alt.Y("y:Q", scale=escala), y2="y2:Q")
    )

    def regla(valor, color_, texto):
        d = pd.DataFrame({"y": [valor], "t": [texto]})
        linea = (
            alt.Chart(d)
            .mark_rule(color=color_, strokeDash=[6, 4], strokeWidth=1.5)
            .encode(y=alt.Y("y:Q", scale=escala))
        )
        etiqueta = (
            alt.Chart(d)
            .mark_text(align="left", dx=6, dy=-8, color=color_, fontWeight="bold")
            .encode(y=alt.Y("y:Q", scale=escala), text="t:N", x=alt.value(0))
        )
        return linea + etiqueta

    grafico = zona + area + regla(umbral_mod, AMBAR, "Moderado") \
        + regla(umbral, ROJO, "Crítico") + puntos
    ancho_completo(st.altair_chart, grafico.properties(height=360))

    # ----- Tabla de lecturas almacenadas -----
    st.subheader("Lecturas almacenadas en base de datos")
    df_lecturas = df.sort_values("fecha_hora", ascending=False).copy()
    df_lecturas["fecha_hora"] = df_lecturas["fecha_hora"].dt.strftime("%d/%m/%Y %H:%M:%S")
    df_lecturas["valor"] = df_lecturas["valor"].round(2)
    df_lecturas["estado"] = df_lecturas["estado"].fillna("").replace("", "Sin estado")

    tabla_lecturas = df_lecturas[
        ["fecha_hora", "dispositivo", "variable", "valor", "unidad", "estado"]
    ].rename(
        columns={
            "fecha_hora": "Fecha y hora",
            "dispositivo": "Dispositivo",
            "variable": "Variable",
            "valor": "Valor",
            "unidad": "Unidad",
            "estado": "Estado",
        }
    )
    ancho_completo(st.dataframe, tabla_lecturas, hide_index=True)

    # ----- Bitácora -----
    st.subheader("🚨 Bitácora de incidentes")
    ev = consultar(
        "SELECT fecha_hora, dispositivo, nivel_maximo, alerta_enviada, "
        "TIMESTAMPDIFF(SECOND, fecha_hora, NOW()) AS hace_seg "
        "FROM eventos ORDER BY id DESC LIMIT 20"
    )
    if ev.empty:
        st.success("Sin incidentes registrados. Todo en calma. ✅")
    else:
        reciente = ev["hace_seg"].min()
        if pd.notna(reciente) and reciente <= 300:
            st.error(f"Incidente de ruido excesivo hace {int(reciente)} s.")
        tabla = ev.drop(columns=["hace_seg"]).copy()
        tabla["alerta_enviada"] = tabla["alerta_enviada"].map(
            lambda v: "✅ Enviada" if v else "⏳ Pendiente"
        )
        tabla["nivel_maximo"] = tabla["nivel_maximo"].round(0).astype(int)
        tabla.columns = ["Fecha y hora", "Dispositivo", "Nivel máximo", "Alerta"]
        ancho_completo(st.dataframe, tabla, hide_index=True)

    st.markdown(
        f'<div class="pie">Última lectura: {ultimo["fecha_hora"]:%d/%m/%Y %H:%M:%S}'
        " · actualización automática cada 10 s</div>",
        unsafe_allow_html=True,
    )


panel()